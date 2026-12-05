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
