Review: PASS

Task 016 meets all seven acceptance criteria on reading the diff and code. I found no blocking defect. I did not run the tests, because the review is read-only, so "200 passed" is the report's claim.

## Acceptance criteria
| N | Result | Notes |
|---|---|---|
| 1 | met | `_spec_files` keeps only files matching `NNN-slug.md`, sorts by number and returns an empty list for a missing folder. It does not descend into `inbox`. |
| 2 | met | The title comes from line 1, else the slug. Header fields are read only before the first `## ` section. Missing fields give `""` or `None`. |
| 3 | met | The verdict must be on a line starting with `Verdict:`. A quoted mention in the middle of a line is ignored. |
| 4 | met | The last event per job and event name wins, and broken lines are skipped. The `job` and `time` strings match the shape of the project's real `events.jsonl`. |
| 5 | met | `RUNNING` and `DONE` lines parse as specified. Everything else gives `unknown`. |
| 6 | met | The summary, `GET /api/context` and approval all call `next_task_number`. The API test uses a folder named like a spec and checks that the page and approval numbers are equal. |
| 7 | met | Read and scan errors are caught, bad bytes are replaced, and deeply nested JSON is handled. |

Each criterion has a test on a temporary folder, and none calls a real model or spec-forge. The files on the "Do not touch" list are unchanged. `docs/DECISIONS.md` only gains entry 19.

## Audit findings
- **Scope (hard), `tests/test_api_intake.py`:** accepted. The one-line change moves a monkeypatch from the removed `api._next_number` to `api.next_task_number`. The test still checks that an existing file is not overwritten. Removing the old function is what keeps the page and approval numbers from differing, so the edit follows from the scope. The report discloses it.
- **Claims (soft), no `Stats:` line:** true. It does not affect the code.

## Non-blocking notes
- **Unlistable `Docs/Tasks`** (`specdesk/context.py:79`): if the folder can be written but not listed, approval now picks `001` instead of failing. Opening with `x` only protects an identical file name, so a different slug could create a second task 001. This is unlikely, follows from criterion 7's "empty value" rule, and entry 19 and the report mention it.
- **`idle` status line:** `<time> idle` gives `unknown`, which is what criterion 5 literally says. Decide before the page shows agent state (tasks 017 to 019) whether it should read as `idle`.
- **Builder process:** the report's session note says the builder ran shell commands against its instructions, including one that appended entry 19 to `docs/DECISIONS.md`. The committed diff for that file is append-only. This is for the owner to know and is not a code defect.
