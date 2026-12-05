"""The chat over HTTP; answers are streamed as server-sent events."""

import json
import logging
import re
import subprocess
import threading
from collections.abc import Callable, Generator, Iterator
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from specdesk import github
from specdesk.context import detect_test_command, next_task_number, project_summary
from specdesk.github import GithubError, issue_prompt
from specdesk.handling import handle_reply
from specdesk.intake import INTAKE_PROMPT
from specdesk.pullrequest import PullRequestError, open_pull_request
from specdesk.queue import QueueError, Task, agent_state, job_history, list_tasks, queue_task, report_text
from specdesk.runner import ClaudeError
from specdesk.store import ConversationInfo, Draft, Store
from specdesk.stream import StreamEvent

TurnRunner = Callable[[str, str | None, str | None], Iterator[StreamEvent]]
PAGE = Path(__file__).parent / "static" / "index.html"


class NewConversation(BaseModel):
    title: str = ""


class NewMessage(BaseModel):
    text: str


class Approval(BaseModel):
    draft_id: int


class NewPullRequest(BaseModel):
    issue: int | None = None


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _numbers(event: StreamEvent) -> dict:
    return {"five_hour": event.five_hour, "seven_day": event.seven_day, "resets_at": event.resets_at}


def _latest_numbers(store: Store) -> dict:
    latest = store.latest_usage()
    if latest is None:
        return {"five_hour": None, "seven_day": None, "resets_at": None}
    return {"five_hour": latest.five_hour, "seven_day": latest.seven_day, "resets_at": latest.resets_at}


def _record(store: Store, usages: list[dict], cost_usd: float) -> None:
    """Store the usage snapshots of one turn, with the turn's cost on the last row."""
    if not usages:
        if not cost_usd:
            return
        # repeat the known windows, so that a row that only carries a cost does not blank them
        usages = [_latest_numbers(store)]
    for numbers in usages[:-1]:
        store.record_usage(**numbers, cost_usd=0.0)
    store.record_usage(**usages[-1], cost_usd=cost_usd)


def _system_prompt(project_dir: Path | None) -> str:
    """The intake prompt, followed by what the project looks like right now when that can be told."""
    if project_dir is None:
        return INTAKE_PROMPT
    try:
        return f"{INTAKE_PROMPT}\n\n{project_summary(project_dir)}"
    except Exception:
        # the summary only helps the model; the turn matters more
        logging.getLogger(__name__).exception("cannot summarize the project %s", project_dir)
        return INTAKE_PROMPT


def _turn(
    store: Store, run_turn: TurnRunner, conversation_id: int, prompt: str, project_dir: Path | None
) -> Generator[str, None, tuple[str, str, float]]:
    """Run one turn, yielding its events for the client; return its text, session and cost, or raise ClaudeError."""
    parts: list[str] = []
    usages: list[dict] = []
    session_id = ""
    cost_usd = 0.0
    error = None
    try:
        for event in run_turn(prompt, store.session(conversation_id), _system_prompt(project_dir)):
            session_id = event.session_id or session_id
            if event.kind == "text":
                parts.append(event.text)
                yield _sse("text", {"text": event.text})
            elif event.kind == "usage":
                usages.append(_numbers(event))
                yield _sse("usage", usages[-1])
            elif event.kind == "result":
                cost_usd = event.cost_usd
                if event.is_error:
                    error = event.text or "claude reported an error"
    finally:
        # also when the turn fails or the client goes away: what was spent stays counted
        _record(store, usages, cost_usd)

    if error is not None:
        raise ClaudeError(error)
    return "".join(parts), session_id, cost_usd


def _repair(
    store: Store, run_turn: TurnRunner, conversation_id: int, problem_text: str, project_dir: Path | None
) -> str:
    """Run one more turn of the conversation without showing it to the client; return its text."""
    turn = _turn(store, run_turn, conversation_id, problem_text, project_dir)
    try:
        while True:
            next(turn)
    except StopIteration as finished:
        text, session_id, _ = finished.value
    if session_id:
        store.set_session(conversation_id, session_id)
    return text


