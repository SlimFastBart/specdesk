# Review brief for task 001
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 400cf6130db7abec462a776df3762828074fbc97 (git diff 400cf6130db7abec462a776df3762828074fbc97...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-001.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | scope | docs/Reports/jobbase-001.txt changed outside the spec's scope | new file outside the folders where new files are fine |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 docs/DECISIONS.md            |  5 +++
 docs/Reports/001.md          | 23 ++++++++++++
 docs/Reports/jobbase-001.txt |  1 +
 specdesk/stream.py           | 73 +++++++++++++++++++++++++++++++++++++
 tests/test_stream.py         | 85 ++++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 187 insertions(+)
```

## Spec
```
# Task 001: parse the claude stream

Status: todo   Model: sonnet   Turns: 50

## Goal
`claude -p --output-format stream-json --verbose --include-partial-messages` prints one JSON object per line. Turn those lines into
small typed events the rest of specdesk can use. This is the first step of specdesk (see `docs/SPIKE-claude-p.md`).

## Scope
- `specdesk/stream.py` (new): frozen dataclass `StreamEvent(kind: str, text: str = "", session_id: str = "", cost_usd: float = 0.0, five_hour: float | None = None, seven_day: float | None = None, resets_at: int | None = None, is_error: bool = False)`
  and `parse_line(line: str) -> StreamEvent | None`
- `tests/test_stream.py` (new)
- `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule); no other change to existing docs

## Do not touch
- everything else

## Line formats (taken from the real tool)
- Start: `{"type":"system","subtype":"init","session_id":"abc","cwd":"..."}`
- Text: `{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"Cztery"}},"session_id":"abc"}`
- Usage: `{"type":"rate_limit_event","rate_limit_info":{"status":"allowed","unifiedWindows":{"five_hour":{"utilization":0.34,"resetsAt":1796473800,"status":"allowed"},"seven_day":{"utilization":0.14,"resetsAt":1796979600,"status":"allowed"}}}}`
- End: `{"type":"result","subtype":"success","is_error":false,"result":"Cztery","session_id":"abc","total_cost_usd":0.069}`
- Everything else (hook lines, `assistant`, `message_start`, `content_block_stop`, tool use) is noise.

## Acceptance criteria
1. A `system`/`init` line gives `kind == "session"` with its `session_id`.
2. A `text_delta` gives `kind == "text"` with the delta's `text` (also when the text is empty or contains non-ASCII characters).
3. A `rate_limit_event` gives `kind == "usage"` with `five_hour` and `seven_day` taken from `unifiedWindows.*.utilization` and `resets_at` from the five-hour window's `resetsAt`; a missing window leaves its field `None`.
4. A `result` line gives `kind == "result"` with `session_id`, `cost_usd` from `total_cost_usd` (0.0 when absent), `is_error`, and `text` from `result` (empty when absent).
5. Any other valid JSON object, a blank line, a line that is not valid JSON and a JSON value that is not an object all give `None` (never an exception).
6. Fields of the wrong type (a text that is not a string, a utilization that is not a number) are treated as absent, not as errors.

## Tests
Each criterion has its own test in `tests/test_stream.py`, using the line formats above.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `system`/`init` gives a `session` event with its `session_id` | `test_init_line_gives_session` |
| 2 | `text_delta` gives a `text` event, also for empty and non-ASCII text | `test_text_delta_gives_text` |
| 3 | `rate_limit_event` gives a `usage` event; a missing window leaves its field `None` | `test_rate_limit_event_gives_usage` |
| 4 | `result` gives a `result` event with defaults for absent cost and text | `test_result_line_gives_result` |
| 5 | Other objects, blank, invalid JSON and non-objects give `None` without an exception | `test_noise_and_invalid_lines_give_none` |
| 6 | Fields of the wrong type are treated as absent | `test_wrong_types_are_treated_as_absent` |

## Changed files
- `specdesk/stream.py` (new): `StreamEvent` and `parse_line`
- `tests/test_stream.py` (new): one test per criterion
- `docs/DECISIONS.md`: appended decision 4 (the parser is lenient)
- `docs/Reports/001.md`: this report

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 7 passed. Before `specdesk/stream.py` existed, the run failed at collection with `ModuleNotFoundError: No module named 'specdesk.stream'`.

## Left to do
Nothing for this task.

```
