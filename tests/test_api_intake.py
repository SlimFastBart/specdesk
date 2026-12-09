import pytest
from fastapi.testclient import TestClient

import specdesk.api as api
from specdesk.api import create_app
from specdesk.intake import INTAKE_PROMPT
from specdesk.runner import ClaudeError
from specdesk.store import Store
from specdesk.stream import StreamEvent
from tests.test_api import history, new_conversation, send, turn

GOOD = """# Task 042: Greet the user

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Greet the user.

## Scope
- `greet.py` (new)

## Do not touch
- nothing else

## Acceptance criteria
1. `greet()` returns `hello`.
2. `greet("Ann")` returns `hello Ann`.

## Tests
One test per criterion."""

BAD = GOOD.replace("Turns: 60", "Turns: 5")


def spec(markdown):
    return f"<spec>\n{markdown}\n</spec>"


class FakeRunner:
    """Replays one scripted turn per call; an exception in a script is raised at that point."""

    def __init__(self):
        self.turns = []
        self.calls = []

    def __call__(self, prompt, resume, system_prompt):
        self.calls.append((prompt, resume, system_prompt))
        for item in self.turns.pop(0):
            if isinstance(item, Exception):
                raise item
            yield item


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


@pytest.fixture
def runner():
    return FakeRunner()


@pytest.fixture
def client(store, runner, tmp_path):
    with TestClient(create_app(store, runner, tmp_path)) as client:
        yield client


@pytest.fixture
def conversation(client):
    return new_conversation(client)


def draft_of(client, conversation):
    return client.get(f"/api/conversations/{conversation}/draft")


def approve(client, conversation, draft_id):
    return client.post(f"/api/conversations/{conversation}/draft/approve", json={"draft_id": draft_id})


def files(project):
    return sorted(path.name for path in project.rglob("*") if path.is_file())


def test_every_turn_gets_the_intake_prompt(client, runner, conversation):
    runner.turns = [turn(spec(BAD)), turn(spec(GOOD)), turn("bye")]

    send(client, conversation, "one")
    send(client, conversation, "two")

    systems = [system for _, _, system in runner.calls]
    assert len(systems) == 3  # the repair too
    # followed by the summary of the project folder
    assert all(system.startswith(f"{INTAKE_PROMPT}\n\nProject: ") for system in systems)


def test_a_flawed_spec_is_repaired_in_the_same_conversation_without_streaming(client, runner, store, conversation):
    usage = StreamEvent("usage", five_hour=0.5)
    runner.turns = [
        turn(spec(BAD), session="s1", cost=0.25),
        [usage, *turn("<spec>\n", GOOD, "\n</spec>", session="s2", cost=0.5)],
    ]

    events = send(client, conversation, "greet")

    prompt, resume, _ = runner.calls[1]
    assert "Turns must be between 20 and 150" in prompt
    assert resume == "s1"
    assert [name for name, _ in events] == ["text", "spec", "done"]
    assert events[0] == ("text", {"text": spec(BAD)})
    assert events[1][1]["markdown"] == GOOD
    assert store.session(conversation) == "s2"
    assert store.total_cost() == 0.75
    assert store.latest_usage().five_hour == 0.5


@pytest.mark.parametrize(
    "failure",
    [
        [ClaudeError("gone")],
        [StreamEvent("result", text="limit", session_id="s2", cost_usd=0.5, is_error=True)],
    ],
)
def test_a_failed_repair_keeps_the_draft_and_the_session(client, runner, store, conversation, failure):
    runner.turns = [turn(spec(BAD), session="s1"), failure]

    events = send(client, conversation, "greet")

    assert [name for name, _ in events] == ["text", "spec", "done"]
    assert events[1][1]["markdown"] == BAD
    assert store.session(conversation) == "s1"


def test_questions_spec_and_chat_events(client, runner, conversation):
    runner.turns = [
        turn("<questions>\n1. Which language?\n</questions>"),
        turn(spec(GOOD)),
        turn("Hello."),
    ]

    questions = send(client, conversation, "one")
    drafted = send(client, conversation, "two")
    chat = send(client, conversation, "three")

    assert [name for name, _ in questions] == ["text", "questions", "done"]
    assert questions[1][1] == {"items": ["Which language?"]}
    assert [name for name, _ in drafted] == ["text", "spec", "done"]
    draft_id = draft_of(client, conversation).json()["id"]
    assert drafted[1][1] == {"markdown": GOOD, "problems": [], "draft_id": draft_id}
    assert [name for name, _ in chat] == ["text", "done"]


def test_the_stored_message_is_the_text_the_client_saw(client, runner, conversation):
    runner.turns = [turn("Here:\n", spec(BAD)), turn(spec(GOOD))]

    send(client, conversation, "greet")

    assert history(client, conversation) == [("user", "greet"), ("assistant", "Here:\n" + spec(BAD))]


