"""Start the chat server: `python -m specdesk`."""

import argparse
import shlex
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import uvicorn

from specdesk.api import create_app
from specdesk.intake import BLOCKED_TOOLS, READ_ONLY_TOOLS
from specdesk.runner import run_turn
from specdesk.store import Store
from specdesk.stream import StreamEvent

LOCAL_HOSTS = ("127.0.0.1", "localhost")
PANEL_DIR = Path(__file__).resolve().parent.parent / "panel" / "dist"


def main(argv: list[str] | None = None, serve: Callable[..., None] = uvicorn.run) -> int:
    parser = argparse.ArgumentParser(
        prog="specdesk",
        description="Local web chat. It reaches the model through your signed-in `claude` command line tool "
        "and needs no API key.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: %(default)s)")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default: %(default)s)")
    parser.add_argument("--db", default="specdesk.db", help="SQLite file (default: %(default)s)")
    parser.add_argument(
        "--claude-cmd",
        default="claude",
        help="command that starts claude, split like a POSIX shell line (default: %(default)s)",
    )
    parser.add_argument("--cwd", type=Path, help="directory claude runs in (default: the --project directory)")
    parser.add_argument(
        "--project", type=Path, default=Path.cwd(), help="project that approved specs are written to (default: current)"
    )
    args = parser.parse_args(argv)
    cwd = args.cwd or args.project

    if args.host not in LOCAL_HOSTS:
        print(
            f"warning: listening on {args.host}, but specdesk is for local single-user use: it has no login, "
            "and whoever reaches it uses your claude account",
            file=sys.stderr,
        )
    base = shlex.split(args.claude_cmd)

    def turn(prompt: str, resume: str | None, system_prompt: str | None) -> Iterator[StreamEvent]:
        return run_turn(
            prompt,
            base=base,
            resume=resume,
            cwd=cwd,
            system_prompt=system_prompt,
            allowed_tools=READ_ONLY_TOOLS,
            disallowed_tools=BLOCKED_TOOLS,
            tools=READ_ONLY_TOOLS,
        )

    store = Store(args.db)
    try:
        serve(create_app(store, turn, args.project, panel_dir=PANEL_DIR), host=args.host, port=args.port)
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
