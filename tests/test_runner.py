import json
import os
import sys
import time

import pytest

from specdesk.runner import ClaudeError, build_argv, run_turn

FLAGS = ["-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages"]

PRELUDE = """\
import json, os, subprocess, sys, time

def emit(data):
    print(json.dumps(data), flush=True)

def text(value):
    emit({"type": "stream_event", "event": {"type": "content_block_delta",
          "delta": {"type": "text_delta", "text": value}}})

def result(value=""):
    emit({"type": "result", "result": value})
"""


def fake(tmp_path, body):
    script = tmp_path / "fake_claude.py"
    script.write_text(PRELUDE + body, encoding="utf-8")
    return [sys.executable, str(script)]


def test_build_argv():
    assert build_argv(("claude",), None) == ["claude", *FLAGS]
    assert build_argv(["py", "x.py"], "abc") == ["py", "x.py", *FLAGS, "--resume", "abc"]


def test_build_argv_puts_the_system_prompt_before_resume():
    system = ["--append-system-prompt", "be brief"]
    assert build_argv(["claude"], "abc", "be brief") == ["claude", *FLAGS, *system, "--resume", "abc"]
    assert build_argv(["claude"], None, "be brief") == ["claude", *FLAGS, *system]


def test_build_argv_puts_the_tool_lists_between_the_system_prompt_and_resume():
    allowed = ("Read", "Grep", "Glob")
    blocked = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash")
    argv = build_argv(["claude"], "abc", "be brief", allowed_tools=allowed, disallowed_tools=blocked)
    assert argv == [
        "claude", *FLAGS, "--append-system-prompt", "be brief",
        "--allowedTools", *allowed, "--disallowedTools", *blocked, "--resume", "abc",
    ]
    argv = build_argv(["claude"], "abc", "be brief", allowed_tools=(), disallowed_tools=())
    assert "--allowedTools" not in argv and "--disallowedTools" not in argv


def test_run_turn_passes_the_tool_lists(tmp_path):
    base = fake(tmp_path, "result(json.dumps(sys.argv[1:]))")
    (event,) = run_turn("hi", base=base, allowed_tools=["Read"], disallowed_tools=["Bash"])
    assert json.loads(event.text) == [*FLAGS, "--allowedTools", "Read", "--disallowedTools", "Bash"]


def test_build_argv_restricts_the_tools_between_the_system_prompt_and_resume():
    argv = build_argv(
        ["claude"], "abc", "be brief",
        allowed_tools=("Read",), disallowed_tools=("Bash",), tools=("Read", "Grep", "Glob"),
    )
    assert argv == [
        "claude", *FLAGS, "--append-system-prompt", "be brief",
        "--tools", "Read,Grep,Glob", "--strict-mcp-config",
        "--allowedTools", "Read", "--disallowedTools", "Bash", "--resume", "abc",
    ]
    argv = build_argv(["claude"], "abc", "be brief", allowed_tools=("Read",), disallowed_tools=("Bash",), tools=None)
    assert "--tools" not in argv and "--strict-mcp-config" not in argv


def test_an_empty_tool_tuple_means_no_tools_at_all(tmp_path):
    assert build_argv(["claude"], None, tools=()) == ["claude", *FLAGS, "--tools", "", "--strict-mcp-config"]
    base = fake(tmp_path, "result(json.dumps(sys.argv[1:]))")
    (event,) = run_turn("hi", base=base, tools=())
    assert json.loads(event.text) == [*FLAGS, "--tools", "", "--strict-mcp-config"]


def test_claude_receives_the_restricted_tools_exactly_as_built(tmp_path):
    base = fake(tmp_path, "result(json.dumps(sys.argv[1:]))")
    (event,) = run_turn("hi", base=base, system_prompt="be brief", resume="abc", tools=("Read", "Grep", "Glob"))
    received = json.loads(event.text)
    assert received == build_argv(base, "abc", "be brief", tools=("Read", "Grep", "Glob"))[len(base):]
    assert received[received.index("--tools") + 1] == "Read,Grep,Glob"


