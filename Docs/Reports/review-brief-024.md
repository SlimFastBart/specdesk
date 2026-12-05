# Review brief for task 024
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 2d3eca0bb2f86c5ab6e13babea15b1c0afa28963 (git diff 2d3eca0bb2f86c5ab6e13babea15b1c0afa28963...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-024.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/024.md           |  37 +++++++++++
 Docs/Reports/jobbase-024.txt  |   1 +
 docs/DECISIONS.md             |  11 +++
 docs/ROADMAP.md               |   2 +-
 panel/src/App.test.tsx        | 151 +++++++++++++++++++++++++++++++++++++++++-
 panel/src/App.tsx             |  74 ++++++++++++++++++++-
 panel/src/styles.css          |  19 ++++++
 panel/src/usePolling.test.tsx |  86 ++++++++++++++++++++++++
 panel/src/usePolling.ts       |  39 +++++++++++
 9 files changed, 414 insertions(+), 6 deletions(-)
```

## Spec
```
# Task 024: the panel app with polling

Status: todo   Depends on: 023   Model: sonnet   Turns: 80

## Goal
Put the pieces together. The panel loads the queue, the agent state, the history and the usage, refreshes them on a timer, and queues a task from the Run button. Tasks 001 to 023 exist and are merged.

## Scope
- `panel/src/usePolling.ts` (new): `usePolling(load: () => Promise<void>, intervalMs: number)` returning `{ refresh }`
- `panel/src/App.tsx`: `App({ api = createApi(), intervalMs = 5000 })`
- `panel/src/App.test.tsx`: replace the placeholder test with the real ones
- `panel/src/usePolling.test.tsx` (new)
- `panel/src/styles.css`: styles for the page layout and the error banner
- `docs/DECISIONS.md`, `docs/ROADMAP.md`: append an entry; tick the panel items of phase 3

## Do not touch
- `specdesk/`, `scripts/`, `panel/src/api.ts`, `panel/src/types.ts`, `panel/src/TaskTable.tsx`, `panel/src/StatusBar.tsx`, `panel/src/format.ts`, `panel/package.json`

## Acceptance criteria
1. `usePolling` calls `load` once at start, then every `intervalMs` (fake timers in the test), never overlaps two calls (a call still running is not started again), and stops its timer when the component is unmounted.
2. `refresh()` calls `load` at once and returns its promise.
3. `App` loads tasks, agent, history and usage together at start and shows the `StatusBar` and the `TaskTable` with them; `agentBusy` is true when the agent state is `running`.
4. Clicking Run calls `api.queueTask(number)` and then refreshes at once.
5. An `ApiError` from a load or from queuing shows its `detail` in an element with `role="alert"`; the next successful load removes it. A 409 from queuing shows `detail` the same way.
6. The page heading is `specdesk` and a link `Chat` points to `/` (the chat page).
7. `App` takes the API as a prop, so every test passes a fake; no test uses a real server or a real clock.

## Tests
Each criterion has its own Vitest test with a fake api object and fake timers.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `usePolling` loads at start and every interval, never overlaps, stops on unmount | `polls at start and every interval, never overlaps, and stops on unmount` |
| 2 | `refresh()` loads at once and returns its promise | `refresh calls load at once and returns its promise, after the running call if there is one` |
| 3 | `App` loads the four together and shows `StatusBar` and `TaskTable`; `agentBusy` while running | `loads tasks, agent, history and usage together and shows them` |
| 4 | Run calls `api.queueTask(number)`, then refreshes at once | `Run queues the task and then refreshes at once` |
| 5 | An `ApiError` from a load or queuing (409 too) is an alert until the next successful load | `an ApiError from a load or from queuing is an alert until the next successful load` |
| 6 | Heading `specdesk`, link `Chat` to `/` | `the heading is specdesk and the Chat link points to the chat page` |
| 7 | `App` takes the API as a prop; no real server or clock | `the app uses only the api and the clock it is given, every 5 seconds by default` (all App tests use a fake api and fake timers) |

## Changed files
- `panel/src/usePolling.ts` (new)
- `panel/src/usePolling.test.tsx` (new)
- `panel/src/App.tsx`
- `panel/src/App.test.tsx`
- `panel/src/styles.css`
- `docs/DECISIONS.md` (entry 28)
- `docs/ROADMAP.md` (ticked "tasks 021 to 024")
- `docs/Reports/024.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py` passed: 268 Python tests, 25 panel tests, type check and build.
The new tests were not run against the old placeholder `App` separately.

## Behaviour to know about
- A `refresh()` during a running load cannot call `load` at once without overlapping, so it runs one more load right after it.
- The four loads succeed or fail together. Without a project folder the panel shows only the error, not the usage.
- A load that never answers stops the polling until the page is reloaded.
- A message from a failed Run can vanish quickly if a load is already under way.

## Left to do
- The panel was not checked in a browser, so the layout and banner styles are unseen.
- The server does not serve the built panel yet (task 025); until then `/` is the chat page and the panel runs through Vite.
- `docs/ROADMAP.md` still shows task 020 (verify script) unticked; it is not a panel item, so it was left.

```
