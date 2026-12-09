"""The task list and the agent state at GET /api/tasks, GET /api/tasks/{number} and GET /api/agent."""

import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from specdesk import api
from specdesk.store import Store

SPEC = "# Task 002: search\n\nStatus: todo   Depends on: 001   Model: sonnet   Turns: 30\n\n## Goal\nFind notes.\n"


@pytest.fixture(autouse=True)
def branches(monkeypatch):
    """A fake git: `git show` answers from this dict (task number -> report text)."""
    reports = {}

    def run(args, **kwargs):
        number = args[2].split(":")[0].removeprefix("task/")
        if number in reports:
            return subprocess.CompletedProcess(args, 0, reports[number], "")
        return subprocess.CompletedProcess(args, 128, "", "fatal: invalid object name")

    monkeypatch.setattr(subprocess, "run", run)
    return reports


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "notes"
    tasks = folder / "Docs" / "Tasks"
    tasks.mkdir(parents=True)
    (folder / "Docs" / "Reports").mkdir()
    (folder / ".spec-forge").mkdir()
    # written out of order
    (tasks / "010-export.md").write_text("# Task 010: export\n", encoding="utf-8")
    (tasks / "002-search.md").write_text(SPEC, encoding="utf-8", newline="\n")
    return folder


def client_for(project_dir):
    # no route here reaches the model
    return TestClient(api.create_app(Store(":memory:"), None, project_dir))


SEARCH = {
    "number": "002",
    "slug": "search",
    "title": "search",
    "status": "todo",
    "model": "sonnet",
    "turns": 30,
    "depends_on": "001",
    "verdict": None,
    "started": None,
    "finished": None,
}


def test_the_task_list_has_every_field_in_number_order(project):
    with client_for(project) as client:
        response = client.get("/api/tasks")
    assert response.status_code == 200
    export = {
        **SEARCH,
        "number": "010",
        "slug": "export",
        "title": "export",
        "status": "",
        "model": "",
        "turns": None,
        "depends_on": "",
    }
    assert response.json() == {"tasks": [SEARCH, export]}


@pytest.mark.parametrize("folder", [None, "missing"])
@pytest.mark.parametrize("route", ["/api/tasks", "/api/tasks/002", "/api/agent", "/api/history"])
def test_without_a_project_folder_the_routes_are_not_found(tmp_path, folder, route):
    with client_for(folder and tmp_path / folder) as client:
        response = client.get(route)
    assert response.status_code == 404
    assert response.json() == {"detail": "no project folder"}


def test_one_task_comes_with_its_spec_and_report(project):
    with client_for(project) as client:
        without = client.get("/api/tasks/002")
        (project / "Docs" / "Reports" / "002.md").write_text("Verdict: GREEN\n", encoding="utf-8", newline="\n")
        with_report = client.get("/api/tasks/002")
    assert without.status_code == 200
    assert without.json() == {**SEARCH, "spec": SPEC, "report": None}
    assert with_report.json() == {**SEARCH, "verdict": "GREEN", "spec": SPEC, "report": "Verdict: GREEN\n"}


def test_one_task_comes_with_the_report_of_its_branch(project, branches):
    branches["002"] = "Verdict: GREEN\n"
    with client_for(project) as client:
        response = client.get("/api/tasks/002")
    assert response.status_code == 200
    assert response.json() == {**SEARCH, "verdict": "GREEN", "spec": SPEC, "report": "Verdict: GREEN\n"}


def test_an_unknown_number_is_not_found(project):
    with client_for(project) as client:
        response = client.get("/api/tasks/003")
    assert response.status_code == 404
    assert response.json() == {"detail": "unknown task"}


# slashes and dots are percent-encoded, or the client would resolve them before sending
@pytest.mark.parametrize(
    "number", ["..%2Fx", "001%2F..%2F..%2Fx", "..%5Cx", "001%5C..%5C..%5Cx", "%2E%2E", "2", "0002", "abc"]
)
def test_a_number_that_is_not_three_digits_reads_nothing(project, monkeypatch, number):
    (project / "x").write_text("secret", encoding="utf-8")
    (project / "Docs" / "x.md").write_text("secret", encoding="utf-8")
    read = []
    original = Path.read_text

    def recording(path, *args, **kwargs):
        read.append(path)
        return original(path, *args, **kwargs)

    with client_for(project) as client:
        monkeypatch.setattr(Path, "read_text", recording)
        response = client.get(f"/api/tasks/{number}")
    assert response.status_code == 404
    assert "secret" not in response.text
    assert read == []


def test_the_agent_state_has_every_field(project):
    status = project / ".spec-forge" / "agent_status.txt"
    with client_for(project) as client:
        unknown = client.get("/api/agent")
        status.write_text("12:00 RUNNING 002\n", encoding="utf-8")
        running = client.get("/api/agent")
    assert unknown.status_code == 200
    assert unknown.json() == {"state": "unknown", "job": None, "time": None, "outcome": None}
    assert running.json() == {"state": "running", "job": "002", "time": "12:00", "outcome": None}


