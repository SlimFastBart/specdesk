# Review brief for task 028
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 43bc85e40621a399b010d4186ce2c6cec9bb118f (git diff 43bc85e40621a399b010d4186ce2c6cec9bb118f...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-028.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/028.md          | 22 ++++++++++++++++++++++
 Docs/Reports/jobbase-028.txt |  1 +
 docs/DECISIONS.md            |  7 +++++++
 panel/src/TaskTable.test.tsx | 23 +++++++++++++++++++++++
 panel/src/TaskTable.tsx      |  2 +-
 5 files changed, 54 insertions(+), 1 deletion(-)
```

## Spec
```
# Task 028: no Run button on tasks that already ran

Status: todo   Depends on: 027   Model: sonnet   Turns: 60

## Goal
The agent does not rewrite the `Status:` line of a spec, so every task in the panel is still `todo`, also those with a green report, and each shows a Run button. A task that has a verdict has already run. Tasks 001 to 027 exist and are merged.

## Scope
- `panel/src/TaskTable.tsx`: the Run button needs status `todo` (compared without case) and no verdict
- `panel/src/TaskTable.test.tsx`: new and updated tests
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/`, `scripts/`, `panel/src/api.ts`, `panel/src/types.ts`, `panel/src/App.tsx`, `panel/src/StatusBar.tsx`, `panel/src/App.test.tsx`

## Acceptance criteria
1. A task with status `todo` and verdict `null` has a Run button; a task with status `todo` and any verdict (`GREEN`, `NEEDS-EYES`, `RED`) has none.
2. Everything else about the table (the cells, the disabled button while the agent is busy, `No tasks yet`) behaves as before.
3. A task with status `todo` and a verdict shows its chips as before; nothing in the row suggests that it can still be started.

## Tests
Each criterion has its own Vitest test; existing tests that built a `todo` task with a verdict and expected a button follow the change.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `todo` with verdict `null` has a Run button; `todo` with `GREEN`, `NEEDS-EYES` or `RED` has none | `a todo task has a Run button only while it has no verdict` |
| 2 | The rest of the table (cells, disabled button while the agent is busy, `No tasks yet`) behaves as before | `one row per task in the given order with number, title, status, verdict and newest duration`; `only a todo row has a Run button, disabled while the agent is busy, that calls onRun once`; `no tasks renders No tasks yet` (all unchanged) |
| 3 | A `todo` task with a verdict shows its chips as before; nothing in the row suggests it can be started | `a todo row with a verdict shows its chips and an empty action cell` |

## Changed files
- `panel/src/TaskTable.tsx`: Run also needs verdict `null`.
- `panel/src/TaskTable.test.tsx`: two new tests (criteria 1 and 3). No existing test expected a button on a `todo` task with a verdict, so none was changed.
- `docs/DECISIONS.md`: entry 31.
- `Docs/Reports/028.md`: this report.

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`
- Before the code change: both new tests failed, the other 25 panel tests and 281 Python tests passed.
- After: 281 Python tests passed, 27 panel tests passed, panel build succeeded.

## Left to do
Nothing for this task. The panel was not checked by eye in a browser. A task with any verdict, also `RED`, can no longer be started again from the panel (noted in decision 31).

```
