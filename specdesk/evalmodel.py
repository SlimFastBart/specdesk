"""Answer one request like the intake model and say how the answer checks out: `python -m specdesk.evalmodel`.

It is the model command of evalkit: the request comes in on stdin, the answer goes out on stdout.
"""

import argparse
import shlex
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

from specdesk.intake import BLOCKED_TOOLS, INTAKE_PROMPT, READ_ONLY_TOOLS, Questions, SpecDraft, parse_reply
from specdesk.runner import ClaudeError, run_turn
from specdesk.spec_check import check_spec
from specdesk.stream import StreamEvent

Turn = Callable[[str, str], Iterator[StreamEvent]]


def answer(request: str, *, turn: Turn, project_dir: Path | None = None) -> str:
    """Return the reply to one request, followed by a last line that says what kind of reply it is."""
    texts = []
    for event in turn(request, INTAKE_PROMPT):
        if event.kind == "text":
            texts.append(event.text)
        elif event.kind == "result" and event.is_error:
            raise ClaudeError(event.text or "claude reported an error")
    text = "".join(texts)

    reply = parse_reply(text)
    if isinstance(reply, SpecDraft):
        line = f"[spec_check: {len(check_spec(reply.markdown, project_dir))} problems]"
    elif isinstance(reply, Questions):
        line = "[reply: questions]"
    else:
        line = "[reply: chat]"
    return f"{text}\n{line}"


def main(argv: list[str] | None = None, turn: Turn | None = None, stdin=None, stdout=None) -> int:
    parser = argparse.ArgumentParser(
        prog="specdesk.evalmodel",
        description="Answer the request on stdin like the specdesk intake model, through your `claude` command "
        "line tool.",
    )
    parser.add_argument(
        "--claude-cmd",
        default="claude",
        help="command that starts claude, split like a POSIX shell line (default: %(default)s)",
    )
    parser.add_argument("--project", type=Path, help="project claude runs in and the spec's paths are checked against")
    args = parser.parse_args(argv)

    if turn is None:
        base = shlex.split(args.claude_cmd)

        def turn(prompt: str, system_prompt: str) -> Iterator[StreamEvent]:
            return run_turn(
                prompt,
                base=base,
                cwd=args.project,
                system_prompt=system_prompt,
                tools=READ_ONLY_TOOLS,
                allowed_tools=READ_ONLY_TOOLS,
                disallowed_tools=BLOCKED_TOOLS,
            )

    # the real streams would otherwise use the encoding of the system
    if stdin is None:
        stdin = sys.stdin
        stdin.reconfigure(encoding="utf-8")
    if stdout is None:
        stdout = sys.stdout
        stdout.reconfigure(encoding="utf-8")

    try:
        result = answer(stdin.read(), turn=turn, project_dir=args.project)
    except ClaudeError as error:
        print(error, file=sys.stderr)
        return 1
    stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
