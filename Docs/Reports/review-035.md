Review: PASS

# Review of task 035

The diff (`0ffa545...HEAD`) meets the spec, and I found no blocking defects. I reviewed by reading only and did not run tests or the build. The report's figures (384 pytest tests, 33 panel tests, panel build) and its failing run before the implementation are therefore unverified.

## Acceptance criteria
| # | Result | Evidence |
|---|--------|----------|
| 1 | met | `specdesk/evalmodel.py:31-33` counts `check_spec(reply.markdown, project_dir)` and does not special-case 1. The test covers 0, 1 and 2 problems, and a missing path that shows `project_dir` reaches the check. |
| 2 | met | `evalmodel.py:34-37`; both reply kinds are tested. |
| 3 | met | `evalmodel.py:23` passes `INTAKE_PROMPT` alone; the test compares the exact call. |
| 4 | met | `evalmodel.py:57-66`; the test replaces `evalmodel.run_turn` and compares all arguments, both with `--claude-cmd` and `--project` and with the defaults. |
| 5 | met | `evalmodel.py:76-81` writes only after `answer` succeeds, so an error event leaves stdout empty, prints to stderr and returns 1. This is tested after a partial text event. |
| 6 | met | The guard is at `evalmodel.py:85-86`; the subprocess test checks the exit code, empty stdout and the stderr message. |
| 7 | met | Each test injects `turn`, replaces `run_turn`, or names a command that does not exist. |

## Scope and project rules
- No file on the "Do not touch" list changed. Besides the three files in scope, the diff adds only the report and `jobbase-035.txt`.
- `docs/DECISIONS.md` has entry 37 with context, decision and consequence.
- The model is reached only through `run_turn`, which starts the `claude` command line tool.

## Minor notes (not blocking)
- **UTF-8 on the real streams is untested** (`evalmodel.py:69-74`). The criterion 5 test passes `StringIO` objects, and the module test sends only `hi` and fails before writing any output. Removing either `reconfigure` call would therefore break no test. The code itself matches the spec.
- **An empty `--claude-cmd ""` is not handled** (`evalmodel.py:55`). `run_turn` reads `base[0]` from an empty list, so the command ends with an `IndexError` traceback instead of a short message.
- **The report has no `Stats:` line**, which the scripted audit flagged as soft. It does not affect the code.
- **No real run was made.** The report says the command was not tried with a real `claude` or with evalkit, and the spec's tests do not require it.
