# Task 017: the task list over HTTP

Status: todo   Depends on: 016   Model: sonnet   Turns: 70

## Goal
The panel needs the queue as JSON. Tasks 001 to 016 exist and are merged; `specdesk/queue.py` has `list_tasks` and `agent_state`.

## Scope
- `specdesk/api.py`: `GET /api/tasks`, `GET /api/tasks/{number}`, `GET /api/agent`
- `tests/test_api_tasks.py` (new)
- `docs/DECISIONS.md`: append an entry (project rule)
- `README.md`: add the three routes to the route list

## Do not touch
- `specdesk/queue.py`, `specdesk/context.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `specdesk/static/index.html`

## Acceptance criteria
1. `GET /api/tasks` returns `{"tasks": [...]}` with every field of `Task` as JSON (`null` for `None`), in number order; it returns 404 when the app has no project folder.
2. `GET /api/tasks/{number}` returns the same fields plus `spec` (the text of the spec file) and `report` (the text of `Docs/Reports/NNN.md` or `null`); an unknown number gives 404; a number that is not three digits gives 404 and never reads a path built from the input (a test with `../x` and `001/../../x` checks that nothing outside `Docs/Tasks` is read).
3. `GET /api/agent` returns the fields of `AgentState`; without a project folder it returns 404.
4. Text files are read as UTF-8 with replacement of bad bytes; a spec that is not valid UTF-8 does not give a 500.

## Tests
Each criterion has its own test with a temporary project; no real model.
