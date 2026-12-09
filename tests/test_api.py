import json

import pytest
from fastapi.testclient import TestClient

from specdesk.api import create_app
from specdesk.runner import ClaudeError
from specdesk.store import Store
from specdesk.stream import StreamEvent


class FakeRunner:
    """Replays one scripted turn per call; an exception in a script is raised at that point."""

    def __init__(self, store):
        self.store = store
        self.turns = []
        self.calls = []
        self.stored_at_call = []

    def __call__(self, prompt, resume, system_prompt):
        self.calls.append((prompt, resume))
        self.stored_at_call.append([(m.role, m.text) for c in self.store.conversations() for m in self.store.messages(c.id)])
        for item in self.turns.pop(0):
            if isinstance(item, Exception):
                raise item
            yield item


def turn(*texts, session="s1", cost=0.0):
    return [
        StreamEvent("session", session_id=session),
        *[StreamEvent("text", text=text) for text in texts],
        StreamEvent("result", text="".join(texts), session_id=session, cost_usd=cost),
    ]


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


@pytest.fixture
def runner(store):
    return FakeRunner(store)


@pytest.fixture
def client(store, runner):
    with TestClient(create_app(store, runner)) as client:
        yield client


def new_conversation(client, **body):
    response = client.post("/api/conversations", json=body)
    assert response.status_code == 201
    return response.json()["id"]


def send(client, conversation, text):
    """Post a message and return the answer as a list of (event, data)."""
    response = client.post(f"/api/conversations/{conversation}/messages", json={"text": text})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = []
    for block in response.text.split("\n\n"):
        if block:
            name, data = block.split("\n")
            events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events


def history(client, conversation):
    return [(m["role"], m["text"]) for m in client.get(f"/api/conversations/{conversation}").json()["messages"]]


def test_conversations_can_be_created_listed_and_read(client):
    first = new_conversation(client, title="first")
    response = client.post("/api/conversations")  # the body is optional
    assert response.status_code == 201
    second = response.json()["id"]

    assert [(c["id"], c["title"]) for c in client.get("/api/conversations").json()] == [
        (second, f"Conversation {second}"),
        (first, "first"),
    ]
    assert client.get(f"/api/conversations/{first}").json() == {"id": first, "title": "first", "messages": []}
    assert client.get("/api/conversations/999").status_code == 404


def test_message_is_stored_first_and_answered_as_events(client, runner):
    conversation = new_conversation(client)
    runner.turns = [turn("Hel", "lo\n\nthere")]

    events = send(client, conversation, "hi")

    assert runner.calls == [("hi", None)]
    assert runner.stored_at_call == [[("user", "hi")]]
    assert events == [
        ("text", {"text": "Hel"}),
        ("text", {"text": "lo\n\nthere"}),
        ("done", {"session_id": "s1", "cost_usd": 0.0}),
    ]


def test_answer_and_session_are_saved_and_resumed(client, runner, store):
    conversation = new_conversation(client)
    runner.turns = [turn("one ", "two", session="s1"), turn("three", session="s2")]

    send(client, conversation, "first")
    assert history(client, conversation) == [("user", "first"), ("assistant", "one two")]
    assert store.session(conversation) == "s1"

    send(client, conversation, "second")
    assert runner.calls[1] == ("second", "s1")
    assert store.session(conversation) == "s2"


def test_usage_events_are_recorded_with_cost_and_forwarded(client, runner, store):
    conversation = new_conversation(client)
    usage = StreamEvent("usage", five_hour=0.25, seven_day=0.5, resets_at=1000)
    runner.turns = [[usage, *turn("ok", cost=0.07)]]

    events = send(client, conversation, "hi")

    assert events[0] == ("usage", {"five_hour": 0.25, "seven_day": 0.5, "resets_at": 1000})
    assert events[-1] == ("done", {"session_id": "s1", "cost_usd": 0.07})
    latest = store.latest_usage()
    assert (latest.five_hour, latest.seven_day, latest.resets_at) == (0.25, 0.5, 1000)
    assert store.total_cost() == 0.07


