# Task 026: add a Panel line to the README

Status: todo   Depends on: none   Model: sonnet   Turns: 30

## Goal
Gate check of phase 3: a trivial task queued from the panel. Tasks 001 to 025 exist and are merged.

## Scope
- `README.md`: add the sentence `The panel shows the task queue.` as its own line at the end of the Panel section
- `docs/DECISIONS.md`: no entry needed for this wording change

## Do not touch
- everything else

## Acceptance criteria
1. `README.md` contains the line `The panel shows the task queue.` exactly once.
2. A test in `tests/test_package.py` reads `README.md` and asserts criterion 1.

## Tests
One test for criterion 2.
