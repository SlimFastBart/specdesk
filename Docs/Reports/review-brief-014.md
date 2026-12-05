# Review brief for task 014
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 31875d8db6ecbec5018319289b0e545b9515f799 (git diff 31875d8db6ecbec5018319289b0e545b9515f799...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-014.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | scope | tests/test_api_intake.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
| hard | scope | tests/test_main.py changed outside the spec's scope | modified existing file, not named in the spec or its Where in the code, not next to a named file with related files allowed, not a test of one |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/014.md          |  34 +++++++++++++
 Docs/Reports/jobbase-014.txt |   1 +
 README.md                    |   6 +++
 docs/DECISIONS.md            |  11 ++++
 docs/ROADMAP.md              |   7 +++
 specdesk/api.py              |  39 +++++++++++---
 specdesk/static/index.html   |  15 +++++-
 tests/test_api_context.py    | 119 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_api_intake.py     |   5 +-
 tests/test_main.py           |   3 +-
 tests/test_page.py           |  15 ++++++
 11 files changed, 246 insertions(+), 9 deletions(-)
```

## Spec
```
# Task 014: the project context in the chat

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Give the model its project summary on every turn and show the user which project the chat is working on. Tasks 001 to 013 exist and are merged. This is the gate of phase 2 (docs/ROADMAP.md): the spec refers to real files and existing tests of the repository.

## Scope
- `specdesk/api.py`: the system prompt of every turn is `INTAKE_PROMPT` followed by a blank line and the project summary (`project_summary(project_dir)`), computed at the start of each turn so new files show up; `GET /api/context` returns `{"project": "<folder name>", "test_command": "...|null", "next_number": "NNN"}` (404 without a project folder)
- `specdesk/static/index.html`: a line in the status area with the project name, the test command and the next spec number, loaded from `/api/context`
- `tests/test_api_context.py` (new), `tests/test_page.py` (new tests)
- `README.md`: a short paragraph on project context; `docs/ROADMAP.md`: add a section for phase 2 with the items of tasks 011 to 014 and tick them when done; `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule)

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py`, `specdesk/store.py`, `specdesk/context.py`, `specdesk/spec_check.py`, `specdesk/intake.py`

## Acceptance criteria
1. The system prompt passed to the runner for a turn starts with `INTAKE_PROMPT` and ends with the summary text of the project; without a project folder it is only `INTAKE_PROMPT`.
2. A file created in the project between two turns appears in the summary of the second turn (the summary is not cached).
3. `GET /api/context` returns the three fields; `test_command` is `null` when none was detected; `next_number` equals the summary's `Next number`.
4. The page shows `Project: <name> · tests: <command or none> · next: NNN`, set with `textContent`, and shows nothing (no error) when `/api/context` answers 404.
5. A failing `project_summary` (for example an unreadable folder) does not break the turn: the prompt falls back to `INTAKE_PROMPT` alone.
6. Nothing from the project is assigned with `innerHTML` (the existing whole-file test still passes).

## Tests
Each criterion has its own test; the runner is a fake that records the system prompt it receives.

```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES

| N | criterion | test |
|---|---|---|
| 1 | The system prompt is `INTAKE_PROMPT`, a blank line and the project summary; without a project folder only `INTAKE_PROMPT` | `test_the_system_prompt_is_the_intake_prompt_and_the_project_summary`, `test_without_a_project_folder_the_system_prompt_is_only_the_intake_prompt` |
| 2 | A file created between two turns appears in the second summary | `test_a_file_created_between_two_turns_is_in_the_second_summary` |
| 3 | `GET /api/context` returns the three fields; `test_command` null when none; `next_number` equals the summary's; 404 without a project folder | `test_context_returns_the_project_the_test_command_and_the_next_number`, `test_context_has_a_null_test_command_when_none_is_detected`, `test_context_next_number_is_the_one_of_the_summary`, `test_context_without_a_project_folder_is_not_found` |
| 4 | The page shows the project line with `textContent`, and nothing on 404 | `test_page_shows_the_project_context_line` (checks the page as text; no browser ran) |
| 5 | A failing `project_summary` does not break the turn | `test_a_failing_summary_leaves_the_intake_prompt_alone` |
| 6 | Nothing from the project is assigned with `innerHTML` | `test_page_never_inserts_text_as_html` (existing) |

## Changed files
- `specdesk/api.py`
- `specdesk/static/index.html`
- `tests/test_api_context.py` (new), `tests/test_page.py`
- `tests/test_api_intake.py`, `tests/test_main.py`: not listed in the scope. Each had one assertion expecting the bare
  `INTAKE_PROMPT` although a project folder is set, which criterion 1 changes. Each now expects the summary after it.
- `README.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md` (entry 17)
- `Docs/Reports/014.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 180 passed, 2 warnings (deprecation notices from FastAPI and
Starlette). Before the implementation, with the new tests in `test_api_context.py` and `test_page.py`: 8 failed,
172 passed. The 404 and no-project-folder tests were among those already passing.

## Left to do
- Look at the page in a browser: the project line was not rendered or run.
- The phase 2 gate (the spec refers to real files and existing tests) needs a manual run with a real `claude`. The
  roadmap ticks the four tasks and does not claim that the gate passed.
- `specdesk/api.py` uses the private `_specs` from `context.py` (which this task may not change) for the next number.
  A public function there would be cleaner.
- With a folder named like a spec in `Docs/Tasks`, the shown next number differs from the one approval gives, because
  the two count differently.

```