def test_failed_turn_sends_error_and_keeps_only_the_user_message(client, runner, store):
    conversation = new_conversation(client)
    usage = StreamEvent("usage", five_hour=0.9)
    runner.turns = [[usage, StreamEvent("text", text="half"), ClaudeError("claude broke")]]

    events = send(client, conversation, "hi")

    assert events[-1] == ("error", {"message": "claude broke"})
    assert "done" not in [name for name, _ in events]
    assert history(client, conversation) == [("user", "hi")]
    assert store.session(conversation) is None
    assert store.latest_usage().five_hour == 0.9


def test_error_result_sends_error_and_keeps_its_cost(client, runner, store):
    conversation = new_conversation(client)
    runner.turns = [[StreamEvent("result", text="limit reached", session_id="s1", cost_usd=0.5, is_error=True)]]

    events = send(client, conversation, "hi")

    assert events == [("error", {"message": "limit reached"})]
    assert history(client, conversation) == [("user", "hi")]
    assert store.session(conversation) is None
    assert store.total_cost() == 0.5


def test_blank_text_and_unknown_conversation_are_rejected(client, runner, store):
    conversation = new_conversation(client)

    for text in ("", "  \n\t "):
        assert client.post(f"/api/conversations/{conversation}/messages", json={"text": text}).status_code == 422
    for unknown in (999, 10**30):
        assert client.post(f"/api/conversations/{unknown}/messages", json={"text": "hi"}).status_code == 404

    assert history(client, conversation) == []
    assert runner.calls == []


def test_conversations_do_not_share_a_session(client, runner, store):
    first = new_conversation(client)
    second = new_conversation(client)
    runner.turns = [turn("a", session="s1"), turn("b", session="s2"), turn("c", session="s1")]

    send(client, first, "to first")
    send(client, second, "to second")
    send(client, first, "again")

    assert [resume for _, resume in runner.calls] == [None, None, "s1"]
    assert (store.session(first), store.session(second)) == ("s1", "s2")


def test_usage_endpoint_reflects_records_and_sums_cost(client, runner):
    assert client.get("/api/usage").json() == {
        "five_hour": None,
        "seven_day": None,
        "resets_at": None,
        "total_cost_usd": 0.0,
        "chat_cost_usd": 0.0,
    }
    conversation = new_conversation(client)
    runner.turns = [
        [StreamEvent("usage", five_hour=0.1, seven_day=0.2, resets_at=10), *turn("a", cost=0.25)],
        [
            StreamEvent("usage", five_hour=0.3, seven_day=0.4, resets_at=20),
            StreamEvent("usage", five_hour=0.5, seven_day=0.6, resets_at=30),
            *turn("b", cost=0.5),
        ],
        turn("c", cost=1.0),  # no usage event: the cost counts, the known window stays
    ]

    for text in ("one", "two", "three"):
        send(client, conversation, text)

    assert client.get("/api/usage").json() == {
        "five_hour": 0.5,
        "seven_day": 0.6,
        "resets_at": 30,
        "total_cost_usd": 1.75,
        "chat_cost_usd": 1.75,
    }


def test_deleting_a_conversation_through_the_api(client):
    first = client.post("/api/conversations", json={"title": "one"}).json()["id"]
    second = client.post("/api/conversations", json={"title": "two"}).json()["id"]

    assert client.delete(f"/api/conversations/{first}").status_code == 204

    assert [c["id"] for c in client.get("/api/conversations").json()] == [second]
    assert client.get(f"/api/conversations/{first}").status_code == 404
    assert client.delete(f"/api/conversations/{first}").status_code == 404


def test_renaming_a_conversation_through_the_api(client):
    chat = client.post("/api/conversations", json={"title": "old"}).json()["id"]

    assert client.patch(f"/api/conversations/{chat}", json={"title": "  new name "}).status_code == 204

    assert client.get("/api/conversations").json()[0]["title"] == "new name"
    assert client.patch(f"/api/conversations/{chat}", json={"title": "   "}).status_code == 422
    assert client.patch("/api/conversations/999", json={"title": "x"}).status_code == 404
