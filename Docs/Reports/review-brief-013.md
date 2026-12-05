# Review brief for task 013
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 54e631d814453fdf67501088d58331460b59b07f (git diff 54e631d814453fdf67501088d58331460b59b07f...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-013.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/013.md          | 42 +++++++++++++++++++++++
 Docs/Reports/jobbase-013.txt |  1 +
 docs/DECISIONS.md            | 11 ++++++
 specdesk/api.py              |  8 +++--
 specdesk/handling.py         | 18 +++++++---
 specdesk/spec_check.py       | 39 +++++++++++++++++++--
 tests/test_api_intake.py     | 16 ++++++++-
 tests/test_handling.py       | 19 +++++++++++
 tests/test_spec_check.py     | 80 ++++++++++++++++++++++++++++++++++++++++++++
 9 files changed, 223 insertions(+), 11 deletions(-)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | Existing paths give no `missing-path` problem | `test_existing_paths_give_no_problem` |
| 2 | A missing path gives exactly one problem naming it, also when it appears twice | `test_a_missing_path_is_reported_once`, `test_each_missing_path_is_its_own_problem` |
| 3 | A path marked `(new)` is never a problem | `test_a_new_path_is_never_a_problem`, `test_new_marks_only_the_reference_before_it` |
| 4 | Globs and code spans that are not paths are skipped | `test_globs_and_other_code_spans_are_skipped` |
| 5 | A path that leaves the project is a `missing-path` problem saying it is outside | `test_a_path_outside_the_project_is_a_problem` |
| 6 | Other sections are not checked | `test_other_sections_are_not_checked` |
| 7 | Without a folder `check_spec` behaves as before | `test_without_a_folder_paths_are_not_checked`; the earlier tests in `tests/test_spec_check.py` are unchanged and pass |
| 8 | The repair text lists the missing paths; in the API the draft carries the problems and approval gives 409 | `test_the_repair_is_told_the_missing_paths`, `test_a_draft_with_missing_paths_cannot_be_approved` |

## Changed files
- `specdesk/spec_check.py`
- `specdesk/handling.py`
- `specdesk/api.py`
- `tests/test_spec_check.py`
- `tests/test_handling.py`
- `tests/test_api_intake.py`
- `docs/DECISIONS.md` (entry 16)
- `Docs/Reports/013.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 169 passed, 2 deprecation warnings from FastAPI and Starlette.
The new tests were run before the implementation and failed.

One existing test input changed: in `tests/test_api_intake.py` the sample spec now says `greet.py` (new), because its
temporary project has no such file.

## How the rule was read
- `(new)` applies to the one reference it follows (spaces in between are allowed). If a path is marked `(new)` once and
  mentioned again without the mark, the second mention is reported. If criterion 3 means the mark should cover every
  mention, this needs a small change.

## What is left to do
Nothing for this task. Possible follow-ups:
- The intake prompt (`specdesk/intake.py`, not to be touched here) does not mention `(new)`. A model that leaves it out
  learns it from the problem text, which costs a repair turn.
- Following the rule as written, URLs, routes such as `/api/usage` and dotted names such as `store.draft` in `Scope` or
  `Do not touch` count as paths and block approval.

```
