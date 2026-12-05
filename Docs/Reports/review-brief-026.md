# Review brief for task 026
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: ef29e9815f364cf8ad7064e2c767824174a3100c (git diff ef29e9815f364cf8ad7064e2c767824174a3100c...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-026.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/026.md          | 24 ++++++++++++++++++++++++
 Docs/Reports/jobbase-026.txt |  1 +
 README.md                    |  2 ++
 tests/test_package.py        |  8 ++++++++
 4 files changed, 35 insertions(+)
```

## Spec
```
# Task 026: add a Panel line to the README

Status: todo   Depends on: none   Model: sonnet   Turns: 30

## Goal
Gate check of phase 3: a trivial task queued from the panel. Tasks 001 to 025 exist and are merged.

## Scope
- `README.md`: add the sentence `The panel shows the task queue.` as its own line at the end of the Panel section
- `tests/test_package.py`: one new test

## Do not touch
- everything else

## Acceptance criteria
1. `README.md` contains the line `The panel shows the task queue.` exactly once.
2. A test in `tests/test_package.py` reads `README.md` and asserts criterion 1.

## Tests
One test for criterion 2.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | `README.md` contains the line `The panel shows the task queue.` exactly once. | `test_readme_has_panel_queue_line_once` |
| 2 | A test in `tests/test_package.py` reads `README.md` and asserts criterion 1. | `test_readme_has_panel_queue_line_once` (failed before the README change, passed after) |

## Changed files

- `README.md`: added the sentence as its own paragraph at the end of the Panel section
- `tests/test_package.py`: one new test
- `Docs/Reports/026.md`: this report

## Test result

`uv run --with pytest --with httpx python scripts/verify.py`

- Before the README change: 1 failed (the new test), 281 passed.
- After: 282 pytest tests passed (2 deprecation warnings), 27 Vitest tests passed, panel type check and build succeeded.

## Left to do

Nothing.

```
