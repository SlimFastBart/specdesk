Review: PASS

Task 007 meets its five criteria and stays within scope, based on reading the diff and code. As the brief requires, I ran no tests or build, so the report's "91 passed" and the earlier `ModuleNotFoundError` run are unverified.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | Met | `test_the_repository_specs_have_no_problems` reads `Docs/Tasks/*.md` from disk and asserts the list is not empty. The title and header lines I searched in the specs fit the rules. |
| 2 | Met | `test_one_broken_rule_gives_exactly_its_code` covers all eight codes and compares the whole code list, so each expected code must appear exactly once and alone. |
| 3 | Met | `test_header_spacing_does_not_matter` covers single spaces, extra spaces, tabs and no space after a colon. |
| 4 | Met | `check_spec("")` returns `title` first, followed by the other missing-item problems. `test_empty_text_and_rule_order` also checks the order across all rules. I found no input that raises. |
| 5 | Met | `test_messages_say_what_to_fix` asserts the exact message text for every code. |

## Scope and project rules
- The diff adds `specdesk/spec_check.py` and `tests/test_spec_check.py`, appends decision 10 to `docs/DECISIONS.md`, and adds the report and job-base files. Other modules and existing tests are unchanged.
- The design choices are recorded in decision 10. The new code calls no model or API.

## Non-blocking findings
1. **Inline code that wraps across lines is misread by `placeholder`** (`specdesk/spec_check.py`, `_check_placeholders`). It strips inline code one line at a time, while `_check_vague` works on the joined criterion text.
   - A `<name>` inside a code span that wraps onto a second line is flagged, although decision 10 says inline code is ignored.
   - On a line such as ``bar` use `<title>` here``, where the first backtick closes a span from the line above, the backticks pair wrongly. The quoted `<title>` is then flagged.
2. **Some template placeholders pass** (`_PLACEHOLDER`). Only letters, digits, `_`, space, `.` and `-` are allowed inside the brackets, so `<path/to/file>`, `<id|name>` and `<owner's name>` are not reported. Decision 10 says "angle brackets around words" but does not name these cases.
3. **An unknown header field is read as part of the previous value** (`_FIELD`). `Status: todo   Priority: high` gives "Status must be todo, found 'todo   Priority: high'". The spec does not define other fields.

## Notes
- The audit's soft finding (no `Stats:` line) does not affect the result. The same finding text appears in reports 001 to 006.
- The report correctly notes that git tracks the docs under both `docs/` and `Docs/`. On a case-sensitive file system, the fixture test would not read the specs for tasks 001 to 005, which are tracked under `docs/Tasks/`.
