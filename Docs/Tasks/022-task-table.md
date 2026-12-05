# Task 022: the task table

Status: todo   Depends on: 021   Model: sonnet   Turns: 70

## Goal
The panel shows the queue as a table with a Run button per task. Tasks 001 to 021 exist and are merged; `panel/src/types.ts` has the types.

## Scope
- `panel/src/format.ts` (new): `formatDuration(seconds: number | null): string`
- `panel/src/TaskTable.tsx` (new): `TaskTable({ tasks, runs, agentBusy, onRun })`
- `panel/src/format.test.ts`, `panel/src/TaskTable.test.tsx` (new)
- `panel/src/styles.css` (new) and its import in `panel/src/main.tsx`: small plain styles for the table and the status chips (colour per status: todo, running, done, and the verdicts green, needs-eyes, red)
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/`, `scripts/`, `panel/src/api.ts`, `panel/src/types.ts`, `panel/src/App.tsx`, `panel/package.json`

## Acceptance criteria
1. `formatDuration` gives `m:ss` for under an hour (`0:00`, `0:09`, `2:05`), `h:mm:ss` from one hour, and `-` for `null`.
2. `TaskTable` renders one row per task in the given order with these cells: number, title, status, verdict (`-` when none), duration of the newest run of that job from `runs` (`-` when none or not finished).
3. The status and the verdict are shown as chips whose CSS class is `chip chip-<lowercase value with spaces as dashes>`; an empty status shows `-`.
4. A row has a Run button only when the status, compared without case, is `todo`; the button is disabled while `agentBusy` is true; clicking it calls `onRun(number)` once.
5. No tasks renders the text `No tasks yet`.
6. The component does no fetching and keeps no state of its own.

## Tests
Each criterion has its own Vitest test with Testing Library; the button test uses a mock `onRun`.
