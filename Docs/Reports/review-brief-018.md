# Review brief for task 018
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 0f12544f6b8879121e31d8a143d23aae0d38f95b (git diff 0f12544f6b8879121e31d8a143d23aae0d38f95b...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-018.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/018.md          | 35 ++++++++++++++++++++++++
 Docs/Reports/jobbase-018.txt |  1 +
 README.md                    |  2 ++
 docs/DECISIONS.md            | 12 +++++++++
 specdesk/api.py              | 10 ++++++-
 specdesk/queue.py            | 33 ++++++++++++++++++++++-
 tests/test_api_tasks.py      | 45 +++++++++++++++++++++++++++++++
 tests/test_queue.py          | 64 +++++++++++++++++++++++++++++++++++++++++++-
 8 files changed, 199 insertions(+), 3 deletions(-)
```

## Spec
```
# Task 018: queue a task from the panel

Status: todo   Depends on: 017   Model: sonnet   Turns: 70

## Goal
The owner starts a task from the page instead of creating a file by hand. spec-forge takes a job when a file `Docs/Tasks/inbox/NNN.run` appears. Tasks 001 to 017 exist and are merged.

## Scope
- `specdesk/queue.py`: `queue_task(project_dir: Path, number: str) -> Path` and `QueueError(Exception)` with a `reason: str`
- `specdesk/api.py`: `POST /api/tasks/{number}/run`
- `tests/test_queue.py`, `tests/test_api_tasks.py`: new tests
- `docs/DECISIONS.md`: append an entry (project rule)
- `README.md`: add the route

## Do not touch
- `specdesk/context.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `specdesk/static/index.html`

## Acceptance criteria
1. `queue_task` writes an empty `Docs/Tasks/inbox/NNN.run` (creating `inbox` if needed) and returns its path.
2. It raises `QueueError` with reason `unknown-task` when no spec NNN exists, `not-todo` when the spec's status is not `todo` (case-insensitive), `already-queued` when the `.run` file exists, and `agent-busy` when `agent_state` says a job is `running`.
3. The number must be exactly three digits, otherwise `QueueError` reason `unknown-task`; nothing outside `Docs/Tasks/inbox` is ever written (a test with `../x`).
4. `POST /api/tasks/{number}/run` returns 202 with `{"queued": "NNN"}`; `QueueError` becomes 409 for `not-todo`, `already-queued`, `agent-busy` and 404 for `unknown-task`; 404 without a project folder.
5. Queuing twice in a row gives 202 then 409 `already-queued`.

## Tests
Each criterion has its own test with a temporary project; no real spec-forge run.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `queue_task` writes an empty `Docs/Tasks/inbox/NNN.run`, creating `inbox` if needed, and returns its path | `test_queuing_writes_an_empty_run_file_and_creates_the_inbox` |
| 2 | `QueueError` with `unknown-task`, `not-todo` (status compared without case), `already-queued`, `agent-busy` | `test_a_task_that_cannot_be_queued_gives_its_reason`, `test_the_status_is_compared_without_case_and_a_finished_agent_is_not_busy` |
| 3 | Only exactly three digits; nothing outside `Docs/Tasks/inbox` is written | `test_a_number_that_is_not_three_digits_writes_nothing` |
| 4 | `POST /api/tasks/{number}/run` gives 202 `{"queued": "NNN"}`; 409 or 404 per reason; 404 without a project folder | `test_queuing_a_task_is_accepted`, `test_a_refused_task_gives_its_status_and_reason`, `test_without_a_project_folder_nothing_is_queued` |
| 5 | Queuing twice gives 202, then 409 `already-queued` | `test_queuing_twice_is_refused_the_second_time` |

## Changed files
- `specdesk/queue.py`: `QueueError`, `queue_task`, module docstring
- `specdesk/api.py`: the route
- `tests/test_queue.py`, `tests/test_api_tasks.py`: new tests
- `docs/DECISIONS.md`: entry 21
- `README.md`: the route
- `Docs/Reports/018.md`: this report

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 243 passed, 2 dependency deprecation warnings.
Before the implementation the run stopped at collection: `tests/test_queue.py` could not import `QueueError`. So the new
API tests were not seen failing on their own.

## What is left to do
Nothing is missing from the acceptance criteria. To decide later:
- The route takes no body and checks no origin. A web page open in the owner's browser can send the POST to the local
  server and so start a `todo` task. An origin check or a required custom header would close this.
- The page has no button yet; `specdesk/static/index.html` was outside this task.
- Another task's run file that the agent has not taken yet does not block queuing.

## Session note
Besides the test command, I ran shell commands at the start to list and read files (`git ls-files`, `git status`, `ls`,
`cat`, `tail`); they changed nothing. One later shell command, which would have appended the tests and run the suite, was
refused. I then added the tests with the file edit tool and ran the exact test command.

```
