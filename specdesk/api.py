"""The chat over HTTP; answers are streamed as server-sent events."""

import json
from collections.abc import Callable, Iterator
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from specdesk.runner import ClaudeError
from specdesk.store import ConversationInfo, Store
from specdesk.stream import StreamEvent

TurnRunner = Callable[[str, str | None], Iterator[StreamEvent]]
PAGE = Path(__file__).parent / "static" / "index.html"


class NewConversation(BaseModel):
    title: str = ""


class NewMessage(BaseModel):
    text: str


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


def _answer(store: Store, run_turn: TurnRunner, conversation_id: int, prompt: str) -> Iterator[str]:
    parts: list[str] = []
    usages: list[dict] = []
    session_id = ""
    cost_usd = 0.0
    error = None
    try:
        for event in run_turn(prompt, store.session(conversation_id)):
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
    except ClaudeError as failure:
        error = str(failure)
    finally:
        # also when the turn fails or the client goes away: what was spent stays counted
        _record(store, usages, cost_usd)

    if error is not None:
        yield _sse("error", {"message": error})
        return
    if parts:
        store.add_message(conversation_id, "assistant", "".join(parts))
    if session_id:
        store.set_session(conversation_id, session_id)
    yield _sse("done", {"session_id": session_id, "cost_usd": cost_usd})


def create_app(store: Store, run_turn: TurnRunner) -> FastAPI:
    app = FastAPI(title="specdesk")

    def find(conversation_id: int) -> ConversationInfo:
        for conversation in store.conversations():
            if conversation.id == conversation_id:
                return conversation
        raise HTTPException(404, "unknown conversation")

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
        return StreamingResponse(_answer(store, run_turn, conversation_id, body.text), media_type="text/event-stream")

    @app.get("/api/usage")
    def usage() -> dict:
        return {**_latest_numbers(store), "total_cost_usd": store.total_cost()}

    return app