def _answer(
    store: Store, run_turn: TurnRunner, conversation_id: int, prompt: str, project_dir: Path | None
) -> Iterator[str]:
    try:
        text, session_id, cost_usd = yield from _turn(store, run_turn, conversation_id, prompt, project_dir)
    except ClaudeError as failure:
        yield _sse("error", {"message": str(failure)})
        return
    if text:
        store.add_message(conversation_id, "assistant", text)
    if session_id:
        store.set_session(conversation_id, session_id)

    outcome = handle_reply(
        text,
        conversation_id=conversation_id,
        store=store,
        repair=lambda problem_text: _repair(store, run_turn, conversation_id, problem_text, project_dir),
        project_dir=project_dir,
    )
    if outcome.kind == "questions":
        yield _sse("questions", {"items": outcome.items})
    elif outcome.kind == "spec":
        draft_id = store.draft(conversation_id).id
        yield _sse("spec", {"markdown": outcome.markdown, "problems": outcome.problems, "draft_id": draft_id})
    yield _sse("done", {"session_id": session_id, "cost_usd": cost_usd})


def _write_spec(project_dir: Path, markdown: str) -> tuple[Path, str]:
    """Write a spec that passed the check under the next free task number; never overwrite a file."""
    folder = project_dir.resolve() / "Docs" / "Tasks"
    folder.mkdir(parents=True, exist_ok=True)
    number = next_task_number(project_dir)
    # the check guarantees that the first such match is the title line
    title = re.search(r"# Task [0-9]{3}:(.*)", markdown)
    slug = "-".join(re.findall(r"[^\W_]+", title[1].lower()))[:40].rstrip("-") or "task"
    text = f"{markdown[: title.start()]}# Task {number}:{markdown[title.start(1) :]}\n"
    path = folder / f"{number}-{slug}.md"
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return path, number


def _file_text(path: Path) -> str | None:
    """The text of a file with bad bytes replaced, or None when it is missing or cannot be read."""
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None


def _task_with_files(project_dir: Path, task: Task) -> dict:
    """A task with the text of its spec and of its report."""
    return {
        **asdict(task),
        "spec": _file_text(project_dir / "Docs" / "Tasks" / f"{task.number}-{task.slug}.md") or "",
        "report": report_text(project_dir, task.number, subprocess.run),
    }


