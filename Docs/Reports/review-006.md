Review: PASS

# Review of task 006: the intake protocol

All six acceptance criteria are met by the code in `specdesk/intake.py`, and each has its own test in `tests/test_intake.py`. This is from reading the diff: I did not run the tests, so the report's "50 passed" and its earlier failing run are unverified.

## Criteria
| N | Result | Notes |
|---|---|---|
| 1 | met | Numbers and dots are removed, items are stripped, blank lines are skipped, and only the first three are kept. |
| 2 | met | The spec text is stripped and surrounding text is ignored. See finding 1 for a tag mentioned earlier in that text. |
| 3 | met | A complete spec wins over questions. Empty or unclosed blocks give `Chat`, with outer whitespace stripped (disclosed in the report). |
| 4 | met | Ordinary text gives stripped `Chat`. See finding 1 for text that mentions both tags. |
| 5 | met | Fenced blocks are masked, including tilde, longer and unclosed fences. A real block after a fenced example is still read. |
| 6 | met | `INTAKE_PROMPT` states all the required points, and the test checks them by key words, including the exact header line. |

## Scope and project rules
- The only new file in `specdesk/` is `intake.py`, and no existing tests changed.
- `docs/DECISIONS.md` only gains entry 9, with context, decision and consequence.
- The new code and tests make no model or API call.

## Findings (none blocking)
1. **An opening tag mentioned in prose is read as a real block** (`specdesk/intake.py:74`, `_block`). I traced these through the code:
   - `Put it between <spec> and </spec> tags.`, with or without backticks around the tags, returns a `SpecDraft` holding only the words or backticks between them, although the user is only being talked to.
   - ``I'll use the `<spec>` tag.`` followed by a real `<spec>…</spec>` block returns a draft that starts with the rest of that sentence and includes the second `<spec>`.

   The written criteria only exempt code fences, so this does not fail the task. The report and decision 9 disclose the matching problem with `</spec>`, but not this one. A likely fix is to accept tags only when they stand on their own line. That would also cover the disclosed cut-off for inline `</spec>`, but it would reject one-line blocks such as `<spec>body</spec>`, which the current tests use. It is worth deciding before the parser is connected to real model output.

2. **A wrapped question loses its second line** (`specdesk/intake.py:89`). This is disclosed in the report and in decision 9. The prompt does not ask for one line per question; adding that to `INTAKE_PROMPT` in a later task would reduce the risk.

## Report
- The audit's soft finding is correct: the report has no `Stats:` line. It does not affect the code.
- The report says the prompt has not been tried on a real model. The key-word test cannot show how a model behaves with it.
