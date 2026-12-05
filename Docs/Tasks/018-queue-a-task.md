# Task 018: queue a task from the panel

Status: todo   Depends on: 017   Model: sonnet   Turns: 70

## Goal
The owner starts a task from the page instead of creating a file by hand. spec-forge takes a job when a file `Docs/Tasks/inbox/NNN.run` appears. Tasks 001 to 017 exist and are merged.

## Scope
- `specdesk/queue.py`: `queue_task(project_dir: Path, number: str) -> Path` and `QueueError(Exception)` with a `reason: str`
- `specdesk/api.py`: `POST /api/tasks/{number}/run`
- `tests/test_queue.py`, `tests/test_api_tasks.py`: new tests
- `docs/DECISIONS.md`: append an entry (project rule)
- `README.md`: add the route

## Do not touch
- `specdesk/context.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `specdesk/static/index.html`

## Acceptance criteria
1. `queue_task` writes an empty `Docs/Tasks/inbox/NNN.run` (creating `inbox` if needed) and returns its path.
2. It raises `QueueError` with reason `unknown-task` when no spec NNN exists, `not-todo` when the spec's status is not `todo` (case-insensitive), `already-queued` when the `.run` file exists, and `agent-busy` when `agent_state` says a job is `running`.
3. The number must be exactly three digits, otherwise `QueueError` reason `unknown-task`; nothing outside `Docs/Tasks/inbox` is ever written (a test with `../x`).
4. `POST /api/tasks/{number}/run` returns 202 with `{"queued": "NNN"}`; `QueueError` becomes 409 for `not-todo`, `already-queued`, `agent-busy` and 404 for `unknown-task`; 404 without a project folder.
5. Queuing twice in a row gives 202 then 409 `already-queued`.

## Tests
Each criterion has its own test with a temporary project; no real spec-forge run.
