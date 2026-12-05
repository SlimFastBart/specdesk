# Review brief for task 007
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 41c364829f8640983f34fb838fbac6b580d53681 (git diff 41c364829f8640983f34fb838fbac6b580d53681...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-007.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/007.md          |  31 +++++++++
 Docs/Reports/jobbase-007.txt |   1 +
 docs/DECISIONS.md            |   8 +++
 specdesk/spec_check.py       | 153 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_spec_check.py     | 133 +++++++++++++++++++++++++++++++++++++
 5 files changed, 326 insertions(+)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | The specs in `Docs/Tasks/`, read from disk, give no problems | `test_the_repository_specs_have_no_problems` |
| 2 | Each rule broken alone gives exactly its code, once | `test_one_broken_rule_gives_exactly_its_code` (allowed values and quoted code: `test_allowed_variants_give_no_problems`) |
| 3 | Header fields may be spaced differently | `test_header_spacing_does_not_matter` |
| 4 | `check_spec("")` returns the `title` problem without raising; problems come in rule order | `test_empty_text_and_rule_order` |
| 5 | Messages name what is wrong so a user can act | `test_messages_say_what_to_fix` |

## Changed files
- `specdesk/spec_check.py` (new)
- `tests/test_spec_check.py` (new)
- `docs/DECISIONS.md` (entry 10 appended)
- `Docs/Reports/007.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 91 passed, 2 warnings (deprecation notices from FastAPI and Starlette), on Windows.
Before `specdesk/spec_check.py` existed, the run failed at collection with `ModuleNotFoundError`.

## Left to do
Nothing for this task.

Choices where the specification is silent (see decision 10):
- Quoted code is not judged. Without this, criterion 1 fails: the repository's specs quote `<title>`, `TODO` and the vague words in backticks. A placeholder left inside backticks is therefore not caught.
- An HTML tag such as `<br>` outside backticks counts as a placeholder.
- `check_spec("")` returns `title` first, followed by `header`, `turns`, `model` and the five `section` problems.
- `placeholder` is reported once, listing every placeholder found.

Noticed, not changed: git tracks the docs under two spellings (`docs/` and `Docs/`). On a case-sensitive file system the fixture test would read only the specs under `Docs/Tasks/`.

```