def test_run_turn_passes_the_system_prompt(tmp_path):
    base = fake(tmp_path, "result(json.dumps(sys.argv[1:]))")
    (event,) = run_turn("hi", base=base, system_prompt="be brief", resume="abc")
    assert json.loads(event.text) == [*FLAGS, "--append-system-prompt", "be brief", "--resume", "abc"]


def test_prompt_on_stdin_and_events_in_order_without_shell(tmp_path):
    base = fake(tmp_path, """
prompt = sys.stdin.buffer.read().decode("utf-8")
print("noise")
text(prompt)
emit({"type": "system", "subtype": "hook_started"})
text(sys.argv[1])
result("done")
""")
    prompt = "zażółć 日本 & echo\nsecond line"
    events = list(run_turn(prompt, base=[*base, "a & b $HOME %PATH%"]))
    assert [(e.kind, e.text) for e in events] == [
        ("text", prompt),
        ("text", "a & b $HOME %PATH%"),
        ("result", "done"),
    ]


def test_first_event_arrives_before_process_exits(tmp_path):
    release = tmp_path / "release"
    base = fake(tmp_path, f"""
text("first")
while not os.path.exists({str(release)!r}):
    time.sleep(0.02)
result()
""")
    turn = run_turn("hi", base=base, timeout=20)
    assert next(turn).text == "first"
    release.touch()  # the fake cannot exit before this
    assert [e.kind for e in turn] == ["result"]


def test_runs_in_cwd(tmp_path):
    base = fake(tmp_path, "result(os.getcwd())")
    work = tmp_path / "work"
    work.mkdir()
    (event,) = run_turn("hi", base=base, cwd=work)
    assert os.path.samefile(event.text, work)


def test_nonzero_exit_raises_after_events_with_stderr_tail(tmp_path):
    base = fake(tmp_path, """
text("partial")
sys.stderr.write("a" * 500 + "b" * 197 + "END")
sys.exit(3)
""")
    events = []
    with pytest.raises(ClaudeError) as error:
        for event in run_turn("hi", base=base):
            events.append(event)
    assert [e.text for e in events] == ["partial"]
    message = str(error.value)
    assert "code 3" in message
    assert message.endswith(": " + "b" * 197 + "END")


def test_missing_result_raises(tmp_path):
    base = fake(tmp_path, "text('only text')")
    with pytest.raises(ClaudeError, match="^no result from claude$"):
        list(run_turn("hi", base=base))


def test_timeout_kills_process_and_children(tmp_path):
    beat = tmp_path / "beat"
    child = f"""
import time
while True:
    with open({str(beat)!r}, "a") as f:
        f.write(".")
    time.sleep(0.05)
"""
    base = fake(tmp_path, f"""
subprocess.Popen([sys.executable, "-c", {child!r}])
time.sleep(60)
""")
    started = time.monotonic()
    with pytest.raises(ClaudeError, match="timed out"):
        list(run_turn("hi", base=base, timeout=3))
    assert time.monotonic() - started < 20
    time.sleep(0.5)
    size = beat.stat().st_size
    time.sleep(0.5)
    assert beat.stat().st_size == size


def test_missing_command_raises_claude_error(tmp_path):
    with pytest.raises(ClaudeError, match="command not found"):
        list(run_turn("hi", base=[str(tmp_path / "no-such-claude")]))


def test_lots_of_stderr_does_not_block(tmp_path):
    base = fake(tmp_path, """
sys.stderr.write("e" * 2_000_000)
sys.stderr.flush()
result("done")
""")
    assert [e.text for e in run_turn("hi", base=base, timeout=20)] == ["done"]


def test_bare_command_name_is_resolved_on_path(tmp_path, monkeypatch):
    _, script = fake(tmp_path, "result('found')")
    if os.name == "nt":
        wrapper = tmp_path / "specdesk-fake-claude.cmd"
        wrapper.write_text(f'@"{sys.executable}" "{script}" %*\n')
    else:
        wrapper = tmp_path / "specdesk-fake-claude"
        wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n')
        wrapper.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    assert [e.text for e in run_turn("hi", base=["specdesk-fake-claude"])] == ["found"]
