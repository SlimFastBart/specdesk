Review: PASS

Task 021 meets all five acceptance criteria, and I found no blocking defect. This was a read-only review: I did not run the build or tests, so the report's GREEN result (268 Python tests, 6 panel tests, panel build) is not independently confirmed.

## Criteria
| # | Result | Evidence |
|---|--------|----------|
| 1 | Met | `panel/src/api.ts:32-35` calls the four relative routes and unwraps `tasks` and `runs`. The test `each getter calls its route and returns the parsed data` covers all four. |
| 2 | Met | `api.ts:36-38` sends `POST /api/tasks/{n}/run` and returns nothing. The test checks the exact call and the `undefined` result on 202. |
| 3 | Met | `api.ts:16-23` throws status 0 with `server not reachable` on a rejected fetch. For status 400 or more it uses `detail` only when it is a string, else the status text. The test covers text detail, list detail, a non-JSON body and a rejected fetch. |
| 4 | Met | `api.ts:37` uses `encodeURIComponent`. The test uses input containing `/`, a space, `?` and `#`. |
| 5 | Met | The module has no `window`, `document` or mutable module state. The test file runs in the node environment and every request goes to a fake fetch. |

## Scope and project rules
- **Types:** `Task`, `AgentState` and `JobRun` match the dataclasses in `specdesk/queue.py`, including which fields are nullable. `Usage` matches `/api/usage` in `specdesk/api.py` and the stored usage fields.
- **Scope:** the diff stat shows no change to any "Do not touch" path. The extra files are the report and `jobbase-021.txt`.
- **Single caller:** a search of `panel/src` for direct `fetch(` and `fetchFn(` calls finds only the call in `api.ts`.
- **Decisions:** `docs/DECISIONS.md` entry 25 has context, decision and consequence. It states that a successful non-JSON answer throws the parser's error instead of `ApiError`. The spec does not require otherwise.

## Minor notes (not blocking)
- `panel/src/api.test.ts:91`: `vi.unstubAllGlobals()` runs only if every assertion before it passes. A failure would leave `fetch` stubbed for the rest of that file. It is the last test, so there is no effect today.
- The audit's soft finding that the report has no `Stats:` line is correct. A search of `Docs/Reports` found no report with a line starting `Stats:`, and the spec does not ask for one.
