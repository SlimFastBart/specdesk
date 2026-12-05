# Review brief for task 030
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 3818cab3403a4a39f184712bd54852a5a3bfb654 (git diff 3818cab3403a4a39f184712bd54852a5a3bfb654...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-030.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/030.md          |  33 ++++++++
 Docs/Reports/jobbase-030.txt |   1 +
 docs/DECISIONS.md            |  10 +++
 specdesk/pullrequest.py      |  78 +++++++++++++++++++
 tests/test_pullrequest.py    | 177 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 299 insertions(+)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | Three-digit number of an existing task with verdict `GREEN`, otherwise `unknown-task` or `not-green` | `test_unknown_or_malformed_number_is_unknown_task`, `test_task_without_green_verdict_is_not_green` |
| 2 | The branch is checked with `git rev-parse`, otherwise `no-branch` | `test_missing_branch_is_no_branch` |
| 3 | Base branch is `baseBranch` of `spec-forge.json`, `main` when missing or unreadable | `test_base_branch_comes_from_spec_forge_json` |
| 4 | Push, then `gh pr create`, lists without a shell in the project; `push-failed`, `pr-failed`, `gh-missing` | `test_pushes_then_creates_without_a_shell_in_the_project`, `test_failing_command_gives_first_stderr_line`, `test_command_that_cannot_start_gives_the_reason_of_its_step`, `test_missing_gh_is_gh_missing` |
| 5 | Body has the report's first heading and `Verdict:` line, `Opened from specdesk.`, and `Closes #<issue>` | `test_body_has_heading_verdict_origin_and_issue`, `test_body_without_a_heading_in_the_report` |
| 6 | Returns the last `http` line of the `gh` stdout, otherwise `pr-failed` | `test_returns_the_last_http_line_of_gh_stdout`, `test_gh_stdout_without_url_is_pr_failed` |
| 7 | Nothing is pushed or created when a check before the push fails | `test_nothing_is_pushed_when_a_check_fails` |
| 8 | Git runs only `rev-parse` and a plain `push` | `test_only_rev_parse_and_push_are_run_by_git` |

## Changed files
- `specdesk/pullrequest.py` (new)
- `tests/test_pullrequest.py` (new)
- `docs/DECISIONS.md` (entry 33)
- `Docs/Reports/030.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`: 338 Python tests passed (2 deprecation warnings from
FastAPI and Starlette), 27 panel tests passed, panel build succeeded. Before `specdesk/pullrequest.py` existed, the same
command failed with a `ModuleNotFoundError` while collecting `tests/test_pullrequest.py`.

## Left to do
Nothing for this task. No real git, `gh` or network was used by the tests, so no real pull request has been opened.

Choices the specification did not cover:
- A `git` or `gh` that cannot be started gives the reason of its step (`no-branch`, `push-failed`, `pr-failed`).
- An empty or non-text `baseBranch` counts as missing.
- The commands have no timeout, so a `git push` or `gh` that hangs blocks its caller (entry 33).
- When `gh` fails after the push, the branch stays on `origin`.

```
