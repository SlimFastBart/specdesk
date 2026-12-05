# Review brief for task 015
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 99cf0126465260d9086b4a3e4530202356f3e755 (git diff 99cf0126465260d9086b4a3e4530202356f3e755...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-015.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/015.md          | 27 +++++++++++++++++++++++++++
 Docs/Reports/jobbase-015.txt |  1 +
 docs/DECISIONS.md            | 11 +++++++++++
 specdesk/__main__.py         |  1 +
 specdesk/runner.py           |  7 ++++++-
 tests/test_intake.py         |  9 +++++++++
 tests/test_main.py           |  4 ++++
 tests/test_runner.py         | 29 +++++++++++++++++++++++++++++
 8 files changed, 88 insertions(+), 1 deletion(-)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | `--tools Read,Grep,Glob` and `--strict-mcp-config` after the system prompt and before `--resume`; neither with `tools=None` | `test_build_argv_restricts_the_tools_between_the_system_prompt_and_resume` |
| 2 | An empty tuple is passed as `--tools ""` | `test_an_empty_tool_tuple_means_no_tools_at_all` |
| 3 | The runner of `python -m specdesk` passes `tools=READ_ONLY_TOOLS` | `test_main_defaults` (also `test_main_builds_the_app_from_the_options`, for a first and a resumed turn) |
| 4 | A fake `claude` receives the arguments as built, the comma-joined value as one argument | `test_claude_receives_the_restricted_tools_exactly_as_built` |
| 5 | The decision entry says why both layers stay | `test_the_decision_log_says_why_both_tool_layers_stay` |

## Changed files
- `specdesk/runner.py`: `build_argv` and `run_turn` take `tools`
- `specdesk/__main__.py`: the real runner passes `tools=READ_ONLY_TOOLS`
- `tests/test_runner.py`, `tests/test_main.py`, `tests/test_intake.py`: new and updated tests
- `docs/DECISIONS.md`: entry 18
- `docs/Reports/015.md`: this report

`specdesk/intake.py` and `tests/test_api_intake.py` are listed in the scope but needed no change.

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 184 passed, 2 deprecation warnings from FastAPI and Starlette.
Before the implementation, with the new tests in place: 6 failed, 178 passed.

## Left to do
Nothing required by the specification. No real model was called, so `--strict-mcp-config` together with the other
arguments was not tried against the real `claude`; the manual check named in the specification covers `--tools`.

```
