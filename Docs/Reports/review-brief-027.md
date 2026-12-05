# Review brief for task 027
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 9d4bf0269f8b842d209112491287cdeed4ddaf04 (git diff 9d4bf0269f8b842d209112491287cdeed4ddaf04...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-027.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/027.md          | 31 +++++++++++++++++++++++++++++++
 Docs/Reports/jobbase-027.txt |  1 +
 README.md                    |  5 +++--
 docs/DECISIONS.md            | 11 +++++++++++
 specdesk/queue.py            |  8 ++++----
 tests/test_api_tasks.py      |  5 +++--
 tests/test_queue.py          | 23 +++++++++++++++++++----
 7 files changed, 72 insertions(+), 12 deletions(-)
```

## Spec
```
# Task 027: queue into the folder the watcher reads, and read the idle line

Status: todo   Depends on: 026   Model: sonnet   Turns: 70

## Goal
The gate check of phase 3 found two faults. The Run button wrote `Docs/Tasks/inbox/NNN.run`, but the spec-forge watcher takes jobs from `.spec-forge/inbox/NNN.run` inside the project, so a queued job was never picked up. And a watcher that has nothing to do writes the bare status line `2026-12-05T14:21:37 idle`, which the task 016 reader maps to `unknown`. Tasks 001 to 026 exist and are merged.

## Scope
- `specdesk/queue.py`: `queue_task` writes `.spec-forge/inbox/NNN.run` (creating the folders); the `already-queued` check looks at that file; `agent_state` reads a last line that is only a time and the word `idle` as state `idle`, with job and outcome `None`
- `tests/test_queue.py`, `tests/test_api_tasks.py`: updated and new tests (every existing assertion on the old folder follows the change)
- `README.md`: the route text says where the file goes
- `docs/DECISIONS.md`: append an entry that names the mistake in decision 20 or 21 (the old folder) and its cause: the folder of another agent was assumed instead of read from spec-forge

## Do not touch
- `specdesk/context.py`, `specdesk/api.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `panel/`, `scripts/`

## Acceptance criteria
1. `queue_task(project, "026")` creates the empty file `.spec-forge/inbox/026.run` and returns its path; nothing is written under `Docs/Tasks/inbox`.
2. A second call gives `QueueError` reason `already-queued`; a file left in the old `Docs/Tasks/inbox` does not count as queued.
3. The other reasons (`unknown-task`, `not-todo`, `agent-busy`) and the three-digit rule behave as before; nothing outside `.spec-forge/inbox` is ever written (the `../x` test stays).
4. `agent_state` returns state `idle` for a last line `2026-12-05T14:21:37 idle` (time set, job and outcome `None`); a line that continues with other words after `idle` is still `idle`; `paused`, `limit` and other words stay `unknown`; the `RUNNING` and `DONE` lines behave as before.
5. `POST /api/tasks/{number}/run` still answers 202 and the same error codes, and its test now checks the new file.

## Tests
Each criterion has its own test with a temporary project.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `queue_task` creates the empty `.spec-forge/inbox/NNN.run` and returns its path; nothing under `Docs/Tasks/inbox` | `test_queuing_writes_an_empty_run_file_and_creates_the_inbox` |
| 2 | A second call gives `already-queued`; a file in the old folder does not count | `test_only_a_run_file_in_the_watched_folder_counts_as_queued` |
| 3 | Other reasons and the three-digit rule as before; nothing outside `.spec-forge/inbox` is written | `test_a_task_that_cannot_be_queued_gives_its_reason`, `test_a_number_that_is_not_three_digits_writes_nothing` |
| 4 | A `<time> idle` line, with or without further words, is `idle`; other words are `unknown`; `RUNNING` and `DONE` as before | `test_the_agent_state_is_the_last_line_of_the_status_file` |
| 5 | `POST /api/tasks/{number}/run` answers 202 and the same error codes; its test checks the new file | `test_queuing_a_task_is_accepted`, `test_a_refused_task_gives_its_status_and_reason`, `test_queuing_twice_is_refused_the_second_time` |

## Changed files
- `specdesk/queue.py`
- `tests/test_queue.py`
- `tests/test_api_tasks.py`
- `README.md`
- `docs/DECISIONS.md` (entry 30, names the mistake in decision 21)
- `Docs/Reports/027.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`
- Before the change in `queue.py`, with the new tests: 7 failed, 274 passed.
- After: 281 pytest tests passed, 25 panel tests passed, panel build succeeded.

## Notes
- The Scope speaks of a line that is "only a time and the word `idle`", criterion 4 also counts a line with further words after `idle`. Criterion 4 was followed.
- Not checked against a running spec-forge watcher; the folder and the idle line are taken from the specification.

## Left to do
- Run files left in `Docs/Tasks/inbox` are not moved; queue those tasks again.
- `docs/ROADMAP.md` was not changed (not in the scope); its line for the gate fix covers tasks 027 and 028.

```
