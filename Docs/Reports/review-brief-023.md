# Review brief for task 023
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: c1721553b1ae116aa30f65e113e90c660da66921 (git diff c1721553b1ae116aa30f65e113e90c660da66921...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-023.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/023.md          |  33 ++++++++++++
 Docs/Reports/jobbase-023.txt |   1 +
 docs/DECISIONS.md            |   9 ++++
 panel/src/StatusBar.test.tsx | 122 +++++++++++++++++++++++++++++++++++++++++++
 panel/src/StatusBar.tsx      |  52 ++++++++++++++++++
 panel/src/styles.css         |  21 ++++++++
 6 files changed, 238 insertions(+)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

# Task 023: the status bar with the 5-hour limit and the cost

| N | criterion | test |
|---|-----------|------|
| 1 | Agent line: running with job, idle, unknown, no project | `the agent line says running with the job, idle, unknown or no project` |
| 2 | Windows are meters with rounded `aria-valuenow`; `null` shows `-` without it | `each window is a meter with a rounded percent, or - without a value` |
| 3 | `meter-high` on the 5-hour meter from 0.8 | `only the 5-hour meter gets meter-high, from 0.8 on` |
| 4 | Reset countdown against `now`; nothing for `null` | `the reset time is counted from now, and nothing shows without one` |
| 5 | Chat cost with two decimals, `-` when missing | `the chat cost has two decimals, or - when missing` |
| 6 | Renders from props only | `the bar renders from its props only: no fetch, no timer, no Date.now()` |

## Changed files
- `panel/src/StatusBar.tsx` (new)
- `panel/src/StatusBar.test.tsx` (new)
- `panel/src/styles.css`: styles for the bar and the meters
- `docs/DECISIONS.md`: entry 27
- `Docs/Reports/023.md`: this report

## Test result
`uv run --with pytest --with httpx python scripts/verify.py` passed: 268 Python tests, 18 panel tests (6 of them new), type
check and build. The new tests were not run before the component existed; they import a module that was new in this task.

## Choices where the specification was silent
- Minutes to the reset are rounded up (30 seconds left reads `resets in 1m`).
- `usage` may be `null`; every value then shows `-`.
- A running agent without a job shows `Agent: unknown`.
- A 5-hour value such as 0.799 reads `5h 80%` without `meter-high`.

## Left to do
- `StatusBar` is not used in `App.tsx` yet (outside this task), so its look was not checked in a browser.

```
