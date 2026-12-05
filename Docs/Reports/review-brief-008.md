# Review brief for task 008
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: b2c9b913ce9d183aac1c06ea56bc87097a0febbb (git diff b2c9b913ce9d183aac1c06ea56bc87097a0febbb...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-008.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/008.md          |  36 ++++++++++++
 Docs/Reports/jobbase-008.txt |   1 +
 docs/DECISIONS.md            |   9 +++
 specdesk/handling.py         |  48 ++++++++++++++++
 specdesk/store.py            |  56 ++++++++++++++++++-
 tests/test_drafts.py         |  57 +++++++++++++++++++
 tests/test_handling.py       | 127 +++++++++++++++++++++++++++++++++++++++++++
 7 files changed, 333 insertions(+), 1 deletion(-)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | The `drafts` table is created, also in existing files; `save_draft` returns increasing ids and stores the problems; `draft` returns the newest or `None` | `test_drafts_are_created_in_old_files_and_the_newest_is_returned` |
| 2 | `set_draft_status` accepts only the three statuses; an unknown id raises `KeyError` | `test_set_draft_status_checks_the_status_and_the_id` |
| 3 | A questions reply returns the items and saves nothing | `test_questions_are_returned_and_nothing_is_saved` |
| 4 | A spec without problems is saved as `draft` and returned with no problems | `test_a_clean_spec_is_saved_as_a_draft` |
| 5 | A flawed spec calls `repair` once with every message; the repaired spec is saved and returned, with its remaining problems if any | `test_a_flawed_spec_is_repaired_once` |
| 6 | When `repair` raises, the original draft is saved and returned | `test_a_failing_repair_keeps_the_original_draft` |
| 7 | A chat reply returns `chat` and saves nothing | `test_chat_is_returned_and_nothing_is_saved` |
| 8 | A new spec reply creates a new draft and keeps the approved one | `test_a_new_spec_keeps_the_approved_draft` |

## Changed files
- `specdesk/store.py` (`drafts` table, `Draft`, `save_draft`, `draft`, `set_draft_status`)
- `specdesk/handling.py` (new)
- `tests/test_drafts.py` (new)
- `tests/test_handling.py` (new)
- `docs/DECISIONS.md` (entry 11 appended)
- `Docs/Reports/008.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 102 passed, 2 warnings (deprecation notices from FastAPI and Starlette), on Windows.
Before `specdesk/handling.py` existed, the run failed at collection of `tests/test_handling.py` with `ModuleNotFoundError`.
That interrupted run did not execute `tests/test_drafts.py`, so its tests were not seen failing on their own.

## Left to do
Nothing for this task.

Choices where the specification is silent (see decision 11):
- A repair answer without a spec (chat or questions) is treated like a failed repair: the original draft is saved
  (`test_a_repair_without_a_spec_keeps_the_original_draft`).
- An error raised by `repair` is logged.
- `save_draft` for an unknown conversation raises `KeyError`, like `add_message`.
- A chat outcome has an empty `markdown`; the caller already has the text.

```
