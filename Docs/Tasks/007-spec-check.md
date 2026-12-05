# Task 007: check a spec before it is queued

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
The coding agent (spec-forge) needs a well-formed spec; check a draft before the user sees it. Tasks 001 to 006 exist and are merged. The rules below mirror what spec-forge reads from a spec header and what its reviewer expects.

## Scope
- `specdesk/spec_check.py` (new): frozen dataclass `Problem(code: str, message: str)` and `check_spec(markdown: str) -> list[Problem]`
- `tests/test_spec_check.py` (new)
- `docs/DECISIONS.md`: append an entry when the task makes a design decision; no other change to existing docs

## Do not touch
- the other modules of `specdesk/` and the existing tests

## Rules (each has a problem code)
- `title`: the first non-empty line is `# Task NNN: <title>` where NNN is three digits.
- `header`: a line starting with `Status:` exists within the first 8 lines and contains `todo` as the status.
- `turns`: the header has `Turns: N` with N between 20 and 150 (missing is also a problem).
- `model`: the header has `Model: sonnet`, `opus` or `haiku`.
- `section`: each of the sections `Goal`, `Scope`, `Do not touch`, `Acceptance criteria`, `Tests` exists as a `## ` heading (case-insensitive), and has a non-empty body; one problem per missing or empty section.
- `criteria`: `Acceptance criteria` holds at least two numbered items (`1.`, `2.` ...), numbered without gaps from 1.
- `vague`: a criterion that contains one of the words `etc`, `and so on`, `appropriate`, `properly`, `as needed` or `should work` is flagged once per criterion.
- `placeholder`: the text contains `TODO`, `TBD` or `<...>` placeholders such as `<title>`.

## Acceptance criteria
1. A spec in the spec-forge format (use the spec files in `Docs/Tasks/` of this repository as fixtures, read from disk in the test) gives no problems.
2. Each rule above has a test where only that rule is broken and exactly that code (once) comes back.
3. A header written with a different amount of spaces between fields is accepted.
4. `check_spec("")` returns the `title` problem and never raises; problems come back in rule order.
5. The messages name what is wrong in words a user can act on (for example "Turns must be between 20 and 150, found 500").

## Tests
Each criterion has its own test in `tests/test_spec_check.py`.
