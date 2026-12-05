# Task 009: intake in the API

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Make the chat behave as an intake desk: the model gets the protocol, questions and spec drafts reach the browser as events, and an approved draft is written to the target project. Tasks 001 to 008 exist and are merged.

## Scope
- `specdesk/runner.py`: `run_turn` and `build_argv` get an optional `system_prompt: str | None = None`; when given, `--append-system-prompt <text>` is added to the arguments (before `--resume`)
- `specdesk/api.py`: `create_app(store, run_turn, project_dir: Path | None = None)`; the turn runner type gets a third argument `system_prompt: str | None`; the intake logic below
- `specdesk/__main__.py`: option `--project DIR` (default the current directory) passed as `project_dir`, and the real runner gets `INTAKE_PROMPT` from `specdesk.intake`
- `tests/test_api_intake.py` (new), small updates to `tests/test_runner.py`, `tests/test_api.py`, `tests/test_main.py` where signatures changed
- `docs/DECISIONS.md`: append an entry for the approval rule (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/store.py`, `specdesk/intake.py`, `specdesk/spec_check.py`, `specdesk/handling.py`

## Acceptance criteria
1. Every turn passes `INTAKE_PROMPT` as the system prompt to the runner (the runner adds `--append-system-prompt` with it; a runner test checks the argument order: base, `-p`, stream flags, system prompt, then `--resume`).
2. After the model's answer ends, `handle_reply` (task 008) runs on the full text; the repair callback runs one more turn of the same conversation with the problem text and returns its full text (without streaming it to the client).
3. A `questions` outcome is sent as `event: questions` with `data: {"items": [...]}` before `event: done`; a `spec` outcome as `event: spec` with `data: {"markdown": "...", "problems": [...], "draft_id": N}`; a chat outcome sends nothing extra.
4. The stored assistant message is still the full text of the answer the client saw.
5. `GET /api/conversations/{id}/draft` returns the newest draft (`id`, `markdown`, `problems`, `status`, `path`) or 404 when there is none.
6. `POST /api/conversations/{id}/draft/approve` with body `{"draft_id": N}` writes the draft to `<project_dir>/Docs/Tasks/NNN-<slug>.md` where NNN is the next free three-digit number (highest existing number among the files there plus one, starting at 001) and the slug comes from the title line (lower case, words joined by `-`, at most 40 characters); the number in the title line `# Task NNN:` is rewritten to that number; the status becomes `approved` with the path stored; the response is `{"path": "...", "number": "NNN"}`.
7. Approving a draft with problems returns 409 and writes nothing; approving a draft that is not the newest, is already approved, or does not belong to that conversation returns 409/404 and writes nothing; an existing file is never overwritten.
8. `POST /api/conversations/{id}/draft/reject` marks the newest draft `rejected`.
9. Without `project_dir` the approve endpoint returns 409 with a clear message.

## Tests
Each criterion has its own test in `tests/test_api_intake.py`, using a fake runner and `tmp_path` as the project.