def test_the_newest_draft_can_be_read(client, runner, conversation):
    assert draft_of(client, conversation).status_code == 404
    assert draft_of(client, 999).status_code == 404
    runner.turns = [turn(spec(GOOD)), turn(spec(BAD)), turn("no repair")]

    send(client, conversation, "one")
    send(client, conversation, "two")

    draft = draft_of(client, conversation).json()
    assert draft.pop("problems") == ["Turns must be between 20 and 150, found 5"]
    assert draft == {"id": 2, "markdown": BAD, "status": "draft", "path": None}


def test_approve_writes_the_next_numbered_file(client, runner, conversation, tmp_path):
    runner.turns = [turn(spec(GOOD)), turn(spec(GOOD.replace("Greet the user", "Say: Hello, " + "very " * 20)))]
    send(client, conversation, "one")

    response = approve(client, conversation, 1)

    assert response.status_code == 200
    first = tmp_path / "Docs" / "Tasks" / "001-greet-the-user.md"
    assert response.json() == {"path": str(first), "number": "001"}
    assert first.read_bytes() == (GOOD.replace("Task 042", "Task 001") + "\n").encode()
    draft = draft_of(client, conversation).json()
    assert (draft["status"], draft["path"]) == ("approved", str(first))

    (first.parent / "007-old.md").write_text("old", encoding="utf-8")
    (first.parent / "notes.md").write_text("no number", encoding="utf-8")
    send(client, conversation, "two")

    response = approve(client, conversation, 2)

    assert response.json()["number"] == "008"
    name = "008-say-hello-very-very-very-very-very-very.md"
    assert response.json()["path"] == str(first.parent / name)
    assert len(name.removeprefix("008-").removesuffix(".md")) <= 40
    assert (first.parent / name).read_text(encoding="utf-8").startswith("# Task 008: Say: Hello, very")


def test_approve_refuses_what_must_not_be_written(client, runner, conversation, tmp_path, monkeypatch):
    other = new_conversation(client)
    runner.turns = [turn(spec(BAD)), turn("no repair"), turn(spec(GOOD)), turn(spec(GOOD))]
    assert approve(client, conversation, 1).status_code == 404  # no draft yet

    send(client, conversation, "flawed")
    assert approve(client, conversation, 1).status_code == 409
    send(client, conversation, "good")
    send(client, other, "good")
    assert approve(client, conversation, 1).status_code == 409  # not the newest
    assert approve(client, conversation, 3).status_code == 409  # of the other conversation
    assert approve(client, 999, 2).status_code == 404
    assert files(tmp_path) == []

    assert approve(client, conversation, 2).status_code == 200
    assert approve(client, conversation, 2).status_code == 409  # already approved
    assert files(tmp_path) == ["001-greet-the-user.md"]

    existing = tmp_path / "Docs" / "Tasks" / "001-greet-the-user.md"
    existing.write_text("mine", encoding="utf-8")
    monkeypatch.setattr(api, "next_task_number", lambda project_dir: "001")  # as if the file appeared just now
    assert approve(client, other, 3).status_code == 409
    assert existing.read_text(encoding="utf-8") == "mine"
    assert draft_of(client, other).json()["status"] == "draft"


def test_a_draft_with_missing_paths_cannot_be_approved(client, runner, conversation, tmp_path):
    missing = GOOD.replace("`greet.py` (new)", "`greet.py`")
    runner.turns = [turn(spec(missing)), turn(spec(missing))]

    events = send(client, conversation, "greet")

    assert "'greet.py'" in runner.calls[1][0]
    draft = draft_of(client, conversation).json()
    assert len(draft["problems"]) == 1 and "'greet.py'" in draft["problems"][0]
    assert events[1][1]["problems"] == draft["problems"]
    assert approve(client, conversation, draft["id"]).status_code == 409
    assert files(tmp_path) == []


def test_reject_marks_the_newest_draft(client, runner, conversation, tmp_path):
    reject = f"/api/conversations/{conversation}/draft/reject"
    assert client.post(reject).status_code == 404
    runner.turns = [turn(spec(GOOD))]
    send(client, conversation, "greet")

    assert client.post(reject).status_code == 200

    assert draft_of(client, conversation).json()["status"] == "rejected"
    assert approve(client, conversation, 1).status_code == 409
    assert files(tmp_path) == []


def test_approve_without_a_project_directory(store, runner):
    runner.turns = [turn(spec(GOOD))]
    with TestClient(create_app(store, runner)) as client:
        conversation = new_conversation(client)
        send(client, conversation, "greet")

        response = approve(client, conversation, 1)

        assert response.status_code == 409
        assert "--project" in response.json()["detail"]
        assert draft_of(client, conversation).json()["status"] == "draft"
