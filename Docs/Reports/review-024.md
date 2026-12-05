Review: PASS

All seven acceptance criteria are met in the code, and each has a Vitest test. I found no blocking defect. I ran no build, tests or verify script (read-only review), so the report's "268 Python tests, 25 panel tests, type check and build" is unconfirmed. A search of `panel/src` does find 25 test declarations.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | met | `usePolling.ts` loads on mount, skips a tick while a call is running and clears the interval on unmount. The first test in `usePolling.test.tsx` covers all of this, including a timer count of 0 after unmount. |
| 2 | met | An idle `refresh()` calls `load` synchronously and returns its promise. During a running call, it returns a shared promise for one follow-up call. This is how it avoids overlap, and it is tested and recorded in decision 28. |
| 3 | met | `Promise.all` loads the four together, and `agentBusy` is `data.agent.state === "running"`. The test checks that all four are requested before any has to answer, and that Run is disabled while the agent is running. |
| 4 | met | `run()` awaits `queueTask(number)`, then `refresh()`. The test shows the second load happens with no time advanced. |
| 5 | met | `detail` is shown under `role="alert"` for load and queue errors, including 409, and a successful load clears it. |
| 6 | met | The heading is `specdesk` and the `Chat` link points to `/`. |
| 7 | met | `api` is a prop with the specified defaults. The new tests use fake APIs and fake timers, and one asserts that the global `fetch` is never called. |

## Scope and rules
- The diff of the "Do not touch" paths against the base commit is empty.
- Decision 28 was added with context, decision and consequence. The panel line of phase 3 is ticked in the roadmap.
- The behaviour tests depend on a hook, table, link and `api` prop that the old placeholder did not have, so they could not have passed before. The report says they were not run against it.

## Notes (not blocking)
- **Double click on Run:** the button stays enabled while `queueTask` is pending (`App.tsx`, `run`), so a quick second click sends a second request. What the server does with it was not checked. The spec does not ask for a guard, and `TaskTable.tsx` was off limits, although `App` could ignore the repeat itself.
- **Short-lived Run error:** a load already in flight when Run fails clears the message as soon as it succeeds. The report and decision 28 both disclose this.
- **Hung request:** a load that never answers stops polling until the page is reloaded, because `api.ts` has no timeout and was off limits. This is also disclosed and could be a follow-up task.
- **Unseen layout:** the report says the page was not checked in a browser. No criterion requires it.
- **Audit:** the report has no `Stats:` line (soft finding). It does not affect the verdict.
