# Task 027: queue into the folder the watcher reads, and read the idle line

Status: todo   Depends on: 026   Model: sonnet   Turns: 70

## Goal
The gate check of phase 3 found two faults. The Run button wrote `Docs/Tasks/inbox/NNN.run`, but the spec-forge watcher takes jobs from `.spec-forge/inbox/NNN.run` inside the project, so a queued job was never picked up. And a watcher that has nothing to do writes the bare status line `2026-12-05T14:21:37 idle`, which the task 016 reader maps to `unknown`. Tasks 001 to 026 exist and are merged.

## Scope
- `specdesk/queue.py`: `queue_task` writes `.spec-forge/inbox/NNN.run` (creating the folders); the `already-queued` check looks at that file; `agent_state` reads a last line that is only a time and the word `idle` as state `idle`, with job and outcome `None`
- `tests/test_queue.py`, `tests/test_api_tasks.py`: updated and new tests (every existing assertion on the old folder follows the change)
- `README.md`: the route text says where the file goes
- `docs/DECISIONS.md`: append an entry that names the mistake in decision 20 or 21 (the old folder) and its cause: the folder of another agent was assumed instead of read from spec-forge

## Do not touch
- `specdesk/context.py`, `specdesk/api.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `panel/`, `scripts/`

## Acceptance criteria
1. `queue_task(project, "026")` creates the empty file `.spec-forge/inbox/026.run` and returns its path; nothing is written under `Docs/Tasks/inbox`.
2. A second call gives `QueueError` reason `already-queued`; a file left in the old `Docs/Tasks/inbox` does not count as queued.
3. The other reasons (`unknown-task`, `not-todo`, `agent-busy`) and the three-digit rule behave as before; nothing outside `.spec-forge/inbox` is ever written (the `../x` test stays).
4. `agent_state` returns state `idle` for a last line `2026-12-05T14:21:37 idle` (time set, job and outcome `None`); a line that continues with other words after `idle` is still `idle`; `paused`, `limit` and other words stay `unknown`; the `RUNNING` and `DONE` lines behave as before.
5. `POST /api/tasks/{number}/run` still answers 202 and the same error codes, and its test now checks the new file.

## Tests
Each criterion has its own test with a temporary project.
