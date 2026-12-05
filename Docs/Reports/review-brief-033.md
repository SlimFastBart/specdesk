# Review brief for task 033
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 3d3a90559edf1646a59fae4948b76b4bfc333a70 (git diff 3d3a90559edf1646a59fae4948b76b4bfc333a70...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-033.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/033.md          | 26 ++++++++++++++++++++++++++
 Docs/Reports/jobbase-033.txt |  1 +
 README.md                    |  2 ++
 tests/test_package.py        |  8 ++++++++
 4 files changed, 37 insertions(+)
```

## Spec
```
# Task 033: say in the README how the panel is built

Status: todo   Depends on: none   Model: sonnet   Turns: 30

## Goal
GitHub issue #1 (https://github.com/SlimFastBart/specdesk/issues/1): "README: mention the panel build". Add one line to the Panel section of the README saying that the panel is built with `npm ci` and `npm run build` in the panel folder. The issue is also a test of the specdesk issue to pull request flow.

The Panel section of `README.md` already shows both commands as a code block under "Build it once in `panel/`:". The issue asks for one explicit line, so add the sentence below and leave the existing text as it is.

## Scope
- `README.md`: in the `## Panel` section, add this sentence as its own paragraph, on a single line, directly after the line `The panel shows the task queue.` and before `## Intake`:

  ``The panel is built with `npm ci` and `npm run build` in the `panel/` folder.``

- `tests/test_package.py`: one new test

## Do not touch
- the rest of `README.md`, including the existing build code block and the line `The panel shows the task queue.`
- `panel/`, `specdesk/`, `scripts/`
- the existing tests in `tests/test_package.py`
- every other file

## Acceptance criteria
1. `README.md` contains the line ``The panel is built with `npm ci` and `npm run build` in the `panel/` folder.`` exactly once.
2. That line is inside the Panel section: after the `## Panel` heading and before the `## Intake` heading.
3. `README.md` still contains the line `The panel shows the task queue.` exactly once.
4. `uv run pytest` passes.

## Tests
- Add one test to `tests/test_package.py` that reads `README.md` as UTF-8 and asserts criteria 1 and 2. It must fail before the README change and pass after it.
- Criterion 3 is covered by the existing `test_readme_has_panel_queue_line_once`.
- Run `uv run pytest` for criterion 4.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | `README.md` contains the new panel build line exactly once | `test_readme_panel_section_says_how_the_panel_is_built` |
| 2 | The line is inside the Panel section, between `## Panel` and `## Intake` | `test_readme_panel_section_says_how_the_panel_is_built` |
| 3 | `README.md` still contains `The panel shows the task queue.` exactly once | `test_readme_has_panel_queue_line_once` |
| 4 | `uv run pytest` passes | No single test: `scripts/verify.py` ran pytest with 364 passed. Bare `uv run pytest` was not run, because the session allows only the verify command |

## Changed files

- `README.md`: added the sentence as its own paragraph in the Panel section
- `tests/test_package.py`: added one test
- `Docs/Reports/033.md`: this report

## Test result

`uv run --with pytest --with httpx python scripts/verify.py`

- Before the README change: 1 failed (the new test), 363 passed.
- After: 364 pytest tests passed (2 deprecation warnings from FastAPI/Starlette), 33 panel Vitest tests passed, panel build succeeded.

## Left to do

Nothing for this task.

```
