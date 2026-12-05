# Task 014: the project context in the chat

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Give the model its project summary on every turn and show the user which project the chat is working on. Tasks 001 to 013 exist and are merged. This is the gate of phase 2 (docs/ROADMAP.md): the spec refers to real files and existing tests of the repository.

## Scope
- `specdesk/api.py`: the system prompt of every turn is `INTAKE_PROMPT` followed by a blank line and the project summary (`project_summary(project_dir)`), computed at the start of each turn so new files show up; `GET /api/context` returns `{"project": "<folder name>", "test_command": "...|null", "next_number": "NNN"}` (404 without a project folder)
- `specdesk/static/index.html`: a line in the status area with the project name, the test command and the next spec number, loaded from `/api/context`
- `tests/test_api_context.py` (new), `tests/test_page.py` (new tests)
- `README.md`: a short paragraph on project context; `docs/ROADMAP.md`: add a section for phase 2 with the items of tasks 011 to 014 and tick them when done; `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule)

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py`, `specdesk/store.py`, `specdesk/context.py`, `specdesk/spec_check.py`, `specdesk/intake.py`

## Acceptance criteria
1. The system prompt passed to the runner for a turn starts with `INTAKE_PROMPT` and ends with the summary text of the project; without a project folder it is only `INTAKE_PROMPT`.
2. A file created in the project between two turns appears in the summary of the second turn (the summary is not cached).
3. `GET /api/context` returns the three fields; `test_command` is `null` when none was detected; `next_number` equals the summary's `Next number`.
4. The page shows `Project: <name> · tests: <command or none> · next: NNN`, set with `textContent`, and shows nothing (no error) when `/api/context` answers 404.
5. A failing `project_summary` (for example an unreadable folder) does not break the turn: the prompt falls back to `INTAKE_PROMPT` alone.
6. Nothing from the project is assigned with `innerHTML` (the existing whole-file test still passes).

## Tests
Each criterion has its own test; the runner is a fake that records the system prompt it receives.
