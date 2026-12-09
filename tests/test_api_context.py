"""The project context: in the system prompt of every turn and at GET /api/context."""

import pytest
from fastapi.testclient import TestClient

from specdesk import api
from specdesk.context import project_summary
from specdesk.intake import INTAKE_PROMPT
from specdesk.store import Store
from specdesk.stream import StreamEvent


class FakeRunner:
    """Records the system prompt of every turn and answers with plain talk."""

    def __init__(self):
        self.system_prompts = []

    def __call__(self, prompt, resume, system_prompt):
        self.system_prompts.append(system_prompt)
        yield StreamEvent("text", text="hello")
        yield StreamEvent("result", text="hello", session_id="s1")


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


@pytest.fixture
def runner():
    return FakeRunner()


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "notes"
    (folder / "Docs" / "Tasks").mkdir(parents=True)
    (folder / "Docs" / "Tasks" / "007-search.md").write_text("# Task 007: search\n", encoding="utf-8")
    return folder


def client_for(store, runner, project_dir):
    return TestClient(api.create_app(store, runner, project_dir))


def send(client):
    conversation = client.post("/api/conversations", json={}).json()["id"]
    response = client.post(f"/api/conversations/{conversation}/messages", json={"text": "hi"})
    assert response.status_code == 200
    return response.text


def test_the_system_prompt_is_the_intake_prompt_and_the_project_summary(store, runner, project):
    with client_for(store, runner, project) as client:
        send(client)
    system = runner.system_prompts[0]
    assert system.startswith(INTAKE_PROMPT)
    assert system.endswith(project_summary(project))
    assert system == f"{INTAKE_PROMPT}\n\n{project_summary(project)}"


def test_without_a_project_folder_the_system_prompt_is_only_the_intake_prompt(store, runner):
    with client_for(store, runner, None) as client:
        send(client)
    assert runner.system_prompts == [INTAKE_PROMPT]


def test_a_file_created_between_two_turns_is_in_the_second_summary(store, runner, project):
    with client_for(store, runner, project) as client:
        send(client)
        (project / "added_later.py").write_text("", encoding="utf-8")
        send(client)
    first, second = runner.system_prompts
    assert "added_later.py" not in first
    assert "added_later.py" in second


def test_context_returns_the_project_the_test_command_and_the_next_number(store, runner, project):
    (project / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    with client_for(store, runner, project) as client:
        response = client.get("/api/context")
    assert response.status_code == 200
    assert response.json() == {"project": "notes", "test_command": "uv run pytest", "next_number": "008"}
    assert "Next number: 008" in project_summary(project)


def test_context_has_a_null_test_command_when_none_is_detected(store, runner, project):
    with client_for(store, runner, project) as client:
        assert client.get("/api/context").json()["test_command"] is None


def test_the_page_the_summary_and_an_approval_use_the_same_number(store, runner, project):
    # a folder is not a spec: nothing counts it
    (project / "Docs" / "Tasks" / "020-folder.md").mkdir()
    with client_for(store, runner, project) as client:
        conversation = client.post("/api/conversations", json={}).json()["id"]
        draft = store.save_draft(conversation, "# Task 001: export\n", [])
        number = client.get("/api/context").json()["next_number"]
        assert f"Next number: {number}" in project_summary(project)
        approved = client.post(f"/api/conversations/{conversation}/draft/approve", json={"draft_id": draft})
    assert approved.json()["number"] == number == "008"


@pytest.mark.parametrize("folder", [None, "missing"])
def test_context_without_a_project_folder_is_not_found(store, runner, tmp_path, folder):
    with client_for(store, runner, folder and tmp_path / folder) as client:
        assert client.get("/api/context").status_code == 404


@pytest.mark.parametrize("failure", [PermissionError("unreadable"), ValueError("too long")])
def test_a_failing_summary_leaves_the_intake_prompt_alone(store, runner, project, monkeypatch, failure):
    def fail(project_dir):
        raise failure

    monkeypatch.setattr(api, "project_summary", fail)
    with client_for(store, runner, project) as client:
        answer = send(client)
    assert runner.system_prompts == [INTAKE_PROMPT]
    assert "event: done" in answer
    assert "event: error" not in answer
