Review: PASS

Task 027 meets all five acceptance criteria and I found no blocking defects. I checked this by reading the diff and code. I did not run any tests or a build, so the test results below are the report's claim.

## Criteria
| N | Result | Evidence |
|---|---|---|
| 1 | met | `specdesk/queue.py:191-202` writes the empty `.spec-forge/inbox/NNN.run`, creating both folders with `parents=True`, and returns its path. `test_queuing_writes_an_empty_run_file_and_creates_the_inbox` starts without `.spec-forge` and asserts that `Docs/Tasks/inbox` is not created. |
| 2 | met | The `already-queued` check and the exclusive create both use the new path. `test_only_a_run_file_in_the_watched_folder_counts_as_queued` covers a leftover file in the old folder, then a second call. |
| 3 | met | The order of refusals and the three-digit rule are unchanged. The refusal and `../x` tests compare the files before and after. |
| 4 | met | The new `idle(?:\s.*)?` branch at `specdesk/queue.py:16` leaves the group numbers as they were, so job and outcome are `None` and time is set. Tests cover the bare line and a line with more words. They also check that `paused`, `limit`, `idleness` and a lone `idle` stay `unknown`. The `RUNNING` and `DONE` branches are unchanged. |
| 5 | met | `api.py` is untouched. `tests/test_api_tasks.py` now checks the new file after the 202, and that a refused request creates no new inbox. |

## Scope and rules
- The diff touches only the files in scope, plus the report and the job base file. Nothing under "Do not touch" changed.
- Decision 30 names the wrong folder in decision 21 and gives the cause the spec asked for. It also states that it replaces the `idle` note in decision 19.
- The README route text says where the run file goes.
- A search of `specdesk/`, `panel/src` and `scripts/` found no other code that uses the old folder. `panel/src/StatusBar.tsx:12` already shows an `idle` state with no job as "idle".
- This worktree has a `.spec-forge/inbox/` folder containing `027.run`, which agrees with the folder named in the spec. I saw no idle line from a real watcher; the report also says it was not checked against a running one.

## Minor notes (not blocking)
- The audit's soft finding is correct: the report has no `Stats:` line.
- Run files left in `Docs/Tasks/inbox` are not moved. The report and decision 30 both say these tasks must be queued again.
