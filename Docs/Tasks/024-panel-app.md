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
