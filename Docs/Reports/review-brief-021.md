# Review brief for task 021
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 9dced5716059a44a59d324ed7bfc94a206038412 (git diff 9dced5716059a44a59d324ed7bfc94a206038412...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-021.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/021.md          | 25 ++++++++++++
 Docs/Reports/jobbase-021.txt |  1 +
 docs/DECISIONS.md            |  9 +++++
 panel/src/api.test.ts        | 92 ++++++++++++++++++++++++++++++++++++++++++++
 panel/src/api.ts             | 41 ++++++++++++++++++++
 panel/src/types.ts           | 38 ++++++++++++++++++
 6 files changed, 206 insertions(+)
```

## Spec
```
# Task 021: the panel's typed API client

Status: todo   Depends on: 020   Model: sonnet   Turns: 70

## Goal
The panel reads the queue from the server. One small typed module is the only place that calls `fetch`. Tasks 001 to 020 exist and are merged; the routes are in `specdesk/api.py` (read it for the exact JSON): `GET /api/tasks`, `GET /api/agent`, `GET /api/history`, `GET /api/usage`, `POST /api/tasks/{number}/run`.

## Scope
- `panel/src/types.ts` (new): `Task`, `AgentState`, `JobRun`, `Usage` mirror the JSON of those routes (nullable fields typed `| null`)
- `panel/src/api.ts` (new): `class ApiError extends Error` with `status: number` and `detail: string`; `createApi(fetchFn: typeof fetch = fetch)` returning `{ getTasks, getAgent, getHistory, getUsage, queueTask }`
- `panel/src/api.test.ts` (new)
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/`, `scripts/`, `panel/package.json`, `panel/src/App.tsx`, `panel/src/main.tsx`

## Acceptance criteria
1. Each getter calls `fetchFn` with the route path (relative, `/api/...`), parses the JSON and returns `tasks` of `{tasks: [...]}` and `runs` of `{runs: [...]}` as plain arrays; `getAgent` and `getUsage` return the object.
2. `queueTask("020")` sends `POST /api/tasks/020/run` and resolves with no value on 202.
3. A response with a status of 400 or more throws `ApiError` with that status and `detail` taken from the JSON field `detail` when it is text, else the status text; a network failure (fetch rejects) throws `ApiError` with status 0 and the message `server not reachable`.
4. A task number is put into the URL with `encodeURIComponent`.
5. The module does not touch `window`, `document` or global state, and no test uses a real server.

## Tests
Each criterion has its own Vitest test with a fake fetch.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | Getters call their route, parse the JSON, unwrap `tasks` and `runs` | `each getter calls its route and returns the parsed data` |
| 2 | `queueTask` sends the POST and resolves with no value on 202 | `queueTask posts to the run route and resolves with no value on 202` |
| 3 | Status 400 or more and network failure throw `ApiError` | `a failed response or a failed fetch throws ApiError` |
| 4 | The task number is encoded into the URL | `the task number is encoded into the URL` |
| 5 | No `window`, `document` or global state; no real server | `the client works without window or document and uses only the fetch it is given` |

## Changed files
- `panel/src/types.ts` (new)
- `panel/src/api.ts` (new)
- `panel/src/api.test.ts` (new)
- `docs/DECISIONS.md` (entry 25)
- `docs/Reports/021.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py` exited 0: 268 Python tests passed (2 deprecation warnings
from dependencies), 6 panel tests passed (5 of them new), and the panel build (`tsc --noEmit && vite build`) succeeded.
Before `api.ts` existed, the same command failed because `api.test.ts` could not import `./api`.

## Left to do
Nothing for this task. No component uses the client yet.

```
