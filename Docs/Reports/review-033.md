Review: PASS

Task 033 does what the spec asks, and I found no blocking defects. I reviewed `git diff 3d3a90559edf1646a59fae4948b76b4bfc333a70...HEAD` and read the resulting files. I did not run tests, a build or verify, so pass counts come from the report.

## Acceptance criteria

| N | Result | Evidence |
|---|--------|----------|
| 1 | Met | The exact sentence is at `README.md:41`, and the full README shows it only once. |
| 2 | Met | It sits after `## Panel` (line 28) and before `## Intake` (line 43), as its own single-line paragraph directly after `The panel shows the task queue.` |
| 3 | Met | `The panel shows the task queue.` is still at `README.md:39`, once. The existing test at `tests/test_package.py:10` covers it. |
| 4 | Met, per the report | The report says `scripts/verify.py` ran pytest with 364 passed. `scripts/verify.py:10` runs `python -m pytest -q`. Bare `uv run pytest` was not run, and the report says so. |

## Test

`test_readme_panel_section_says_how_the_panel_is_built` (`tests/test_package.py:16`) reads the README as UTF-8 and asserts that the line appears exactly once, between the two headings. By inspection it would fail without the README change, because the count would be 0. That agrees with the reported "1 failed, 363 passed" before the change.

## Scope

- The README change only adds the sentence and its blank line. The existing text and build code block are unchanged.
- The test change only adds one test.
- Nothing under `panel/`, `specdesk/` or `scripts/` changed.
- The other two files in the diff are `Docs/Reports/033.md` and `Docs/Reports/jobbase-033.txt`. These are workflow files, also tracked for tasks 030–032.
- No `docs/DECISIONS.md` entry is needed, since no behaviour, structure or default changed.

## Notes (non-blocking)

- The audit's soft finding is correct: the report has no `Stats:` line. No acceptance criterion requires one.
- The new sentence repeats the build code block just above it. The spec asks for this explicitly.
