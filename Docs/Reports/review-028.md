Review: PASS

No blocking findings. The change meets all three acceptance criteria. I reviewed it by reading the diff and code; I ran no tests or build, so the test results below are the report's claims.

## Acceptance criteria

| N | Result | Evidence |
|---|---|---|
| 1 | Met | `panel/src/TaskTable.tsx:43` requires status `todo` (lowercased) and `task.verdict === null`. The server sends either a non-empty verdict string or `None` (`specdesk/queue.py:15` and `:164`), so the strict `null` check is enough. The test at `panel/src/TaskTable.test.tsx:87` covers `null`, `GREEN`, `NEEDS-EYES` and `RED`, and checks that only row 001 has a button. |
| 2 | Met | Only the button condition changed in the component. Existing, unchanged tests cover the cells (line 37), the disabled button while the agent is busy and the case-insensitive `ToDo` (line 66), and `No tasks yet` (line 110). |
| 3 | Met | The test at `panel/src/TaskTable.test.tsx:101` checks the cell text, both chip classes and an empty action cell. |

## Scope and project rules
- The code changes stay within the three files in scope; the other additions are the report and the job base file under `Docs/Reports/`. No "do not touch" path appears in the diff.
- Entry 31 in `docs/DECISIONS.md` has context, decision and consequence, and correctly says it narrows entry 26.
- From the code, both new tests would fail without the change, because a `todo` task with a verdict used to get a button. This matches the report.
- The report says no existing test needed updating. I found no existing test in `TaskTable.test.tsx` that expected a button on a `todo` task with a verdict, and the default task in `App.test.tsx` has `verdict: null`.
- The new tests use no real server or model.

## Notes (not blocking)
- The report has no `Stats:` line (the audit's soft finding). The spec does not ask for one.
- A task with a `RED` verdict can no longer be started again from the panel. The spec requires this, and both the report and decision 31 say so.
- The report says the panel was not checked by eye in a browser. No criterion requires that.
