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
