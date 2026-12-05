# Task 013: a spec may only name files that exist

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
A spec that names a file the project does not have sends the coding agent in the wrong direction; catch it before the user sees the draft. Tasks 001 to 012 exist and are merged.

## Scope
- `specdesk/spec_check.py`: `check_spec(markdown: str, project_dir: Path | None = None)`; a new rule with the code `missing-path` (see below); without `project_dir` the rule is skipped
- `specdesk/handling.py` and `specdesk/api.py`: pass the project folder through, so drafts are checked with it
- `tests/test_spec_check.py`, `tests/test_handling.py`, `tests/test_api_intake.py`: new and updated tests
- `docs/DECISIONS.md`: append an entry for the path rule (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py`, `specdesk/store.py`, `specdesk/context.py`, `specdesk/intake.py`

## The rule
In the `Scope` and `Do not touch` sections, every inline code span (text between single backticks) that looks like a file path is a path reference. It looks like a path when it contains a `/`, or ends with a dot and 1 to 5 letters or digits (`.py`, `.json`), and contains no space. A reference counts as `new` when the text after its closing backtick, up to the next backtick or the end of the line, starts with `(new)`. Each reference that is not `new` must exist under `project_dir` (a file or a folder; a trailing `/` is allowed; a glob with `*` is not checked). One problem per missing path.

## Acceptance criteria
1. A spec whose referenced paths all exist gives no `missing-path` problem.
2. A path that does not exist gives exactly one `missing-path` problem naming the path, even when the same path appears twice.
3. A path marked `(new)` is never a problem, wherever it is.
4. A reference with a glob (`tests/test_*.py`) is skipped; a code span that is not a path (`Status: todo`, a function name, a command with spaces) is skipped.
5. A path that tries to leave the project (`../x`, an absolute path) is a problem with the code `missing-path` and a message saying it is outside the project.
6. Paths in other sections (`Goal`, `Acceptance criteria`, `Tests`) are not checked.
7. `check_spec(markdown)` without a folder behaves exactly as before (existing tests pass unchanged).
8. In the repair flow (task 008) the problem text lists the missing paths, and in the API a draft written against a project with missing paths comes back with those problems and cannot be approved (409), as for any other problem.

## Tests
Each criterion has its own test, with `tmp_path` projects.
