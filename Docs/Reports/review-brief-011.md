# Review brief for task 011
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 9e88b1d84020e8a6bf1fb5c68dac297979569d50 (git diff 9e88b1d84020e8a6bf1fb5c68dac297979569d50...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-011.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/011.md          |  31 ++++++++
 Docs/Reports/jobbase-011.txt |   1 +
 docs/DECISIONS.md            |  12 +++
 specdesk/context.py          | 124 ++++++++++++++++++++++++++++++
 tests/test_context.py        | 174 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 342 insertions(+)
```

## Spec
```
# Task 011: a short summary of the target project

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Phase 2 of specdesk: the intake model should know the project it writes specs for. This task builds a bounded text summary of a project folder (layout, test command, existing specs, project rules). Phases 0 and 1 (tasks 001 to 010) exist and are merged.

## Scope
- `specdesk/context.py` (new): `project_summary(project_dir: Path, *, max_chars: int = 6000) -> str` and `detect_test_command(project_dir: Path) -> str | None`
- `tests/test_context.py` (new)
- `docs/DECISIONS.md`: append an entry for the summary rules (project rule); no other change to existing docs

## Do not touch
- everything else in `specdesk/` and the existing tests

## Acceptance criteria
1. The summary starts with the line `Project: <folder name>` and has the sections `Layout`, `Test command`, `Specs` and `Rules`, each as a line `## <name>`, in that order; a section with nothing to say holds the word `none`.
2. `Layout` lists files and folders as an indented tree, folders first, then files, both sorted by name, down to depth 3; these names are skipped everywhere: `.git`, `.venv`, `venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `dist`, `build`, `.spec-forge`; a folder with more than 20 entries shows the first 20 and a line `... N more`.
3. `detect_test_command` returns `uv run pytest` when `pyproject.toml` mentions `pytest` (in any section) , `npm test` when `package.json` has a `scripts.test`, `make test` when a `Makefile` has a `test:` target, in this order of preference; otherwise `None`. `Test command` shows the result or `none`.
4. `Specs` lists the file names in `Docs/Tasks` (sorted, at most 30, then `... N more`) and the next free number as `Next number: NNN` (highest three-digit prefix plus one; `001` when there are none).
5. `Rules` shows the first 40 lines of `CLAUDE.md` when it exists, otherwise `none`.
6. The whole text never exceeds `max_chars`: when it would, the `Layout` section is cut first (ending with a line `... truncated`), then `Rules`; the other sections always stay whole.
7. A folder that does not exist raises `FileNotFoundError`; unreadable files are skipped, not fatal; the output is the same for the same folder (no timestamps, stable order).

## Tests
Each criterion has its own test in `tests/test_context.py`, using `tmp_path` folders built in the test.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `Project: <folder name>` first, then `Layout`, `Test command`, `Specs`, `Rules`; empty sections say `none` | `test_summary_has_the_project_line_and_the_sections_in_order` |
| 2 | Layout is an indented tree, folders first, sorted, depth 3, skipped names, 20 entries per folder | `test_layout_is_a_sorted_tree_with_skips_and_limits` |
| 3 | Test command detection in order of preference, else `None`; the section shows it or `none` | `test_the_test_command_is_detected_in_order_of_preference`, `test_an_odd_package_json_gives_no_test_command` |
| 4 | Specs lists `Docs/Tasks` (at most 30) and the next number | `test_specs_are_listed_with_the_next_number` |
| 5 | Rules shows the first 40 lines of `CLAUDE.md`, else `none` | `test_rules_are_the_first_40_lines_of_claude_md` |
| 6 | Never longer than `max_chars`; Layout is cut first, then Rules | `test_the_limit_cuts_layout_first_and_then_rules`, `test_the_default_limit_is_6000_characters` |
| 7 | Missing folder raises `FileNotFoundError`; unreadable files are skipped; stable output | `test_missing_folders_fail_unreadable_files_do_not_and_output_is_stable` |

## Changed files
- `specdesk/context.py` (new)
- `tests/test_context.py` (new)
- `docs/DECISIONS.md` (entry 14 appended)
- `Docs/Reports/011.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 136 passed, 2 warnings (deprecation notices from FastAPI and
Starlette). Before `specdesk/context.py` existed, the same command stopped at collecting `tests/test_context.py`
(`ModuleNotFoundError`). Unreadable files and folders are simulated by replacing the read and list calls.

## Left to do
Nothing for this task. Choices made where the specification is silent or strict reading differs (see decision 14):
- When the parts that must stay whole do not fit into `max_chars`, `project_summary` raises `ValueError`.
- The next number counts only names starting with at least three digits and a hyphen, as approval does; a file such as
  `007.md` is listed but not counted.
- Any mention of `pytest` in `pyproject.toml`, a comment too, gives `uv run pytest`.
- Only `project_summary` raises for a missing folder; `detect_test_command` returns `None` for it.

```
