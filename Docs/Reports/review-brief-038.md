# Review brief for task 038
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 47fc040ee9323c1e26f9c9df7a32a90598ed181f (git diff 47fc040ee9323c1e26f9c9df7a32a90598ed181f...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-038.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/038.md          | 26 ++++++++++++++++++++++++++
 Docs/Reports/jobbase-038.txt |  1 +
 README.md                    | 17 +++++++++++++++++
 docs/DECISIONS.md            |  8 ++++++++
 docs/ROADMAP.md              |  8 ++++++++
 tests/test_evalgate.py       | 12 ++++++++++++
 6 files changed, 72 insertions(+)
```

## Spec
```
# Task 038: how to run the eval and what a blocked prompt change looks like

Status: todo   Depends on: 037   Model: sonnet   Turns: 60

## Goal
The gate of task 037 only helps if the owner knows the three commands and what the failure says. This task writes them down in the README and in the roadmap and ends phase 5 in the docs. Tasks 001 to 037 exist and are merged.

## Scope
- `README.md`: a new section `## Evaluating the intake prompt` after the panel section, in English, with: the command that runs the cases (`python -m evalkit run evals/intake.jsonl --model-cmd "python -m specdesk.evalmodel" --out runs`), the command that accepts a run (`python -m specdesk.evalgate accept runs/<run>.json`), the command that checks the baseline (`python -m specdesk.evalgate check`), and one sentence that `pytest` fails with the message of `check` when `specdesk/intake.py` changed `INTAKE_PROMPT` and the baseline did not follow
- `tests/test_evalgate.py`: one new test that the repository's `README.md` mentions the three commands (it reads the real file)
- `docs/ROADMAP.md`: a new section `## Phase 5 (evaluation)` at the end with the items for tasks 035 to 038 ticked (`- [x] ...`), and one open line `- [ ] Phase 5 gate check (a real run of the cases, then a prompt change that is blocked)`
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- everything under `specdesk/`, `evals/`, `panel/`, `scripts/`

## Acceptance criteria
1. `README.md` has the heading `## Evaluating the intake prompt` exactly once and the three commands written exactly as in Scope.
2. The new test in `tests/test_evalgate.py` fails when one of the three commands is removed from the README.
3. `tests/test_package.py` still passes (the README keeps the line `The panel shows the task queue.` exactly once).
4. The roadmap has the section `## Phase 5 (evaluation)` with four ticked items for tasks 035 to 038 and one open gate line.

## Tests
One test for criterion 1 and 2 in `tests/test_evalgate.py`; criterion 3 is the existing test.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | `README.md` has the heading `## Evaluating the intake prompt` once and the three commands as in Scope | `test_the_readme_has_the_eval_section_and_its_three_commands` |
| 2 | The new test fails when one of the three commands is removed from the README | `test_the_readme_has_the_eval_section_and_its_three_commands` asserts each command separately, and each is written once in the README; it failed before the section existed. Removing a single command was not tried in a run |
| 3 | `tests/test_package.py` still passes | `test_readme_has_panel_queue_line_once` |
| 4 | The roadmap has `## Phase 5 (evaluation)` with four ticked items and one open gate line | no test; confirmed by the text added at the end of `docs/ROADMAP.md` |

## Changed files
- `README.md` (new section after the panel section)
- `tests/test_evalgate.py` (one new test)
- `docs/ROADMAP.md` (phase 5)
- `docs/DECISIONS.md` (entry 40)
- `Docs/Reports/038.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py` passed: 442 Python tests, 33 panel tests and the panel
build. Before the documentation changes, the new test was the only failure (1 failed, 441 passed).

## What is left to do
- The phase 5 gate check: a real run of the cases, then a prompt change that is blocked. The eval commands were not run
  here.
- `.gitignore` does not mention `runs`, so the output of `--out runs` may show up as untracked files. It was outside
  this task.

```
