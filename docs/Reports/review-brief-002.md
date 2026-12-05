# Review brief for task 002
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 5ea837e98366c845b8c8576319eb7cca6fc87e48 (git diff 5ea837e98366c845b8c8576319eb7cca6fc87e48...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-002.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | scope | docs/Reports/jobbase-002.txt changed outside the spec's scope | new file outside the folders where new files are fine |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 docs/DECISIONS.md            |   8 +++
 docs/Reports/002.md          |  31 +++++++++
 docs/Reports/jobbase-002.txt |   1 +
 specdesk/runner.py           | 132 ++++++++++++++++++++++++++++++++++++++
 tests/test_runner.py         | 146 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 318 insertions(+)
```

## Spec
```
# Task 002: run one turn

Status: todo   Model: sonnet   Turns: 50

## Goal
Run one chat turn through the `claude` command line tool and yield the events as they arrive. Task 001 (`specdesk/stream.py`) exists and is merged.

## Scope
- `specdesk/runner.py` (new): `class ClaudeError(Exception)`;
  `build_argv(base: Sequence[str], resume: str | None) -> list[str]`;
  `run_turn(prompt: str, *, base: Sequence[str] = ("claude",), resume: str | None = None, cwd: Path | None = None, timeout: float = 300.0) -> Iterator[StreamEvent]`
- `tests/test_runner.py` (new). Tests use a small fake `claude` written to `tmp_path` and run with `[sys.executable, str(script)]` as `base`; never a real model.
- `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py` and its tests

## Acceptance criteria
1. `build_argv` returns `base` + `-p --output-format stream-json --verbose --include-partial-messages`, and `--resume ID` after them only when `resume` is given.
2. `run_turn` starts the process without a shell, writes the prompt to its stdin (UTF-8) and closes it, then yields the `StreamEvent` of every stdout line for which `parse_line` returns one, in order and as soon as each line arrives (a test proves the first event is yielded before the process exits).
3. The process runs in `cwd` when given.
4. An exit code other than 0 raises `ClaudeError` after the events were yielded; its message has the exit code and the last 200 characters of stderr.
5. When no `result` event was seen although the exit code is 0, `ClaudeError("no result from claude")` is raised.
6. A turn that runs longer than `timeout` seconds kills the process (and its children) and raises `ClaudeError` saying it timed out.
7. A command that does not exist raises `ClaudeError`, not `FileNotFoundError`.
8. Stderr is read without blocking the stdout loop (a fake that writes a lot to stderr before stdout still finishes).
9. `base[0]` is resolved with `shutil.which` before the process starts, so a Windows `claude.cmd` wrapper is found; a command `which` cannot find raises `ClaudeError` (same as criterion 7). A test puts a script named like the command on `PATH` (use `monkeypatch.setenv`) and runs it by bare name.

## Tests
Each criterion has its own test in `tests/test_runner.py`.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `build_argv` flags, `--resume ID` only when given | `test_build_argv` |
| 2 | No shell, prompt on stdin (UTF-8) then closed, events in order and as they arrive | `test_prompt_on_stdin_and_events_in_order_without_shell`, `test_first_event_arrives_before_process_exits` |
| 3 | Runs in `cwd` | `test_runs_in_cwd` |
| 4 | Non-zero exit raises after the events, with exit code and last 200 characters of stderr | `test_nonzero_exit_raises_after_events_with_stderr_tail` |
| 5 | Exit 0 without `result` raises | `test_missing_result_raises` |
| 6 | Timeout kills the process and its children and raises | `test_timeout_kills_process_and_children` |
| 7 | Missing command raises `ClaudeError` | `test_missing_command_raises_claude_error` |
| 8 | Heavy stderr does not block stdout | `test_lots_of_stderr_does_not_block` |
| 9 | `base[0]` resolved with `shutil.which`; bare name found on `PATH` | `test_bare_command_name_is_resolved_on_path` (not found: `test_missing_command_raises_claude_error`) |

## Changed files
- `specdesk/runner.py` (new)
- `tests/test_runner.py` (new)
- `docs/DECISIONS.md` (entry 5 appended)
- `docs/Reports/002.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 17 passed in 4.89s, on Windows. The POSIX branches (process group kill, shell wrapper in the criterion 9 test) were not run.
The tests were written together with the new module; no separate failing run before it was made.

## Left to do
Nothing for this task. Notes for later tasks (not tested here):
- A Windows `claude.cmd` wrapper is run through `cmd.exe` even without `shell=True`, so shell characters in arguments may be interpreted. The prompt goes through stdin and is not affected; the caller should only pass a `resume` ID it got from `claude`, or validate it.
- On Windows `shutil.which` also looks in the current directory before `PATH`.
- On Windows, a child left behind after `claude` itself has exited survives a timeout (see decision 5).
- A result with `is_error` is yielded like any other; the caller has to check it.

```
