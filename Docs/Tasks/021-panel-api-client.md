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
