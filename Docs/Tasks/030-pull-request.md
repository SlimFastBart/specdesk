# Task 030: open a pull request for a green task

Status: todo   Depends on: 029   Model: sonnet   Turns: 80

## Goal
When the agent has finished a task green on its branch `task/NNN`, the owner can send it for review as a pull request. spec-forge leaves the branch in the project and never pushes it; pushing is only done here, on an explicit request. Tasks 001 to 029 exist and are merged; `specdesk/queue.py` has `list_tasks` and `specdesk/github.py` has `GithubError`.

## Scope
- `specdesk/pullrequest.py` (new): `class PullRequestError(Exception)` with `reason: str` and `detail: str`; `open_pull_request(project_dir: Path, number: str, issue: int | None = None, run=subprocess.run, which=shutil.which) -> str` returning the URL of the pull request
- `tests/test_pullrequest.py` (new)
- `docs/DECISIONS.md`: append an entry (project rule) that says why this is the only place that pushes, and that it needs the owner's request

## Do not touch
- `specdesk/queue.py`, `specdesk/github.py`, `specdesk/api.py`, `panel/`, `scripts/`

## Acceptance criteria
1. The task must exist and have the verdict `GREEN` (from `list_tasks`), otherwise `PullRequestError` with reason `unknown-task` or `not-green`; the number must be exactly three digits.
2. The branch `task/NNN` must exist: `git rev-parse --verify --quiet refs/heads/task/NNN` with `cwd=project_dir` exits 0, otherwise reason `no-branch`.
3. The base branch is the value of `baseBranch` in `spec-forge.json` of the project, `main` when missing or unreadable.
4. It runs `git push -u origin task/NNN`, then `<gh> pr create --base <base> --head task/NNN --title "Task NNN: <title>" --body-file -` with the body on stdin; every command is a list of strings, without a shell, with `cwd=project_dir`. A failing push gives reason `push-failed`, a failing `gh` gives `pr-failed`, both with the first non-empty line of stderr as `detail`; a missing `gh` gives `gh-missing`.
5. The body is the first heading of the report `Docs/Reports/NNN.md` and its `Verdict:` line when they exist, then a line `Opened from specdesk.`; when `issue` is given the body also has the line `Closes #<issue>`.
6. The URL returned is the last non-empty line of the `gh` stdout that starts with `http`; when there is none, reason `pr-failed`.
7. Nothing is pushed or created when a check before the push fails (a test asserts the fake `run` saw no `push`).
8. The function never runs `git` commands other than `rev-parse` and `push`, never `reset`, `rebase`, `merge` or a force push (a test lists every command that the fake saw).

## Tests
Each criterion has its own test with a temporary project and a fake `run`; no real git, gh or network.
