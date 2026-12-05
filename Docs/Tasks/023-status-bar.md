# Task 023: the status bar with the 5-hour limit and the cost

Status: todo   Depends on: 022   Model: sonnet   Turns: 70

## Goal
The panel shows what the owner watches while agents run: the agent's state, how much of the 5-hour and 7-day windows is used, when the 5-hour window resets, and what the intake chat has cost. Tasks 001 to 022 exist and are merged.

## Scope
- `panel/src/StatusBar.tsx` (new): `StatusBar({ agent, usage, now })` with `now: Date` injected
- `panel/src/StatusBar.test.tsx` (new)
- `panel/src/styles.css`: add the styles for the bar and the meters
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/`, `scripts/`, `panel/src/api.ts`, `panel/src/types.ts`, `panel/src/TaskTable.tsx`, `panel/src/App.tsx`, `panel/package.json`

## Acceptance criteria
1. The agent line reads `Agent: running 019` when the state is running with a job, `Agent: idle` when idle, and `Agent: unknown` otherwise; with `agent` null it reads `Agent: no project`.
2. Each window is shown as a meter with `role="meter"`, `aria-valuenow` set to the percent (rounded whole number, from the 0 to 1 value) and the text `5h 41%` and `7d 17%`; a value of `null` shows `5h -` and no `aria-valuenow`.
3. When the 5-hour value is 0.8 or more, the meter gets the class `meter-high`.
4. `resets_at` (seconds since the epoch) is shown as `resets in 2h 05m` computed against `now` (`resets in 9m` under an hour, `resets now` when already past); `null` shows nothing.
5. The chat cost is shown as `Chat cost $1.23` with two decimals; a missing value shows `Chat cost -`.
6. The component renders from its props only: no fetch, no timer, no `Date.now()`.

## Tests
Each criterion has its own Vitest test.
