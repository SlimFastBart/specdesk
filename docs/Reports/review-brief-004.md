# Review brief for task 004
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 4fffec51f1633c97ce4438ede1dfecea93406542 (git diff 4fffec51f1633c97ce4438ede1dfecea93406542...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-004.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | scope | docs/Reports/jobbase-004.txt changed outside the spec's scope | new file outside the folders where new files are fine |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 docs/DECISIONS.md            |   9 ++
 docs/Reports/004.md          |  39 ++++++++
 docs/Reports/jobbase-004.txt |   1 +
 specdesk/api.py              | 124 +++++++++++++++++++++++++
 tests/test_api.py            | 212 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 385 insertions(+)
```

## Spec
```
# Task 004: HTTP API with server-sent events

Status: todo   Model: sonnet   Turns: 50

## Goal
Expose the chat over HTTP: create a conversation, send a message and get the answer as a stream. Tasks 001 to 003 exist and are merged.

## Scope
- `specdesk/api.py` (new): `create_app(store: Store, run_turn: TurnRunner) -> FastAPI` where `TurnRunner` is a callable
  `(prompt: str, resume: str | None) -> Iterator[StreamEvent]` (the real one is `specdesk.runner.run_turn` wrapped to that shape)
- `tests/test_api.py` (new), using FastAPI's `TestClient` and a fake runner; never a real model
- `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py`, `specdesk/store.py` and their tests

## Endpoints
- `POST /api/conversations` body `{"title": "..."}` (optional) returns `{"id": N}` with status 201.
- `GET /api/conversations` returns the list; `GET /api/conversations/{id}` returns `{"id", "title", "messages": [...]}`; 404 for an unknown id.
- `POST /api/conversations/{id}/messages` body `{"text": "..."}` answers `text/event-stream`.
- `GET /api/usage` returns `{"five_hour", "seven_day", "resets_at", "total_cost_usd"}` (nulls and 0.0 when nothing is recorded).

## Acceptance criteria
1. Sending a message stores the user message first, calls the runner with the text and the conversation's saved session id (`None` on the first turn), and answers with server-sent events: one `event: text` with `data: {"text": "..."}` per text event, then `event: done` with `data: {"session_id": "...", "cost_usd": 0.0}`.
2. When the stream ends the full assistant text is stored as one `assistant` message, the session id is saved on the conversation, and the second message of a conversation passes that session id to the runner.
3. `usage` events from the runner are recorded with `record_usage` (together with the cost of the `result` event) and also forwarded as `event: usage` with their numbers.
4. A runner that raises `ClaudeError` gives `event: error` with `data: {"message": "..."}` and no assistant message is stored; the user message stays.
5. An empty or whitespace-only `text` gives 422 and nothing is stored; an unknown conversation gives 404.
6. Two conversations do not share a session id.
7. `GET /api/usage` reflects what was recorded, and `total_cost_usd` is the sum over all turns.

## Tests
Each criterion has its own test in `tests/test_api.py`; parse the event stream from the response text.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | User message stored first; runner gets the text and saved session id (`None` first); `text` events, then `done` | `test_message_is_stored_first_and_answered_as_events` |
| 2 | Full assistant text stored as one message; session id saved and passed on the next turn | `test_answer_and_session_are_saved_and_resumed` |
| 3 | `usage` events recorded with the `result` cost and forwarded as `event: usage` | `test_usage_events_are_recorded_with_cost_and_forwarded` |
| 4 | `ClaudeError` gives `event: error`; no assistant message; user message stays | `test_failed_turn_sends_error_and_keeps_only_the_user_message` |
| 5 | Empty or whitespace text gives 422 and stores nothing; unknown conversation gives 404 | `test_blank_text_and_unknown_conversation_are_rejected` |
| 6 | Two conversations do not share a session id | `test_conversations_do_not_share_a_session` |
| 7 | `GET /api/usage` reflects records; `total_cost_usd` sums all turns | `test_usage_endpoint_reflects_records_and_sums_cost` |

Two more tests: `test_conversations_can_be_created_listed_and_read` (the create, list and read endpoints) and
`test_error_result_sends_error_and_keeps_its_cost` (decision 7).

## Changed files
- `specdesk/api.py` (new)
- `tests/test_api.py` (new)
- `docs/DECISIONS.md` (entry 7 appended)
- `docs/Reports/004.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 34 passed, 2 warnings in 5.65s, on Windows.
Both warnings are deprecation notices raised inside FastAPI (opentelemetry, and `httpx` in `TestClient`).
Before `specdesk/api.py` existed, the same command failed at collection with `ModuleNotFoundError: No module named 'specdesk.api'`.

## Behaviour beyond the specification (decision 7)
- A `result` marked `is_error` is answered with `event: error`, like `ClaudeError`; its cost is still counted.
- A turn without text events saves no assistant message.
- A turn with a cost but no usage event repeats the latest known windows in its usage row.

## Left to do
Nothing for this task. Not covered, for later tasks:
- Nothing yet builds the app with the real runner or starts a server; `run_turn` needs the wrapper
  `lambda prompt, resume: run_turn(prompt, resume=resume)`.
- Two messages sent to one conversation at the same time both resume the same session; the one that ends last wins.
- A client that disconnects mid-answer is not tested: when the running `claude` process is stopped is not verified.
- A failure other than `ClaudeError` (for example a database error) ends the stream without an `error` event.

```
