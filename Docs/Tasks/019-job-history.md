# Task 019: job history, duration and cost for the panel

Status: todo   Depends on: 018   Model: sonnet   Turns: 70

## Goal
The panel shows how long each job took and what the intake chat has cost so far. Tasks 001 to 018 exist and are merged. Job times come from `.spec-forge/events.jsonl` (the finish event carries the time the job ended).

## Scope
- `specdesk/queue.py`: `job_history(project_dir: Path, limit: int = 20) -> list[JobRun]`; `@dataclass(frozen=True) JobRun` with `job: str`, `started: str`, `finished: str | None`, `seconds: int | None`, `outcome: str | None`, `exit: int | None`
- `specdesk/api.py`: `GET /api/history`; extend the existing `GET /api/usage` result with `chat_cost_usd` (the sum of the cost column of the usage table) if it does not have it
- `tests/test_queue.py`, `tests/test_api_tasks.py`, `tests/test_api.py`: new and updated tests
- `docs/DECISIONS.md`, `docs/ROADMAP.md`: append an entry; tick the phase 3 backend items
- `README.md`: add the route

## Do not touch
- `specdesk/context.py`, `specdesk/store.py` (use its existing methods), `specdesk/stream.py`, `specdesk/spec_check.py`, `specdesk/static/index.html`

## Acceptance criteria
1. `job_history` pairs each `job_started` with the next `job_finished` of the same job and returns the runs, newest first, at most `limit`; a start without a finish gives `finished`, `seconds`, `outcome`, `exit` all `None`.
2. `seconds` is the whole seconds between the two times; a finish earlier than its start, or a time that does not parse, gives `seconds` `None` and never raises.
3. Broken lines and unknown events are skipped; a missing file gives an empty list.
4. `GET /api/history` returns `{"runs": [...]}`; 404 without a project folder.
5. `GET /api/usage` contains `chat_cost_usd` as a number (0 when nothing is recorded), without changing the keys it already has.

## Tests
Each criterion has its own test; no real model.
