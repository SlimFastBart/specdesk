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
