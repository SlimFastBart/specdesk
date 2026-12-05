# Task 015: the intake model gets only the three read tools

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Task 012 blocks a list of tools by name, which leaves others open (`PowerShell`, MCP tools, subagents). Close the gap: the intake model must have only `Read`, `Grep` and `Glob`. Tasks 001 to 014 exist and are merged. A manual check with the real `claude` showed that `--tools "Read,Grep,Glob"` removes every writing tool, and that the model then answers that it cannot create files.

## Scope
- `specdesk/runner.py`: `build_argv` and `run_turn` get `tools: Sequence[str] | None = None`; when it is not `None`, `--tools` followed by the names joined with commas as ONE argument is added, together with `--strict-mcp-config`, placed after the system prompt argument and before `--resume`
- `specdesk/intake.py`: keep `READ_ONLY_TOOLS`; `BLOCKED_TOOLS` stays as a second layer
- `specdesk/__main__.py`: the real runner is built with `tools=READ_ONLY_TOOLS`
- `tests/test_runner.py`, `tests/test_intake.py`, `tests/test_main.py`, `tests/test_api_intake.py`: new and updated tests (including existing assertions on the argument list that the new arguments change)
- `docs/DECISIONS.md`: append an entry for the restriction (project rule)

## Do not touch
- `specdesk/stream.py`, `specdesk/store.py`, `specdesk/context.py`, `specdesk/spec_check.py`, `specdesk/handling.py`, `specdesk/api.py`

## Acceptance criteria
1. With `tools=("Read", "Grep", "Glob")` `build_argv` contains `--tools Read,Grep,Glob` (two arguments, the second with commas and no spaces) and `--strict-mcp-config`, after the system prompt argument and before `--resume`; with `tools=None` neither appears (a test checks the exact order with `--allowedTools` and `--disallowedTools` present too).
2. An empty tuple is passed through as `--tools ""` (no tools at all), not dropped.
3. The runner built by `python -m specdesk` always passes `tools=READ_ONLY_TOOLS` (a `__main__` test checks the value).
4. A fake `claude` script in a runner test receives the arguments exactly as built (the comma-joined value stays one argument even though the process starts without a shell).
5. The decision entry says why both layers stay: `--tools` removes the tools, the block list protects against a later change of the first.

## Tests
Each criterion has its own test; no real model is called.