def test_bytes_that_are_not_utf8_are_replaced(project):
    (project / "Docs" / "Tasks" / "002-search.md").write_bytes(b"# Task 002: caf\xe9\n")
    (project / "Docs" / "Reports" / "002.md").write_bytes(b"bad \xff byte\n")
    with client_for(project) as client:
        response = client.get("/api/tasks/002")
    assert response.status_code == 200
    assert response.json()["spec"].splitlines() == ["# Task 002: caf�"]
    assert response.json()["report"].splitlines() == ["bad � byte"]


def test_queuing_a_task_is_accepted(project):
    with client_for(project) as client:
        response = client.post("/api/tasks/002/run")
    assert response.status_code == 202
    assert response.json() == {"queued": "002"}
    assert (project / ".spec-forge" / "inbox" / "002.run").is_file()
    assert not (project / "Docs" / "Tasks" / "inbox").exists()


@pytest.mark.parametrize(
    ("number", "agent", "status", "reason"),
    [
        ("003", None, 404, "unknown-task"),
        ("abc", None, 404, "unknown-task"),
        ("010", None, 409, "not-todo"),
        ("002", "12:00 RUNNING 001\n", 409, "agent-busy"),
    ],
)
def test_a_refused_task_gives_its_status_and_reason(project, number, agent, status, reason):
    if agent:
        (project / ".spec-forge" / "agent_status.txt").write_text(agent, encoding="utf-8")
    with client_for(project) as client:
        response = client.post(f"/api/tasks/{number}/run")
    assert response.status_code == status
    assert response.json() == {"detail": reason}
    assert not (project / ".spec-forge" / "inbox").exists()


@pytest.mark.parametrize("folder", [None, "missing"])
def test_without_a_project_folder_nothing_is_queued(tmp_path, folder):
    with client_for(folder and tmp_path / folder) as client:
        response = client.post("/api/tasks/002/run")
    assert response.status_code == 404
    assert response.json() == {"detail": "no project folder"}
    assert list(tmp_path.iterdir()) == []


def test_queuing_twice_is_refused_the_second_time(project):
    with client_for(project) as client:
        first = client.post("/api/tasks/002/run")
        second = client.post("/api/tasks/002/run")
    assert first.status_code == 202
    assert second.status_code == 409
    assert second.json() == {"detail": "already-queued"}


def test_the_history_lists_the_runs(project):
    (project / ".spec-forge" / "events.jsonl").write_text(
        '{"time": "2026-12-05T10:00:00", "event": "job_started", "job": "002"}\n'
        '{"time": "2026-12-05T10:01:00", "event": "job_finished", "job": "002", "outcome": "green", "exit": 0}\n',
        encoding="utf-8",
    )
    with client_for(project) as client:
        response = client.get("/api/history")
    assert response.status_code == 200
    run = {
        "job": "002",
        "started": "2026-12-05T10:00:00",
        "finished": "2026-12-05T10:01:00",
        "seconds": 60,
        "outcome": "green",
        "exit": 0,
    }
    assert response.json() == {"runs": [run]}


def test_a_task_that_needs_a_look_can_be_accepted_by_hand(project):
    (project / "Docs" / "Reports" / "002.md").write_text("Status: NEEDS-EYES\nVerdict: NEEDS-EYES\n", encoding="utf-8")
    client = client_for(project)

    assert client.post("/api/tasks/002/accept").status_code == 204

    verdicts = {t["number"]: t["verdict"] for t in client.get("/api/tasks").json()["tasks"]}
    assert verdicts["002"] == "ACCEPTED"


def test_a_green_or_unfinished_task_has_nothing_to_accept(project):
    client = client_for(project)
    assert client.post("/api/tasks/002/accept").status_code == 409  # no report yet
    (project / "Docs" / "Reports" / "002.md").write_text("Verdict: GREEN\n", encoding="utf-8")
    assert client.post("/api/tasks/002/accept").status_code == 409
    assert client.post("/api/tasks/999/accept").status_code == 404


def test_running_again_with_a_comment_adds_it_to_the_spec_and_clears_the_acceptance(project):
    (project / "Docs" / "Reports" / "002.md").write_text("Verdict: NEEDS-EYES\n", encoding="utf-8")
    client = client_for(project)
    client.post("/api/tasks/002/accept")

    response = client.post("/api/tasks/002/run", json={"comment": "Make the light theme warmer."})

    assert response.status_code == 202
    spec = (project / "Docs" / "Tasks" / "002-search.md").read_text(encoding="utf-8")
    assert "## Feedback after the last run\nMake the light theme warmer.\n" in spec
    assert (project / ".spec-forge" / "inbox" / "002.run").exists()
    verdicts = {t["number"]: t["verdict"] for t in client.get("/api/tasks").json()["tasks"]}
    assert verdicts["002"] == "NEEDS-EYES"
