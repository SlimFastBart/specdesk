# Review brief for task 034
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 53d730a70b3216f2a8be6ddf95ec286f32643a05 (git diff 53d730a70b3216f2a8be6ddf95ec286f32643a05...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-034.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/034.md          | 34 +++++++++++++++++++
 Docs/Reports/jobbase-034.txt |  1 +
 README.md                    |  1 +
 docs/DECISIONS.md            | 13 ++++++++
 specdesk/api.py              |  8 ++---
 specdesk/pullrequest.py      | 22 +++++++++----
 specdesk/queue.py            | 23 +++++++++++--
 tests/test_api_tasks.py      | 24 ++++++++++++++
 tests/test_pullrequest.py    | 30 +++++++++++++++--
 tests/test_queue.py          | 77 +++++++++++++++++++++++++++++++++++++++++++-
 10 files changed, 217 insertions(+), 16 deletions(-)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | `report_text` gives the working tree file without git, else `git show` output on exit 0, else `None`; never raises | `test_the_report_in_the_working_tree_is_read_without_git`, `test_a_missing_report_is_shown_from_the_task_branch`, `test_without_a_report_anywhere_the_text_is_none` |
| 2 | `list_tasks` takes the verdict from that text, also from the branch; no report gives `None` | `test_the_verdict_of_a_report_only_on_the_branch_is_listed` |
| 3 | `GET /api/tasks/{number}` returns the branch report in `report` | `test_one_task_comes_with_the_report_of_its_branch` |
| 4 | `Closes #N` comes from the spec without `issue`; an explicit `issue` wins; neither gives no line | `test_the_issue_comes_from_the_argument_or_the_spec` |
| 5 | `report_text` runs only `git show`; the pull request flow stays `rev-parse`, `push`, `gh pr create` | `test_a_missing_report_is_shown_from_the_task_branch`, `test_only_rev_parse_and_push_are_run_by_git` (unchanged), `test_a_report_only_on_the_branch_opens_the_pull_request_and_fills_the_body` |
| 6 | No test calls a real git, gh or model | no single test; `test_queue.py` and `test_api_tasks.py` replace `subprocess.run` in an autouse fixture, `test_pullrequest.py` injects `FakeRun` |

## Changed files
- `specdesk/queue.py`
- `specdesk/api.py`
- `specdesk/pullrequest.py`
- `tests/test_queue.py`
- `tests/test_api_tasks.py`
- `tests/test_pullrequest.py`
- `README.md`
- `docs/DECISIONS.md` (entry 36)
- `docs/Reports/034.md`

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`: 378 pytest tests passed (2 deprecation warnings from dependencies), 33 panel tests passed, panel build succeeded. Before the implementation, the run failed at collection because `report_text` did not exist.

## Notes
- `list_tasks` has a new optional `run` argument, so that the pull request flow and its tests use one injected runner.
- A report that exists in the working tree but cannot be read gives `None`; git is not asked.
- A byte order mark is also dropped from the `git show` output.
- Each listing runs one `git show` for every task without a report in the working tree, on every panel poll. The command has no timeout.

## Left to do
Nothing in the specification. The behaviour against a real git branch was not tried (tests use fakes only); a repeat of the phase 4 live check would confirm it.

```
