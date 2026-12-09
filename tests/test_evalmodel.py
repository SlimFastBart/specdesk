import io
import subprocess
import sys
from pathlib import Path

from specdesk import evalmodel
from specdesk.intake import BLOCKED_TOOLS, INTAKE_PROMPT, READ_ONLY_TOOLS
from specdesk.stream import StreamEvent

VALID = """\
# Task 001: add a greeting
Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Greet the user.

## Scope
- `hello.py` (new)

## Do not touch
- the rest

## Acceptance criteria
1. `hello()` returns hello.
2. `hello("Ann")` returns hello Ann.

## Tests
One test per criterion.
"""


def fake_turn(*texts, calls=None):
    def turn(prompt, system_prompt):
        if calls is not None:
            calls.append((prompt, system_prompt))
        yield StreamEvent("session", session_id="s")
        for text in texts:
            yield StreamEvent("text", text=text)
        yield StreamEvent("result", text="not part of the answer")

    return turn


def test_a_spec_ends_with_the_number_of_its_problems(tmp_path):
    reply = f"<spec>\n{VALID}</spec>"
    result = evalmodel.answer("greet", turn=fake_turn(reply[:20], reply[20:]), project_dir=tmp_path)
    assert result == f"{reply}\n[spec_check: 0 problems]"

    for count, broken in (
        (1, VALID.replace("Turns: 60", "Turns: 5")),
        (2, VALID.replace("Turns: 60", "Turns: 5").replace("Model: sonnet", "Model: x")),
    ):
        result = evalmodel.answer("greet", turn=fake_turn(f"<spec>\n{broken}</spec>\n"))
        assert result.splitlines()[-1] == f"[spec_check: {count} problems]"

    # the project folder reaches check_spec: a path that is missing there is a problem
    missing = reply.replace("`hello.py` (new)", "`hello.py`")
    result = evalmodel.answer("greet", turn=fake_turn(missing), project_dir=tmp_path)
    assert result.splitlines()[-1] == "[spec_check: 1 problems]"


def test_questions_and_chat_are_named_in_the_last_line():
    for reply, line in (
        ("<questions>\n1. Which page?\n</questions>", "[reply: questions]"),
        ("Hello there.", "[reply: chat]"),
    ):
        assert evalmodel.answer("hi", turn=fake_turn(reply)) == f"{reply}\n{line}"


def test_the_system_prompt_is_the_intake_prompt_only():
    calls = []
    evalmodel.answer("greet", turn=fake_turn("ok", calls=calls))
    assert calls == [("greet", INTAKE_PROMPT)]


def test_the_default_turn_runs_claude_with_the_intake_tools(monkeypatch, tmp_path):
    calls = []

    def run_turn(prompt, **options):
        calls.append((prompt, options))
        return fake_turn("ok")(prompt, options["system_prompt"])

    monkeypatch.setattr(evalmodel, "run_turn", run_turn)
    argv = ["--claude-cmd", "node 'my claude.js'", "--project", str(tmp_path)]
    assert evalmodel.main(argv, stdin=io.StringIO("greet"), stdout=io.StringIO()) == 0
    assert evalmodel.main([], stdin=io.StringIO("greet"), stdout=io.StringIO()) == 0

    tools = {"tools": READ_ONLY_TOOLS, "allowed_tools": READ_ONLY_TOOLS, "disallowed_tools": BLOCKED_TOOLS}
    assert calls == [
        ("greet", {"base": ["node", "my claude.js"], "cwd": Path(tmp_path), "system_prompt": INTAKE_PROMPT, **tools}),
        ("greet", {"base": ["claude"], "cwd": None, "system_prompt": INTAKE_PROMPT, **tools}),
    ]


def test_main_writes_only_the_answer_and_reports_an_error(capsys):
    calls = []
    stdout = io.StringIO()
    code = evalmodel.main([], turn=fake_turn("Grüß dich", calls=calls), stdin=io.StringIO("żółć"), stdout=stdout)
    assert (code, stdout.getvalue()) == (0, "Grüß dich\n[reply: chat]")
    assert calls[0][0] == "żółć"
    assert capsys.readouterr() == ("", "")

    def failing(prompt, system_prompt):
        yield StreamEvent("text", text="half")
        yield StreamEvent("result", text="usage limit reached", is_error=True)

    stdout = io.StringIO()
    assert evalmodel.main([], turn=failing, stdin=io.StringIO("hi"), stdout=stdout) == 1
    assert stdout.getvalue() == ""
    assert capsys.readouterr() == ("", "usage limit reached\n")


def test_it_runs_as_a_module_and_exits_with_the_return_of_main():
    # a command that does not exist, so that no real claude can start
    done = subprocess.run(
        [sys.executable, "-m", "specdesk.evalmodel", "--claude-cmd", "specdesk-no-such-command"],
        cwd=Path(__file__).parents[1],
        input=b"hi",
        capture_output=True,
        timeout=60,
    )
    assert done.returncode == 1
    assert done.stdout == b""
    assert b"command not found: specdesk-no-such-command" in done.stderr
