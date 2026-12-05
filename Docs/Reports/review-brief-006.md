# Review brief for task 006
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 1e948ec8b55df9256b9ac4df6ae48d2b68b29a8e (git diff 1e948ec8b55df9256b9ac4df6ae48d2b68b29a8e...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-006.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/006.md          | 30 +++++++++++++++
 Docs/Reports/jobbase-006.txt |  1 +
 docs/DECISIONS.md            |  8 ++++
 specdesk/intake.py           | 92 ++++++++++++++++++++++++++++++++++++++++++++
 tests/test_intake.py         | 63 ++++++++++++++++++++++++++++++
 5 files changed, 194 insertions(+)
```

## Spec
```
# Task 006: the intake protocol

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Phase 1 of specdesk: turn one sentence into a spec for the coding agent. This task defines how the model must answer
(questions, a spec, or plain talk) and reads such answers. Phase 0 (tasks 001 to 005) exists and is merged.

## Scope
- `specdesk/intake.py` (new): `INTAKE_PROMPT: str`; frozen dataclasses `Questions(items: tuple[str, ...])`, `SpecDraft(markdown: str)`, `Chat(text: str)`;
  `parse_reply(text: str) -> Questions | SpecDraft | Chat`
- `tests/test_intake.py` (new)
- `docs/DECISIONS.md`: append an entry for the protocol (project rule); no other change to existing docs

## Do not touch
- everything in `specdesk/` except the new file, and the existing tests

## The protocol
The model answers with exactly one of:
- `<questions>` followed by numbered lines (`1. ...`) and `</questions>`: clarifying questions, at most three, only when the request is too vague to write testable criteria;
- `<spec>` followed by the whole spec in Markdown and `</spec>`;
- plain text, when the user is only talking.

## Acceptance criteria
1. `parse_reply` returns `Questions` with the numbered lines (number and dot removed, whitespace stripped, blank lines skipped) when the reply holds a `<questions>` block; more than three lines keep only the first three.
2. It returns `SpecDraft` with the text between `<spec>` and `</spec>`, stripped, when the reply holds a spec block; text before or after the block is ignored.
3. A reply with both blocks returns the spec; a reply with an empty or unclosed block returns `Chat` with the whole reply.
4. Anything else returns `Chat(text)` with the reply stripped.
5. A `<spec>` inside a Markdown code fence of an explanation (a reply that shows the tags as an example) is still read as a spec only when the block is not inside a fence; a block inside a fence returns `Chat`.
6. `INTAKE_PROMPT` tells the model: the protocol above (the three answer forms and the limit of three questions); to ask only when needed and never twice in a row about the same thing; the spec format (title line `# Task NNN: <title>`, a header line `Status: todo   Depends on: none   Model: sonnet   Turns: 60`, and the sections Goal, Scope, Do not touch, Acceptance criteria (numbered, each checkable by a test), Tests); that the spec is written in English whatever language the user writes in, while questions use the user's language. A test checks each of these by looking for key words in the prompt.

## Tests
Each criterion has its own test in `tests/test_intake.py`.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | A `<questions>` block gives `Questions` from its numbered lines, at most three | `test_questions_are_the_numbered_lines_and_at_most_three` |
| 2 | A spec block gives `SpecDraft` with the stripped text; text around it is ignored | `test_spec_is_the_stripped_text_between_the_tags` |
| 3 | With both blocks the spec wins; an empty or unclosed block gives `Chat` | `test_spec_wins_and_an_empty_or_unclosed_block_is_chat` |
| 4 | Anything else gives `Chat` with the reply stripped | `test_anything_else_is_stripped_chat` |
| 5 | A block inside a code fence gives `Chat`; a block outside a fence is read | `test_a_block_inside_a_code_fence_is_chat` |
| 6 | `INTAKE_PROMPT` states the protocol, when to ask, the spec format and the languages | `test_prompt_describes_the_protocol_and_the_spec_format` (key words) |

## Changed files
- `specdesk/intake.py` (new)
- `tests/test_intake.py` (new)
- `docs/DECISIONS.md` (entry 9 appended)
- `docs/Reports/006.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 50 passed, 2 warnings (deprecation notices from FastAPI), on Windows.
Before `specdesk/intake.py` existed, the run failed at collection with `ModuleNotFoundError`.

## Left to do
Nothing for this task. The prompt has not been tried on a real model; its test only looks for key words.

Choices where the specification is silent (`<spec>` and `<questions>` handling):
- A spec that names `</spec>` outside a code fence, even in inline code, is cut off there.
- "`Chat` with the whole reply" is read as the whole reply with outer whitespace stripped, as in criterion 4.
- An empty or unclosed spec block next to complete questions gives the questions.
- In a questions block, lines without a number are ignored, so the second line of a long question is lost.

```
