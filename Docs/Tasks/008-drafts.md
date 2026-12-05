# Task 008: drafts and repair

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Keep the spec draft of a conversation and handle one finished model answer: parse it, check it, and ask the model to repair a flawed spec once. Tasks 001 to 007 exist and are merged.

## Scope
- `specdesk/store.py`: a `drafts` table and the methods `save_draft(conversation_id: int, markdown: str, problems: Sequence[str]) -> int`, `draft(conversation_id: int) -> Draft | None` (the newest), `set_draft_status(draft_id: int, status: str, path: str | None = None) -> None`; frozen dataclass `Draft(id, markdown, problems, status, path, created)` with `status` one of `draft`, `approved`, `rejected`
- `specdesk/handling.py` (new): `handle_reply(text: str, *, conversation_id: int, store: Store, repair: Callable[[str], str]) -> Outcome` where `Outcome` is a frozen dataclass with `kind` (`questions`, `spec`, `chat`), `items: tuple[str, ...]`, `markdown: str`, `problems: tuple[str, ...]`; `repair(problem_text)` asks the model for a fixed answer and returns its text
- `tests/test_drafts.py`, `tests/test_handling.py` (new)
- `docs/DECISIONS.md`: append an entry for the repair rule (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py`, `specdesk/intake.py`, `specdesk/spec_check.py` and their tests

## Acceptance criteria
1. The `drafts` table is created with the schema (existing database files without it get it when opened); `save_draft` returns increasing ids and stores the problems; `draft` returns the newest draft of the conversation or `None`.
2. `set_draft_status` accepts only the three statuses (`ValueError` otherwise) and an unknown draft id raises `KeyError`.
3. `handle_reply` of a questions reply returns `kind == "questions"` with the items and saves nothing.
4. A spec reply without problems is saved as a draft with status `draft` and returned as `kind == "spec"` with an empty problems tuple.
5. A spec reply with problems calls `repair` once with a text that lists every problem message; if the repaired answer is a spec without problems it is saved and returned; if it still has problems it is saved with those problems and returned (no second repair).
6. When `repair` raises, the original draft is saved with its problems and returned; the exception does not escape.
7. A chat reply returns `kind == "chat"` and saves nothing.
8. A conversation that already has an approved draft: a new spec reply creates a new draft (the approved one is kept).

## Tests
Each criterion has its own test; `repair` is a plain function in the test.
