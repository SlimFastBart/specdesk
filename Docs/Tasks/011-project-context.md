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
