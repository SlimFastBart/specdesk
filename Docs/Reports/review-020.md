Review: PASS

No blocking findings. I reviewed this from the diff and the files only. As the brief requires, I ran no tests, build or verify, so the test counts below are the report's claim.

## Criteria

| N | Result | Basis |
|---|--------|-------|
| 1 | Met | pytest runs first with `cwd=root`, and a non-zero code returns at once (`scripts/verify.py:10-14`). `test_pytest_failure_is_returned_at_once` covers it. |
| 2 | Met | Without `panel/package.json`, the pytest code is returned. Tested with codes 0 and 5. |
| 3 | Met | Panel tests run before the build, using the path from `which("npm")`. The first non-zero code wins (`scripts/verify.py:27-30`). Tested for all passing, test failure and build failure. |
| 4 | Met | One `panel:` line names what is missing, and the script returns 1 without running npm. Tested for missing `node_modules`, missing npm, and both. |
| 5 | Met | Commands are string lists, with no `shell` or `env` argument. `main` only checks paths under `root/panel`. The test covers commands, shell and environment. |
| 6 | Met | `spec-forge.json` changes only `verify`, and the test compares the whole parsed object. |

## Scope and rules
- Nothing under `specdesk/`, `panel/` or the other tests changed. Besides the scoped files, the diff adds only `Docs/Reports/020.md` and `Docs/Reports/jobbase-020.txt`.
- Both Vitest rules were added to `CLAUDE.md`, and decision 24 in `docs/DECISIONS.md` has context, decision and consequence.
- The new tests inject fake `run` and `which`, so no real pytest, npm or model runs inside them.

## Notes (not blocking)
- **Criterion 5, file system half:** no test checks that nothing outside `root` is read; the report says so. I read `scripts/verify.py`, and the claim holds for the current code, but a later change could break it without failing a test.
- **Real run not shown:** the report says `python scripts/verify.py` with the real npm tests and build was never run. The fake-based tests therefore don't show that the panel passes, or that the `npm` call works on this Windows machine. The first real verify run will show both.
- **Fresh checkouts:** verify now fails without `npm ci` in `panel/`, including for Python-only tasks. The spec requires this, and decision 24 records it.
- **Audit finding:** the "no Stats: line" item is soft and does not affect any criterion. A search of `Docs/Reports` found no `Stats:` line in any report.
