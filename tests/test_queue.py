"""The task list and the agent state of a spec-forge project, read from its files."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from specdesk.context import next_task_number
from specdesk.queue import (AgentState, JobRun, QueueError, Task, agent_state, job_history, list_tasks, queue_task,
                            report_text)

UNKNOWN = AgentState("unknown", None, None, None)


class FakeGit:
    """Answers `git show` from `branches` (task number -> report text); any other task has no branch."""

    def __init__(self):
        self.branches = {}
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        number = args[2].split(":")[0].removeprefix("task/")
        if number in self.branches:
            return subprocess.CompletedProcess(args, 0, self.branches[number], "")
        return subprocess.CompletedProcess(args, 128, "", "fatal: invalid object name")


@pytest.fixture(autouse=True)
def git(monkeypatch):
    fake = FakeGit()
    monkeypatch.setattr(subprocess, "run", fake)
    return fake


def show(number: str) -> list[str]:
    return ["git", "show", f"task/{number}:Docs/Reports/{number}.md"]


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


def test_the_report_in_the_working_tree_is_read_without_git(tmp_path, git):
    write(tmp_path, "Docs/Reports/001.md", "﻿Verdict: GREEN\n")
    git.branches["001"] = "Verdict: RED\n"

    assert report_text(tmp_path, "001", git) == "Verdict: GREEN\n"
    assert git.calls == []


def test_a_missing_report_is_shown_from_the_task_branch(tmp_path, git):
    git.branches["001"] = "﻿Verdict: GREEN\n"

    assert report_text(tmp_path, "001", git) == "Verdict: GREEN\n"
    [(args, kwargs)] = git.calls
    assert args == show("001")
    assert kwargs["cwd"] == tmp_path
    assert (kwargs["encoding"], kwargs["errors"]) == ("utf-8", "replace")
    assert not kwargs.get("shell")


@pytest.mark.parametrize(
    "result",
    [
        (128, "", "fatal: invalid object name"),  # no branch
        (128, "", "fatal: path does not exist"),  # no file on it
        (1, "partial", ""),
        FileNotFoundError("git"),
        subprocess.SubprocessError("broken"),
    ],
)
def test_without_a_report_anywhere_the_text_is_none(tmp_path, result):
    def run(args, **kwargs):
        if isinstance(result, Exception):
            raise result
        return subprocess.CompletedProcess(args, *result)

    assert report_text(tmp_path, "001", run) is None


def test_the_verdict_of_a_report_only_on_the_branch_is_listed(tmp_path, git):
    for number in ("001", "002"):
        write(tmp_path, f"Docs/Tasks/{number}-a.md")
    git.branches["001"] = "# Report\n\nVerdict: GREEN\n"

    assert [task.verdict for task in list_tasks(tmp_path)] == ["GREEN", None]
    assert [args for args, _ in git.calls] == [show("001"), show("002")]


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
        ("T2 DONE 015 green (exit 0)\nT3 idle\n", AgentState("idle", None, "T3", None)),
        ("2026-12-05T14:21:37 idle\n", AgentState("idle", None, "2026-12-05T14:21:37", None)),
        ("T3 idle waiting for jobs\n", AgentState("idle", None, "T3", None)),
        ("T3 paused\n", UNKNOWN),
        ("T3 limit\n", UNKNOWN),
        ("T3 idleness\n", UNKNOWN),
        ("idle\n", UNKNOWN),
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


def files_under(root: Path) -> set[str]:
    return {path.relative_to(root).as_posix() for path in root.rglob("*")}


def refusal(project_dir: Path, number: str) -> str:
    with pytest.raises(QueueError) as error:
        queue_task(project_dir, number)
    return error.value.reason


def test_queuing_writes_an_empty_run_file_and_creates_the_inbox(tmp_path):
    for number in ("001", "002"):
        write(tmp_path, f"Docs/Tasks/{number}-a.md", f"# Task {number}: a\n\nStatus: todo\n")
    inbox = tmp_path / ".spec-forge" / "inbox"

    for number in ("001", "002"):  # the first time .spec-forge is missing too, the second time the inbox is there
        path = queue_task(tmp_path, number)
        assert path == inbox / f"{number}.run"
        assert path.read_bytes() == b""
    assert not (tmp_path / "Docs" / "Tasks" / "inbox").exists()


def test_only_a_run_file_in_the_watched_folder_counts_as_queued(tmp_path):
    write(tmp_path, "Docs/Tasks/002-a.md", "# Task 002: a\n\nStatus: todo\n")
    write(tmp_path, "Docs/Tasks/inbox/002.run")

    assert queue_task(tmp_path, "002") == tmp_path / ".spec-forge" / "inbox" / "002.run"
    assert refusal(tmp_path, "002") == "already-queued"


@pytest.mark.parametrize(
    ("status", "run_file", "agent", "reason"),
    [
        (None, False, None, "unknown-task"),
        ("done", False, None, "not-todo"),
        ("", False, None, "not-todo"),
        ("todo", True, None, "already-queued"),
        ("todo", False, "T1 RUNNING 001\n", "agent-busy"),
    ],
)
def test_a_task_that_cannot_be_queued_gives_its_reason(tmp_path, status, run_file, agent, reason):
    if status is not None:
        write(tmp_path, "Docs/Tasks/002-a.md", f"# Task 002: a\n\nStatus: {status}\n")
    if run_file:
        write(tmp_path, ".spec-forge/inbox/002.run")
    if agent:
        write(tmp_path, ".spec-forge/agent_status.txt", agent)
    before = files_under(tmp_path)

    assert refusal(tmp_path, "002") == reason
    assert files_under(tmp_path) == before


def test_the_status_is_compared_without_case_and_a_finished_agent_is_not_busy(tmp_path):
    write(tmp_path, "Docs/Tasks/002-a.md", "# Task 002: a\n\nStatus: ToDo\n")
    write(tmp_path, ".spec-forge/agent_status.txt", "T1 RUNNING 001\nT2 DONE 001 green\n")

    assert queue_task(tmp_path, "002").is_file()


@pytest.mark.parametrize("number", ["../x", "..\\x", "001/../../x", "2", "0002", "1000", "002\n", "abc", ""])
def test_a_number_that_is_not_three_digits_writes_nothing(tmp_path, number):
    project = tmp_path / "project"
    for name in ("002-a.md", "1000-a.md"):
        write(project, f"Docs/Tasks/{name}", "# Task: a\n\nStatus: todo\n")
    before = files_under(tmp_path)

    assert refusal(project, number) == "unknown-task"
    assert files_under(tmp_path) == before


def finish(time: str, job: str, outcome: str = "green", code: int = 0) -> str:
    return json.dumps({"time": time, "event": "job_finished", "job": job, "outcome": outcome, "exit": code})


def history(root: Path, *lines: str, **options: int) -> list[JobRun]:
    write(root, ".spec-forge/events.jsonl", "\n".join(lines))
    return job_history(root, **options)


T0 = "2026-12-05T10:00:00"
T1 = "2026-12-05T10:01:30"
T2 = "2026-12-05T11:00:00"
T3 = "2026-12-05T11:00:05"


def test_the_history_pairs_starts_with_finishes_newest_first(tmp_path):
    lines = [
        finish(T0, "009"),  # no start: not a run
        event(T0, "job_started", "001"),
        event(T0, "job_started", "002"),
        finish(T1, "001", "red", 1),
        event(T2, "job_started", "001"),  # never finishes: the job is started again first
        event(T2, "job_started", "001"),
        finish(T3, "001"),
    ]
    runs = [
        JobRun("001", T2, T3, 5, "green", 0),
        JobRun("001", T2, None, None, None, None),
        JobRun("002", T0, None, None, None, None),
        JobRun("001", T0, T1, 90, "red", 1),
    ]

    assert history(tmp_path, *lines) == runs
    assert history(tmp_path, *lines, limit=2) == runs[:2]
    assert history(tmp_path, *lines, limit=0) == []


def test_the_history_has_at_most_twenty_runs_by_default(tmp_path):
    lines = [event(T0, "job_started", f"{number:03}") for number in range(25)]

    assert [run.job for run in history(tmp_path, *lines)] == [f"{number:03}" for number in range(24, 4, -1)]


@pytest.mark.parametrize(
    ("started", "finished", "seconds"),
    [
        (T0, T0, 0),
        ("2026-12-05T10:00:00.000", "2026-12-05T10:00:02.900", 2),
        ("2026-12-05T23:59:00", "2026-12-06T00:01:00", 120),
        ("2026-12-05T10:00:01", T0, None),
        ("2026-12-05T10:00:00.500", "2026-12-05T10:00:00.000", None),
        ("soon", T0, None),
        (T0, "", None),
        (T0, "2026-12-05T10:00:05+00:00", None),  # only one has an offset
    ],
)
def test_seconds_are_the_whole_seconds_of_a_run_or_none(tmp_path, started, finished, seconds):
    runs = history(tmp_path, event(started, "job_started", "001"), finish(finished, "001"))

    assert runs == [JobRun("001", started, finished, seconds, "green", 0)]


def test_the_history_skips_broken_lines_and_unknown_events(tmp_path):
    assert job_history(tmp_path) == []

    lines = [
        "{broken",
        "[1]",
        "[" * 100_000,
        "",
        event(T0, "job_started", "001"),
        event(T0, "job_interrupted", "001"),
        json.dumps({"event": "job_finished", "job": "001"}),
        json.dumps({"time": T1, "event": "job_finished", "job": "001", "outcome": 3, "exit": "0"}),
    ]

    assert history(tmp_path, *lines) == [JobRun("001", T0, T1, 90, None, None)]
