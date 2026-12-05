# Task 012: the model reads the project, read-only

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Let the intake model look at the target project's files while writing a spec, and make sure it can never change them. Tasks 001 to 011 exist and are merged.

## Scope
- `specdesk/runner.py`: `build_argv` and `run_turn` get `allowed_tools: Sequence[str] = ()` and `disallowed_tools: Sequence[str] = ()`; each non-empty list adds `--allowedTools` or `--disallowedTools` followed by the names as separate arguments (placed before `--resume`)
- `specdesk/intake.py`: `READ_ONLY_TOOLS = ("Read", "Grep", "Glob")` and `BLOCKED_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash")`; `INTAKE_PROMPT` gets a paragraph (see criterion 3)
- `specdesk/api.py` and `specdesk/__main__.py`: the real runner is built with those tool lists; `--cwd` defaults to `--project` when that is given
- `tests/test_runner.py`, `tests/test_intake.py`, `tests/test_main.py`: new and updated tests
- `docs/DECISIONS.md`: append an entry for the read-only rule (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/store.py`, `specdesk/context.py`, `specdesk/spec_check.py`, `specdesk/handling.py`

## Acceptance criteria
1. `build_argv` places `--allowedTools Read Grep Glob` and `--disallowedTools Edit Write MultiEdit NotebookEdit Bash` after the system prompt argument and before `--resume`; with both lists empty neither flag appears (a runner test checks the exact order).
2. The real runner used by `python -m specdesk` always passes both lists (a `__main__` test checks the values passed to the runner factory).
3. `INTAKE_PROMPT` tells the model to look at the project with the read-only tools before it asks anything that the code can answer; to name real file paths from the project in the spec's Scope and Do not touch sections; to mark files that do not exist yet with `(new)` after the path; and that it must never change files. A test checks each of these by key words.
4. `--cwd` defaults to the `--project` folder when `--project` is given, and to the current directory otherwise; an explicit `--cwd` always wins.
5. `BLOCKED_TOOLS` and `READ_ONLY_TOOLS` do not share a name (a test).

## Tests
Each criterion has its own test; no real model is called.
