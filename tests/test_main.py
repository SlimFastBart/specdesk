import json
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import specdesk.__main__ as start
from specdesk.context import project_summary
from specdesk.intake import INTAKE_PROMPT
from specdesk.store import Store
from specdesk.stream import StreamEvent

# answers with the arguments it got and the directory it runs in
FAKE_CLAUDE = """\
import json, os, sys
sys.stdin.read()
text = json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd()})
delta = {"type": "content_block_delta", "delta": {"type": "text_delta", "text": text}}
print(json.dumps({"type": "stream_event", "event": delta}))
print(json.dumps({"type": "result", "session_id": "s1", "total_cost_usd": 0.5}))
"""


def test_main_builds_the_app_from_the_options(tmp_path, capsys):
    script = tmp_path / "fake claude.py"
    script.write_text(FAKE_CLAUDE, encoding="utf-8")
    work = tmp_path / "work"
    work.mkdir()
    database = tmp_path / "chat.db"
    served = []

    def serve(app, host, port):
        served.append((host, port))
        with TestClient(app) as client:
            conversation = client.post("/api/conversations").json()["id"]
            for text in ("one", "two"):
                client.post(f"/api/conversations/{conversation}/messages", json={"text": text})

    command = f'"{Path(sys.executable).as_posix()}" "{script.as_posix()}" --extra'
    options = ["--host", "localhost", "--port", "8123", "--db", str(database)]
    assert start.main([*options, "--claude-cmd", command, "--cwd", str(work)], serve=serve) == 0

    assert served == [("localhost", 8123)]
    assert capsys.readouterr().err == ""
    store = Store(database)
    first, second = [json.loads(m.text) for m in store.messages(1) if m.role == "assistant"]
    store.close()
    assert first["argv"][0] == "--extra"
    assert "--resume" not in first["argv"]
    assert second["argv"][-2:] == ["--resume", "s1"]
    for turn in (first, second):
        tools = turn["argv"].index("--tools")
        assert turn["argv"][tools : tools + 3] == ["--tools", "Read,Grep,Glob", "--strict-mcp-config"]
    assert Path(first["cwd"]).samefile(work)


def test_main_defaults(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    turns = []
    monkeypatch.setattr(start, "run_turn", lambda prompt, **options: turns.append(options) or iter(()))
    served = []

    def serve(app, host, port):
        served.append((host, port))
        with TestClient(app) as client:
            conversation = client.post("/api/conversations").json()["id"]
            client.post(f"/api/conversations/{conversation}/messages", json={"text": "hi"})

    assert start.main([], serve=serve) == 0

    assert served == [("127.0.0.1", 8731)]
    assert turns == [
        {
            "base": ["claude", "--add-dir", str((tmp_path / "attachments").resolve())],
            "resume": None,
            "cwd": Path.cwd(),
            "system_prompt": f"{INTAKE_PROMPT}\n\n{project_summary(tmp_path)}",
            "allowed_tools": ("Read", "Grep", "Glob"),
            "disallowed_tools": ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash"),
            "tools": ("Read", "Grep", "Glob"),
        }
    ]
    assert (tmp_path / "specdesk.db").is_file()
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    "options, cwd",
    [
        ([], "."),
        (["--project", "target"], "target"),
        (["--project", "target", "--cwd", "work"], "work"),
        (["--cwd", "work"], "work"),
        (["--project", "target", "--cwd", "."], "."),
    ],
)
def test_main_runs_claude_in_the_project_unless_cwd_is_given(tmp_path, monkeypatch, options, cwd):
    monkeypatch.chdir(tmp_path)
    turns = []
    monkeypatch.setattr(start, "run_turn", lambda prompt, **options: turns.append(options) or iter(()))

    def serve(app, host, port):
        with TestClient(app) as client:
            conversation = client.post("/api/conversations").json()["id"]
            client.post(f"/api/conversations/{conversation}/messages", json={"text": "hi"})

    assert start.main(options, serve=serve) == 0

    assert turns[0]["cwd"].resolve() == (tmp_path / cwd).resolve()


@pytest.mark.parametrize("options, project", [([], "."), (["--project", "target"], "target")])
def test_main_writes_approved_specs_into_the_project(tmp_path, monkeypatch, options, project):
    monkeypatch.chdir(tmp_path)
    spec = (
        "<spec>\n# Task 001: greet\n\nStatus: todo   Depends on: none   Model: sonnet   Turns: 60\n\n"
        "## Goal\nGreet.\n## Scope\n- greet.py\n## Do not touch\n- the rest\n"
        "## Acceptance criteria\n1. It greets.\n2. It returns.\n## Tests\nOne each.\n</spec>"
    )
    monkeypatch.setattr(start, "run_turn", lambda prompt, **options: iter([StreamEvent("text", text=spec)]))

    def serve(app, host, port):
        with TestClient(app) as client:
            conversation = client.post("/api/conversations").json()["id"]
            client.post(f"/api/conversations/{conversation}/messages", json={"text": "hi"})
            response = client.post(f"/api/conversations/{conversation}/draft/approve", json={"draft_id": 1})
            assert response.status_code == 200, response.text

    assert start.main(options, serve=serve) == 0

    assert (tmp_path / project / "Docs" / "Tasks" / "001-greet.md").is_file()


def test_main_serves_the_panel_built_in_the_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    passed = []
    monkeypatch.setattr(start, "create_app", lambda *args, **options: passed.append(options))

    assert start.main([], serve=lambda app, host, port: None) == 0

    assert passed == [
        {
            "panel_dir": Path(__file__).resolve().parents[1] / "panel" / "dist",
            "attachments_dir": (tmp_path / "attachments").resolve(),
        }
    ]


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.5"])
def test_main_warns_about_a_host_that_is_not_local(tmp_path, capsys, host):
    served = []

    start.main(["--host", host, "--db", str(tmp_path / "chat.db")], serve=lambda app, host, port: served.append(host))

    assert served == [host]
    assert "local single-user use" in capsys.readouterr().err


def test_help_runs_as_a_module_and_names_the_model_access():
    root = Path(__file__).parents[1]

    done = subprocess.run(
        [sys.executable, "-m", "specdesk", "--help"], cwd=root, capture_output=True, text=True, timeout=60
    )

    assert done.returncode == 0, done.stderr
    text = " ".join(done.stdout.split())
    assert "signed-in `claude`" in text
    assert "no API key" in text
    for option in ("--host", "--port", "--db", "--claude-cmd", "--cwd", "--project"):
        assert option in text

def test_installed_in_a_project_the_project_is_the_folder_above(tmp_path, monkeypatch):
    checkout = tmp_path / "game" / "spec-desk"
    checkout.mkdir(parents=True)
    monkeypatch.setattr(start, "CHECKOUT", checkout)
    monkeypatch.chdir(tmp_path)
    seen = {}

    def serve(app, host, port):
        pass

    def spy(store, turn, project, **kwargs):
        seen["project"], seen["attachments"] = project, kwargs["attachments_dir"]
        return None

    monkeypatch.setattr(start, "create_app", spy)
    assert start.main([], serve=serve) == 0
    assert seen["project"] == checkout.parent
    assert (checkout / "data" / "specdesk.db").is_file()
    assert seen["attachments"] == (checkout / "data" / "attachments").resolve()


def test_outside_a_project_folder_nothing_moves(tmp_path):
    assert start.installed_in(tmp_path / "specdesk") is None
    assert start.installed_in(tmp_path / "Spec-Desk") == tmp_path