def create_app(
    store: Store,
    run_turn: TurnRunner,
    project_dir: Path | None = None,
    panel_dir: Path | None = None,
    issue_source=github,  # anything with list_issues and get_issue
    pr_opener=open_pull_request,
) -> FastAPI:
    app = FastAPI(title="specdesk")
    # one decision on a draft at a time, so that a draft is not written twice and two do not get one number
    deciding = threading.Lock()

    def find(conversation_id: int) -> ConversationInfo:
        for conversation in store.conversations():
            if conversation.id == conversation_id:
                return conversation
        raise HTTPException(404, "unknown conversation")

    def newest_draft(conversation_id: int) -> Draft:
        find(conversation_id)
        draft = store.draft(conversation_id)
        if draft is None:
            raise HTTPException(404, "this conversation has no draft")
        return draft

    def project() -> Path:
        if project_dir is None or not project_dir.is_dir():
            raise HTTPException(404, "no project folder")
        return project_dir

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(PAGE, media_type="text/html")

    @app.post("/api/conversations", status_code=201)
    def create_conversation(body: NewConversation | None = None) -> dict:
        return {"id": store.create_conversation(body.title if body else "")}

    @app.get("/api/conversations")
    def list_conversations() -> list[dict]:
        return [asdict(conversation) for conversation in store.conversations()]

    @app.get("/api/conversations/{conversation_id}")
    def read_conversation(conversation_id: int) -> dict:
        title = find(conversation_id).title
        messages = [asdict(message) for message in store.messages(conversation_id)]
        return {"id": conversation_id, "title": title, "messages": messages}

    @app.post("/api/conversations/{conversation_id}/messages")
    def send_message(conversation_id: int, body: NewMessage) -> StreamingResponse:
        if not body.text.strip():
            raise HTTPException(422, "text must not be empty")
        find(conversation_id)
        store.add_message(conversation_id, "user", body.text)
        # a synchronous generator: the server runs it in a thread, so a blocking turn does not stall other requests
        events = _answer(store, run_turn, conversation_id, body.text, project_dir)
        return StreamingResponse(events, media_type="text/event-stream")

    @app.get("/api/conversations/{conversation_id}/draft")
    def read_draft(conversation_id: int) -> dict:
        draft = newest_draft(conversation_id)
        return {key: value for key, value in asdict(draft).items() if key != "created"}

    @app.post("/api/conversations/{conversation_id}/draft/approve")
    def approve_draft(conversation_id: int, body: Approval) -> dict:
        if project_dir is None:
            raise HTTPException(409, "no project directory: start specdesk with --project DIR to approve specs")
        with deciding:
            draft = newest_draft(conversation_id)
            if draft.id != body.draft_id:
                raise HTTPException(409, "this is not the newest draft of the conversation")
            if draft.status != "draft":
                raise HTTPException(409, f"the draft is already {draft.status}")
            if draft.problems:
                raise HTTPException(409, "the draft still has problems")
            try:
                path, number = _write_spec(project_dir, draft.markdown)
            except FileExistsError as error:
                raise HTTPException(409, f"cannot write the spec, something is in the way: {error}") from error
            store.set_draft_status(draft.id, "approved", str(path))
        return {"path": str(path), "number": number}

    @app.post("/api/conversations/{conversation_id}/draft/reject")
    def reject_draft(conversation_id: int) -> dict:
        with deciding:
            draft = newest_draft(conversation_id)
            # the path of an approved draft stays: its file is still there
            store.set_draft_status(draft.id, "rejected", draft.path)
        return {"status": "rejected"}

    @app.get("/api/context")
    def context() -> dict:
        if project_dir is None or not project_dir.is_dir():
            raise HTTPException(404, "no project folder")
        return {
            "project": project_dir.resolve().name,
            "test_command": detect_test_command(project_dir),
            "next_number": next_task_number(project_dir),
        }

    @app.get("/api/tasks")
    def tasks() -> dict:
        return {"tasks": [asdict(task) for task in list_tasks(project())]}

    @app.get("/api/tasks/{number}")
    def read_task(number: str) -> dict:
        folder = project()
        # only a number that matches is looked up, and the paths are built from the task found, not from the input
        if re.fullmatch(r"[0-9]{3}", number):
            for task in list_tasks(folder):
                if task.number == number:
                    return _task_with_files(folder, task)
        raise HTTPException(404, "unknown task")

    @app.post("/api/tasks/{number}/run", status_code=202)
    def run_task(number: str) -> dict:
        try:
            queue_task(project(), number)
        except QueueError as error:
            raise HTTPException(404 if error.reason == "unknown-task" else 409, error.reason) from error
        return {"queued": number}

    @app.post("/api/tasks/{number}/pr", status_code=201)
    def open_task_pull_request(number: str, body: NewPullRequest) -> dict:
        try:
            return {"url": pr_opener(project(), number, body.issue)}
        except PullRequestError as error:
            if error.reason in ("unknown-task", "no-branch"):
                raise HTTPException(404, error.reason) from error
            if error.reason == "not-green":
                raise HTTPException(409, error.reason) from error
            raise HTTPException(502, str(error)) from error

    @app.get("/api/issues")
    def issues() -> dict:
        try:
            found = issue_source.list_issues(project())
        except GithubError as error:
            raise HTTPException(502, f"{error.reason}: {error.detail}") from error
        return {"issues": [{"number": issue.number, "title": issue.title, "url": issue.url, "labels": issue.labels}
                           for issue in found]}

    @app.post("/api/issues/{number}/conversation", status_code=201)
    def create_issue_conversation(number: str) -> dict:
        folder = project()
        # the length limit also keeps int() away from absurdly long input
        if not re.fullmatch(r"[0-9]{1,18}", number) or int(number) == 0:
            raise HTTPException(404, "unknown issue")
        try:
            issue = issue_source.get_issue(folder, int(number))
        except GithubError as error:
            raise HTTPException(502, f"{error.reason}: {error.detail}") from error
        conversation_id = store.create_conversation(f"Issue #{issue.number}: {issue.title}")
        return {"conversation_id": conversation_id, "draft": issue_prompt(issue)}

    @app.get("/api/agent")
    def agent() -> dict:
        return asdict(agent_state(project()))

    @app.get("/api/history")
    def history() -> dict:
        return {"runs": [asdict(run) for run in job_history(project())]}

    @app.get("/api/usage")
    def usage() -> dict:
        cost = store.total_cost()
        # only the intake chat records usage; total_cost_usd stays for the page
        return {**_latest_numbers(store), "total_cost_usd": cost, "chat_cost_usd": cost}

    if panel_dir is not None and (panel_dir / "index.html").is_file():
        app.mount("/panel", StaticFiles(directory=panel_dir, html=True))

    return app
