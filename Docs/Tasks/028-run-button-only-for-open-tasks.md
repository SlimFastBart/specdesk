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
