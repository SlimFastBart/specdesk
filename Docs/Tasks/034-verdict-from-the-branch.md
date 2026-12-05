# Task 034: read the report from the task branch, and the issue number from the spec

Status: todo   Depends on: none   Model: sonnet   Turns: 80

## Goal
The live check of phase 4 found two gaps. A task that the watcher finished green leaves its report `Docs/Reports/NNN.md` only on the branch `task/NNN` (the pull request is the way it reaches `main`), so the panel shows no verdict and no Pull request button. And the pull request body has no `Closes #N` because the panel does not know the issue; the spec of a task made from an issue names it in its Goal as `GitHub issue #N`. Tasks 001 to 033 exist and are merged.

## Scope
- `specdesk/queue.py`: `report_text(project_dir: Path, number: str, run=subprocess.run) -> str | None` returns the text of `Docs/Reports/NNN.md` from the working tree, else from the branch with `git show task/NNN:Docs/Reports/NNN.md` (`cwd=project_dir`, list of strings, no shell, `encoding="utf-8"`, `errors="replace"`), else `None`; `list_tasks` takes the verdict from `report_text`
- `specdesk/api.py`: the `report` field of `GET /api/tasks/{number}` comes from `report_text`
- `specdesk/pullrequest.py`: when `issue` is `None`, the issue number is the first number in a text matching `GitHub issue #(\d+)` (case-insensitive) in the spec; an explicit `issue` wins; the report text for the body also comes from `report_text`
- `tests/test_queue.py`, `tests/test_api_tasks.py`, `tests/test_pullrequest.py`: new and updated tests (every existing test that built a report in a way this changes follows it)
- `README.md`: one sentence that reports are also read from the task branch
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/context.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `specdesk/github.py`, `panel/`, `scripts/`

## Acceptance criteria
1. `report_text` returns the working tree file when it exists, without calling git; otherwise the output of `git show` when it exits 0; otherwise `None` (no branch, no file on it, git missing or failing); it never raises.
2. `list_tasks` gives the verdict from that text; a task whose report exists only on its branch has its verdict; a task with no report anywhere has `None`.
3. `GET /api/tasks/{number}` returns the branch report text in `report`.
4. `open_pull_request` without `issue` puts `Closes #N` into the body when the spec text contains `GitHub issue #N`; with `issue=7` the line is `Closes #7` whatever the spec says; neither gives no `Closes` line.
5. The git commands that `report_text` runs are only `show`; the commands of the pull request flow stay `rev-parse`, `push` and `gh pr create` (the existing test that lists the commands stays and passes).
6. No test calls a real git, gh or model.

## Tests
Each criterion has its own test with a temporary project and a fake `run`.
