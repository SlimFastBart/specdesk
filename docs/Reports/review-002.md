Review: PASS

# Review of task 002: run one turn

All nine acceptance criteria are met by the code, and each has its own test in `tests/test_runner.py`. I found no blocking defect. I reviewed by reading the code and diff only and did not run the tests, so "17 passed" is the builder's claim. The POSIX branches were not run, as the report says.

## Criteria

| N | Result | Notes |
|---|---|---|
| 1 | met | `build_argv` gives the exact flags and adds `--resume ID` only when `resume` is given. |
| 2 | met | No shell. A thread writes the UTF-8 prompt to stdin and closes it. Events are yielded line by line, and the release-file test shows the first one arrives before the process can exit. |
| 3 | met | `cwd` is passed to `Popen`. |
| 4 | met | The error is raised after the events, with the exit code and the last 200 characters of stderr. The test checks the exact tail. |
| 5 | met | The message is exactly `no result from claude`. |
| 6 | met, with a limit | The process tree is killed (`taskkill /T`, or `killpg` on POSIX). The heartbeat-file test shows the child stops. See findings 2 and 3. |
| 7 | met | A missing command raises `ClaudeError`. |
| 8 | met | A separate thread drains stderr and keeps a bounded tail. |
| 9 | met | `shutil.which` resolves `base[0]`, and the test runs a wrapper by bare name through `PATH`. |

## Scope and project rules
- `specdesk/stream.py` and its tests are unchanged.
- `docs/DECISIONS.md` only gains entry 5.
- Tests use a fake script, and nothing calls a real model or the API.
- The report states that there was no separate failing test run before the module was written. The module is new.

## Audit items
- **`docs/Reports/jobbase-002.txt` out of scope:** it holds only the base commit hash, and `jobbase-001.txt` is tracked the same way. It looks like a workflow file, so it is not a concern.
- **No `Stats:` line in the report:** a report-format gap that does not affect the code.

## Findings (none blocking)
1. **A prompt that cannot be encoded leaves the process unmanaged** (`specdesk/runner.py`, the `_write` thread setup in `run_turn`). `prompt.encode("utf-8")` runs after `Popen` and before the `try`/`finally`. A lone surrogate such as `"\ud800"`, which JSON input can produce, raises `UnicodeEncodeError` instead of `ClaudeError`, and `_kill_tree` is never called. Encoding the prompt before `Popen` would prevent the leaked process. The web layer that will accept user text should have this fixed first.
2. **A child that outlives `claude` on Windows survives the timeout.** The turn still raises "timed out", but the child keeps running. Decision 5 and the report both disclose this.
3. **A leftover child that keeps writing to stdout can defeat the timeout** (the deadline check in the `run_turn` loop). Once `claude` itself has exited, the deadline is enforced only if the line queue runs empty. A child that inherited stdout and writes continuously would keep the loop going. This comes from reading the code and is unlikely with the real tool.
