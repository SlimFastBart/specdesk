Review: PASS

All six acceptance criteria are met by the code, and each has a test. I found one edge-case bug that the change introduces (finding 1), which should be fixed in a follow-up. This review is from reading the code and diff only. I did not run the tests, so "180 passed" is the report's claim, and an attempt to reproduce finding 1 was not approved.

## Criteria

| N | Result | Basis |
|---|---|---|
| 1 | Met | `_system_prompt` (`specdesk/api.py:65`) returns `INTAKE_PROMPT`, a blank line and the summary, or `INTAKE_PROMPT` alone without a project folder. The repair turn gets the same treatment. |
| 2 | Met | The summary is built on each `_turn` call with no caching, and the two-turn test covers it. |
| 3 | Met | `GET /api/context` (`specdesk/api.py:249`) returns the three fields, and 404 for a missing folder. `next_number` comes from the same helper as the summary's `Specs` section. |
| 4 | Met in code | `refreshContext` uses `textContent` and clears the line on 404. The test only checks the page as text; how it looks in a browser has not been checked. |
| 5 | Met | Any `Exception` from `project_summary` is logged and the prompt falls back to `INTAKE_PROMPT`. Two failure types are tested. |
| 6 | Met | The new page code adds no `innerHTML`. |

## Audit findings
- **Scope, `tests/test_api_intake.py` and `tests/test_main.py` (hard):** acceptable. Both asserted the bare `INTAKE_PROMPT` with a project folder set, which criterion 1 changes. The edits are minimal and disclosed in the report. The `test_api_intake.py` assertion is now a prefix check, but it still requires three turns, and the new test checks the exact prompt.
- **No `Stats:` line (soft):** true, and it does not affect the code.
- **Do not touch:** none of the listed files appear in the diff.

## Findings (not blocking)

1. **A NUL character in the summary would break every turn** (`specdesk/api.py:70`).
   - **Cause:** `context.py` reads `CLAUDE.md` as UTF-8 with `errors="replace"`, so a UTF-16 file (what `>` writes in Windows PowerShell 5.1) decodes into text full of NULs without raising. That text now goes into the `--append-system-prompt` argument (`specdesk/runner.py:29`).
   - **Effect:** `Popen` rejects an argument containing a NUL with `ValueError`. `runner.py:67` catches only `OSError`, and `_answer` catches only `ClaudeError`. The stream would end without an `error` or `done` event, on every message for that project.
   - **Fix:** it fits within this task's files: strip `\0` from the summary in `_system_prompt`, and add a test with a UTF-16 `CLAUDE.md`.

2. **Project text now reaches the command line** (conditional, not verified). If `claude` resolves to a `.cmd` shim on Windows, `cmd.exe` parses the arguments. File names and `CLAUDE.md` lines from the project could then truncate the prompt or be read as shell syntax. I did not check which kind of executable is installed here. Passing the summary other than as a raw argument, or refusing `.cmd` shims, would need `runner.py`, which this task may not change.

3. **Known limits, already disclosed:** `api.py` imports the private `_specs`. The shown next number can differ from the one approval assigns when a folder in `Docs/Tasks` is named like a spec. Both are recorded in decision 17 and the report.

## Open for the owner
- Look at the project line in a real browser.
- Run the phase 2 gate manually with a real `claude`. `docs/ROADMAP.md` ticks the four items and does not claim the gate passed.
