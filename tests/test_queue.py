"""The task list and the agent state of a spec-forge project, read from its files."""

import json
import os
from pathlib import Path

import pytest

from specdesk.context import next_task_number
from specdesk.queue import AgentState, Task, agent_state, list_tasks

UNKNOWN = AgentState("unknown", None, None, None)


def write(root: Path, name: str, content: str | bytes = "") -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    return path


def event(time: str, name: str, job: str) -> str:
    return json.dumps({"time": time, "event": name, "job": job})


def test_one_task_per_spec_file_sorted_by_number(tmp_path):
    assert list_tasks(tmp_path) == []

    for name in ("1000-last.md", "010-ten.md", "002-two.md"):
        write(tmp_path, f"Docs/Tasks/{name}")
    for name in ("notes.md", "03-short.md", "004-text.txt", "005.md", "006-.md", "inbox/007-queued.md"):
        write(tmp_path, f"Docs/Tasks/{name}")
    (tmp_path / "Docs" / "Tasks" / "008-folder.md").mkdir()

    assert [(task.number, task.slug) for task in list_tasks(tmp_path)] == [
        ("002", "two"),
        ("010", "ten"),
        ("1000", "last"),
    ]


def test_the_fields_come_from_the_spec_and_missing_ones_are_empty(tmp_path):
    write(
        tmp_path,
        "Docs/Tasks/016-task-list.md",
        "﻿# Task 016: read the task list\r\n\r\n"
        "Status: todo   Depends on: 014, 015   Model: sonnet   Turns: 70\r\n\r\n## Goal\r\n",
    )
    write(tmp_path, "Docs/Tasks/017-bare.md", "some text\n# Task 017: not first\n\n## Goal\nModel: in the body\n")
    write(tmp_path, "Docs/Tasks/018-partial.md", "# Task 018: partial\nStatus:   Model: opus   Turns: many\n")

    assert list_tasks(tmp_path) == [
        Task("016", "task-list", "read the task list", "todo", "sonnet", 70, "014, 015", None, None, None),
        Task("017", "bare", "bare", "", "", None, "", None, None, None),
        Task("018", "partial", "partial", "", "opus", None, "", None, None, None),
    ]


def test_the_verdict_comes_from_the_report(tmp_path):
    for number in ("001", "002", "003", "004"):
        write(tmp_path, f"Docs/Tasks/{number}-a.md")
    write(tmp_path, "Docs/Reports/001.md", "# Report\n\nVerdict: GREEN\n")
    write(tmp_path, "Docs/Reports/002.md", "Verdict: NEEDS-EYES (one point)\n")
    write(tmp_path, "Docs/Reports/003.md", "no line here\nthe Verdict: RED is quoted\n")

    assert [task.verdict for task in list_tasks(tmp_path)] == ["GREEN", "NEEDS-EYES", None, None]


def test_started_and_finished_are_the_last_events_of_the_job(tmp_path):
    for number in ("001", "002"):
        write(tmp_path, f"Docs/Tasks/{number}-a.md")
    assert [(task.started, task.finished) for task in list_tasks(tmp_path)] == [(None, None)] * 2

    lines = [
        event("t1", "job_started", "001"),
        event("t2", "job_finished", "001"),
        "{broken",
        "[1]",
        "[" * 100_000,
        "",
        event("t3", "job_started", "001"),
        event("t4", "job_finished", "001"),
        event("t5", "other", "001"),
        json.dumps({"event": "job_finished", "job": "001"}),
        event("t6", "job_started", "002"),
    ]
    write(tmp_path, ".spec-forge/events.jsonl", "\n".join(lines))

    assert [(task.started, task.finished) for task in list_tasks(tmp_path)] == [("t3", "t4"), ("t6", None)]


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("T1 RUNNING 015\n", AgentState("running", "015", "T1", None)),
        ("T1 RUNNING 015\nT2 DONE 015 green (exit 0)\n\n  \n", AgentState("idle", "015", "T2", "green")),
        ("T2 DONE 015 green (exit 0)\nT3 idle\n", UNKNOWN),
        ("T1 RUNNING\n", UNKNOWN),
        ("T1 DONE 015\n", UNKNOWN),
        ("RUNNING 015\n", UNKNOWN),
        ("\n\n", UNKNOWN),
        ("", UNKNOWN),
        (None, UNKNOWN),
    ],
)
def test_the_agent_state_is_the_last_line_of_the_status_file(tmp_path, content, expected):
    if content is not None:
        write(tmp_path, ".spec-forge/agent_status.txt", content)

    assert agent_state(tmp_path) == expected


def test_files_that_are_not_utf8_do_not_raise(tmp_path):
    write(tmp_path, "Docs/Tasks/001-a.md", b"\xff\xfe\x00bad")
    write(tmp_path, "Docs/Reports/001.md", b"\xff\nVerdict: RED\n")
    write(tmp_path, ".spec-forge/events.jsonl", b"\xff\xfe\n" + event("t1", "job_started", "001").encode())
    write(tmp_path, ".spec-forge/agent_status.txt", b"\xff\xfe\n")

    assert list_tasks(tmp_path) == [Task("001", "a", "a", "", "", None, "", "RED", "t1", None)]
    assert agent_state(tmp_path) == UNKNOWN
    assert next_task_number(tmp_path) == "002"


def test_unreadable_files_and_folders_do_not_raise(tmp_path, monkeypatch):
    write(tmp_path, "Docs/Tasks/001-a.md", "# Task 001: hidden\n")

    def locked(*args, **kwargs):
        raise PermissionError("locked")

    monkeypatch.setattr(Path, "read_text", locked)
    assert list_tasks(tmp_path) == [Task("001", "a", "a", "", "", None, "", None, None, None)]
    assert agent_state(tmp_path) == UNKNOWN

    monkeypatch.setattr(os, "scandir", locked)
    assert list_tasks(tmp_path) == []
    assert next_task_number(tmp_path) == "001"
