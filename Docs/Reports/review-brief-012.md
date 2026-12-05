# Review brief for task 012
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: f0fcb1ae2e023d49e92a65d1dcacf0515e568a4c (git diff f0fcb1ae2e023d49e92a65d1dcacf0515e568a4c...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-012.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/012.md          | 34 ++++++++++++++++++++++++++++++++++
 Docs/Reports/jobbase-012.txt |  1 +
 docs/DECISIONS.md            |  9 +++++++++
 specdesk/__main__.py         | 14 ++++++++++++--
 specdesk/intake.py           |  8 ++++++++
 specdesk/runner.py           | 17 +++++++++++++++--
 tests/test_intake.py         | 16 +++++++++++++++-
 tests/test_main.py           | 36 +++++++++++++++++++++++++++++++++++-
 tests/test_runner.py         | 18 ++++++++++++++++++
 9 files changed, 147 insertions(+), 6 deletions(-)
```

## Spec
```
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

```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES

| N | criterion | test |
|---|---|---|
| 1 | Tool flags after the system prompt and before `--resume`; no flags for empty lists | `test_build_argv_puts_the_tool_lists_between_the_system_prompt_and_resume`, `test_run_turn_passes_the_tool_lists` |
| 2 | The real runner of `python -m specdesk` always passes both lists | `test_main_defaults` (values passed to `run_turn`) |
| 3 | `INTAKE_PROMPT`: read before asking, real paths in Scope and Do not touch, `(new)`, never change files | `test_prompt_tells_the_model_to_read_the_project_and_never_change_it` |
| 4 | `--cwd` defaults to `--project`, else the current directory; explicit `--cwd` wins | `test_main_runs_claude_in_the_project_unless_cwd_is_given` |
| 5 | `BLOCKED_TOOLS` and `READ_ONLY_TOOLS` share no name | `test_no_tool_is_both_read_only_and_blocked` |

## Changed files
- `specdesk/runner.py`
- `specdesk/intake.py`
- `specdesk/__main__.py`
- `tests/test_runner.py`, `tests/test_intake.py`, `tests/test_main.py`
- `docs/DECISIONS.md` (entry 15 appended)
- `docs/Reports/012.md` (this report)

`specdesk/api.py` is listed in the scope but is unchanged: it receives a ready-made runner, which is built in `__main__.py`.

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 145 passed, 2 warnings (deprecation notices from FastAPI and
Starlette). With the new tests and before the implementation, the same command stopped at collecting
`tests/test_intake.py` (`ImportError: cannot import name 'BLOCKED_TOOLS'`), so the other new tests were not seen failing
one by one.

## Left to do
The criteria are met, but the goal "can never change them" is not guaranteed by the specified lists:
- `PowerShell`, MCP tools and subagents are not in `BLOCKED_TOOLS`. If the user's or the project's `claude` settings
  allow one of them, the intake model could change files through it. On Windows, consider a follow-up task that adds
  `PowerShell` to the block list, or restricts the available tools to the three read tools.
- No real `claude` was run, so how it treats these flags is not verified here. Check once by hand: start with
  `--project`, ask the model to create a file, and confirm that nothing appears.

```
