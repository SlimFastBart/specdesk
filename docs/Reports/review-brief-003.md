# Review brief for task 003
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 91990d30ec7c984407dbe31a967d9a610a320169 (git diff 91990d30ec7c984407dbe31a967d9a610a320169...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-003.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | scope | docs/Reports/jobbase-003.txt changed outside the spec's scope | new file outside the folders where new files are fine |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 docs/DECISIONS.md            |   8 +++
 docs/Reports/003.md          |  29 +++++++++
 docs/Reports/jobbase-003.txt |   1 +
 specdesk/store.py            | 137 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_store.py          | 128 ++++++++++++++++++++++++++++++++++++++++
 5 files changed, 303 insertions(+)
```

## Spec
```
# Task 003: conversations in SQLite

Status: todo   Model: sonnet   Turns: 50

## Goal
Keep conversations, messages and usage snapshots in a SQLite file. Tasks 001 and 002 exist and are merged.

## Scope
- `specdesk/store.py` (new): `class Store` with `Store(path: str | Path)` (use `":memory:"` in tests), and the methods
  `create_conversation(title: str = "") -> int`, `add_message(conversation_id: int, role: str, text: str) -> int`,
  `messages(conversation_id: int) -> list[Message]`, `set_session(conversation_id: int, session_id: str) -> None`,
  `session(conversation_id: int) -> str | None`, `conversations() -> list[ConversationInfo]`,
  `record_usage(five_hour: float | None, seven_day: float | None, resets_at: int | None, cost_usd: float) -> None`,
  `latest_usage() -> UsageInfo | None`, `total_cost() -> float`;
  frozen dataclasses `Message(id, role, text, created)`, `ConversationInfo(id, title, created, messages)`, `UsageInfo(five_hour, seven_day, resets_at, recorded)`
- `tests/test_store.py` (new)
- `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py` and their tests

## Acceptance criteria
1. The schema is created when the store is opened and opening an existing file keeps its data (a test reopens a file in `tmp_path`).
2. `create_conversation` returns increasing ids; `messages` returns that conversation's messages in insertion order; the role must be `user` or `assistant`, otherwise `ValueError`.
3. `add_message` to a conversation that does not exist raises `KeyError`.
4. `set_session` / `session`: `None` until set; setting again replaces it.
5. `conversations()` lists newest first with their message count; an empty title is shown as `Conversation <id>`.
6. `record_usage` appends a row with a UTC ISO timestamp; `latest_usage()` returns the newest one, or `None` when there is none; `total_cost()` sums every recorded `cost_usd` (0.0 when none).
7. A `Store` can be used from several threads (a test calls it from two) without "SQLite objects created in a thread" errors.
8. `close()` closes the connection; using the store afterwards raises.

## Tests
Each criterion has its own test in `tests/test_store.py`.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | Schema created on open; reopening a file keeps its data | `test_reopening_a_file_keeps_its_data` |
| 2 | Increasing ids, messages in insertion order, role must be `user` or `assistant` | `test_ids_increase_and_messages_keep_insertion_order` |
| 3 | `add_message` to a missing conversation raises `KeyError` | `test_add_message_to_missing_conversation_raises_key_error` |
| 4 | Session is `None` until set; setting again replaces it | `test_session_is_none_until_set_and_can_be_replaced` |
| 5 | `conversations()` newest first with message count; empty title shown as `Conversation <id>` | `test_conversations_newest_first_with_counts_and_default_title` |
| 6 | `record_usage` appends with a UTC ISO timestamp; `latest_usage()` newest or `None`; `total_cost()` sums (0.0 when none) | `test_usage_rows_latest_and_total_cost` |
| 7 | Usable from several threads | `test_store_works_from_several_threads` |
| 8 | After `close()`, using the store raises | `test_using_a_closed_store_raises` |

## Changed files
- `specdesk/store.py` (new)
- `tests/test_store.py` (new)
- `docs/DECISIONS.md` (entry 6 appended)
- `Docs/Reports/003.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 25 passed in 4.91s, on Windows.
Before `specdesk/store.py` existed, the same command failed at collection with `ModuleNotFoundError: No module named 'specdesk.store'`.

## Left to do
Nothing for this task. Notes for later tasks:
- Behaviour the specification does not cover: `set_session` on an unknown conversation raises `KeyError`; `messages` and `session` return an empty list and `None`.
- A closed store raises `sqlite3.ProgrammingError`.
- The database has no schema version, so a later table change needs its own migration.

```
