"""Run one chat turn through the `claude` command line tool."""

import os
import shutil
import signal
import subprocess
import threading
import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from queue import Empty, Queue

from specdesk.stream import StreamEvent, parse_line


class ClaudeError(Exception):
    """A turn that could not be started or did not finish properly."""


def build_argv(
    base: Sequence[str],
    resume: str | None,
    system_prompt: str | None = None,
    allowed_tools: Sequence[str] = (),
    disallowed_tools: Sequence[str] = (),
    tools: Sequence[str] | None = None,
) -> list[str]:
    argv = [*base, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages"]
    if system_prompt is not None:
        argv += ["--append-system-prompt", system_prompt]
    if tools is not None:
        # the only tools the model gets; without MCP servers from the user's settings
        argv += ["--tools", ",".join(tools), "--strict-mcp-config"]
    if allowed_tools:
        argv += ["--allowedTools", *allowed_tools]
    if disallowed_tools:
        argv += ["--disallowedTools", *disallowed_tools]
    if resume is not None:
        argv += ["--resume", resume]
    return argv


def run_turn(
    prompt: str,
    *,
    base: Sequence[str] = ("claude",),
    resume: str | None = None,
    cwd: Path | None = None,
    timeout: float = 300.0,
    system_prompt: str | None = None,
    allowed_tools: Sequence[str] = (),
    disallowed_tools: Sequence[str] = (),
    tools: Sequence[str] | None = None,
) -> Iterator[StreamEvent]:
    """Yield the events of one turn as they arrive; raise ClaudeError if the turn fails."""
    executable = shutil.which(base[0])
    if executable is None:
        raise ClaudeError(f"command not found: {base[0]}")
    # absolute, because a relative hit would otherwise depend on `cwd`
    command = [os.path.abspath(executable), *base[1:]]
    argv = build_argv(command, resume, system_prompt, allowed_tools, disallowed_tools, tools)
    deadline = time.monotonic() + timeout
    try:
        process = subprocess.Popen(
            argv,
            cwd=cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=os.name != "nt",  # own process group, so it can be killed whole
        )
    except OSError as error:
        raise ClaudeError(f"cannot start claude: {error}") from error

    lines: Queue[bytes | None] = Queue()
    stderr_tail = bytearray()
    stderr_thread = threading.Thread(target=_keep_tail, args=(process.stderr, stderr_tail), daemon=True)
    stderr_thread.start()
    threading.Thread(target=_write, args=(process.stdin, prompt.encode("utf-8")), daemon=True).start()
    threading.Thread(target=_read_lines, args=(process.stdout, lines), daemon=True).start()

    timed_out = f"claude timed out after {timeout} seconds"
    finished = False
    seen_result = False
    try:
        while True:
            left = deadline - time.monotonic()
            # past the deadline, a process that has exited may still have lines queued for a slow caller
            if left <= 0 and process.poll() is None:
                raise ClaudeError(timed_out)
            try:
                line = lines.get(timeout=max(left, 0))
            except Empty:
                raise ClaudeError(timed_out) from None
            if line is None:
                break
            event = parse_line(line.decode("utf-8", errors="replace"))
            if event is not None:
                seen_result = seen_result or event.kind == "result"
                yield event
        try:
            code = process.wait(timeout=max(deadline - time.monotonic(), 0))
        except subprocess.TimeoutExpired:
            raise ClaudeError(timed_out) from None
        finished = True
    finally:
        # timeout, or the caller stopped reading
        if not finished:
            _kill_tree(process)

    if code != 0:
        stderr_thread.join(timeout=1)
        tail = bytes(stderr_tail).decode("utf-8", errors="replace")[-200:]
        raise ClaudeError(f"claude exited with code {code}: {tail}")
    if not seen_result:
        raise ClaudeError("no result from claude")


# Each of these threads owns its pipe: closing it from another thread would block on a pending read.


def _write(pipe, data: bytes) -> None:
    try:
        with pipe:
            pipe.write(data)
    except OSError:
        pass  # the process exited without reading; its exit code tells the story


def _read_lines(pipe, lines: Queue) -> None:
    with pipe:
        for line in pipe:
            lines.put(line)
    lines.put(None)


def _keep_tail(pipe, tail: bytearray) -> None:
    with pipe:
        while chunk := pipe.read1(4096):
            tail += chunk
            del tail[:-800]  # 200 characters of UTF-8 take at most 800 bytes


def _kill_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.kill()
    process.wait()
