"""The queue of a spec-forge project, kept in its files: read the tasks and the agent state, and queue a task."""

import json
import os
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path

_SPEC_NAME = re.compile(r"([0-9]{3,})-(.+)\.md")
_TITLE = re.compile(r"# Task [0-9]{3,}:(.*)")
_HEADER = re.compile(r"(?:Status|Depends on|Model|Turns):")
_FIELD = re.compile(r"(Status|Depends on|Model|Turns):")
_VERDICT = re.compile(r"^Verdict:[ \t]*([A-Z]+(?:-[A-Z]+)*)(?![\w-])", re.MULTILINE)
_AGENT_LINE = re.compile(r"(\S+)\s+(?:RUNNING\s+([0-9]{3,})|DONE\s+([0-9]{3,})\s+([\w-]+)(?:\s.*)?|idle(?:\s.*)?)")


@dataclass(frozen=True)
class Task:
    number: str
    slug: str
    title: str
    status: str
    model: str
    turns: int | None
    depends_on: str
    verdict: str | None
    started: str | None
    finished: str | None


@dataclass(frozen=True)
class AgentState:
    state: str  # running, idle or unknown
    job: str | None
    time: str | None
    outcome: str | None


@dataclass(frozen=True)
class JobRun:
    job: str
    started: str
    finished: str | None
    seconds: int | None
    outcome: str | None
    exit: int | None


class QueueError(Exception):
    """A task cannot be queued or accepted; reason is unknown-task, not-todo, already-queued, agent-busy or nothing-to-accept."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _read(path: Path) -> str:
    """Return the text of a file, or "" when it is missing or cannot be read; bad bytes are replaced."""
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _spec_files(folder: Path) -> list[tuple[str, str, str]]:
    """The specs of a folder as (number, slug, file name), sorted by number."""
    found = []
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                match = _SPEC_NAME.fullmatch(entry.name)
                try:
                    if match and entry.is_file():
                        found.append((match[1], match[2], entry.name))
                except OSError:
                    continue
    except OSError:
        return []
    return sorted(found, key=lambda spec: (int(spec[0]), spec[1]))


def _header(lines: list[str]) -> dict[str, str]:
    """The fields of the header line, which stands before the first section."""
    for line in lines:
        if line.startswith("## "):
            break
        if _HEADER.match(line):
            parts = _FIELD.split(line)
            return {name: value.strip() for name, value in zip(parts[1::2], parts[2::2])}
    return {}


def _events(project_dir: Path) -> Iterator[tuple[str, str, str, dict]]:
    """The events in file order as (job, event name, time, record); lines that cannot be understood are skipped."""
    for line in _read(project_dir / ".spec-forge" / "events.jsonl").split("\n"):
        try:
            record = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(record, dict):
            continue
        job, event, time = (record.get(key) for key in ("job", "event", "time"))
        if all(isinstance(value, str) for value in (job, event, time)):
            yield job, event, time, record


def _job_times(project_dir: Path) -> dict[tuple[str, str], str]:
    """The time of the last event of every (job, event name)."""
    return {(job, event): time for job, event, time, _ in _events(project_dir)}


def _seconds(started: str, finished: str) -> int | None:
    """The whole seconds from one time to the other; None when that cannot be told or the finish is earlier."""
    try:
        duration = datetime.fromisoformat(finished) - datetime.fromisoformat(started)
    except (ValueError, TypeError):  # TypeError: only one of the times has an offset
        return None
    return None if duration < timedelta(0) else duration // timedelta(seconds=1)


def job_history(project_dir: Path, limit: int = 20) -> list[JobRun]:
    """The runs of the agent's jobs, the latest start first, at most `limit`."""
    runs: list[JobRun] = []
    unfinished: dict[str, int] = {}  # job -> index of its latest run without a finish
    for job, event, time, record in _events(project_dir):
        if event == "job_started":
            unfinished[job] = len(runs)
            runs.append(JobRun(job, time, None, None, None, None))
        elif event == "job_finished" and job in unfinished:
            index = unfinished.pop(job)
            outcome, code = record.get("outcome"), record.get("exit")
            runs[index] = replace(
                runs[index],
                finished=time,
                seconds=_seconds(runs[index].started, time),
                outcome=outcome if isinstance(outcome, str) else None,
                exit=code if type(code) is int else None,  # not a bool
            )
    return runs[::-1][:limit]


def report_text(project_dir: Path, number: str, run=subprocess.run) -> str | None:
    """The report of a task from the working tree, else from its branch task/NNN; None when neither gives it."""
    name = f"Docs/Reports/{number}.md"
    try:
        return (project_dir / name).read_text(encoding="utf-8-sig", errors="replace")
    except FileNotFoundError:
        pass
    except OSError:
        return None  # the file is there but cannot be read: the branch must not stand in for it
    try:
        result = run(["git", "show", f"task/{number}:{name}"], cwd=project_dir, capture_output=True,
                     encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.removeprefix("﻿") if result.returncode == 0 else None


def list_tasks(project_dir: Path, run=None) -> list[Task]:
    """One task per spec in Docs/Tasks, sorted by number, with its report's verdict and its job's times."""
    folder = project_dir / "Docs" / "Tasks"
    times = _job_times(project_dir)
    tasks = []
    for number, slug, name in _spec_files(folder):
        lines = _read(folder / name).splitlines()
        title = _TITLE.match(lines[0]) if lines else None
        header = _header(lines)
        turns = header.get("Turns", "")
        # subprocess.run is looked up here, not bound as a default, so that tests can replace it
        verdict = _VERDICT.search(report_text(project_dir, number, run or subprocess.run) or "")
        found = verdict[1] if verdict else None
        # a person accepted the result by hand: a verdict that asked for a look becomes ACCEPTED
        if found is not None and found != "GREEN" and _accepted_file(project_dir, number).exists():
            found = "ACCEPTED"
        tasks.append(
            Task(
                number=number,
                slug=slug,
                title=(title[1].strip() if title else "") or slug,
                status=header.get("Status", ""),
                model=header.get("Model", ""),
                turns=int(turns) if re.fullmatch(r"[0-9]{1,9}", turns) else None,
                depends_on=header.get("Depends on", ""),
                verdict=found,
                started=times.get((number, "job_started")),
                finished=times.get((number, "job_finished")),
            )
        )
    return tasks


def agent_state(project_dir: Path) -> AgentState:
    """What the last line of the agent's status file says; unknown when it says none of running, done and idle."""
    lines = _read(project_dir / ".spec-forge" / "agent_status.txt").strip().split("\n")
    match = _AGENT_LINE.fullmatch(lines[-1].strip())
    if match is None:
        return AgentState("unknown", None, None, None)
    time, running, done, outcome = match.groups()
    return AgentState("running" if running else "idle", running or done, time, outcome)


def _accepted_file(project_dir: Path, number: str) -> Path:
    return project_dir / ".spec-forge" / "accepted" / number


def accept_task(project_dir: Path, number: str) -> None:
    """Mark a finished task that was not green as accepted by hand; or raise QueueError."""
    task = None
    if re.fullmatch(r"[0-9]{3}", number):
        task = next((task for task in list_tasks(project_dir) if task.number == number), None)
    if task is None:
        raise QueueError("unknown-task")
    if task.verdict is None or task.verdict in ("GREEN", "ACCEPTED"):
        raise QueueError("nothing-to-accept")
    path = _accepted_file(project_dir, number)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(datetime.now().isoformat(timespec="seconds"), encoding="utf-8")


def queue_task(project_dir: Path, number: str, comment: str = "") -> Path:
    """Write the empty file that makes spec-forge take task `number`, and return its path; or raise QueueError.

    A comment is added to the spec first, as feedback for the next run; a new run also clears an acceptance."""
    task = None
    if re.fullmatch(r"[0-9]{3}", number):
        task = next((task for task in list_tasks(project_dir) if task.number == number), None)
    if task is None:
        raise QueueError("unknown-task")
    if task.status.lower() != "todo":
        raise QueueError("not-todo")
    path = project_dir / ".spec-forge" / "inbox" / f"{task.number}.run"
    if path.exists():
        raise QueueError("already-queued")
    if agent_state(project_dir).state == "running":
        raise QueueError("agent-busy")
    path.parent.mkdir(parents=True, exist_ok=True)
    if comment.strip():
        spec = project_dir / "Docs" / "Tasks" / f"{task.number}-{task.slug}.md"
        with spec.open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"\n## Feedback after the last run\n{comment.strip()}\n")
    _accepted_file(project_dir, task.number).unlink(missing_ok=True)
    try:
        path.open("x").close()
    except FileExistsError as error:
        # another request wrote it since the check above
        raise QueueError("already-queued") from error
    return path
