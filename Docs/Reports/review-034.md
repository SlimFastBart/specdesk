Review: PASS

I found no blocking defects. I reviewed `git diff 53d730a...HEAD` and the connected code by reading only. I did not run tests or a build, so the report's "378 pytest, 33 panel, build succeeded" is unverified.

## Acceptance criteria

| # | Result | Evidence |
|---|--------|----------|
| 1 | Met | `specdesk/queue.py:145-159` reads the working tree file first, and runs git only on `FileNotFoundError`. A non-zero exit, `OSError` or `SubprocessError` gives `None`. Tests cover the working tree, branch and failure cases. |
| 2 | Met | `specdesk/queue.py:173` takes the verdict from `report_text`. `test_the_verdict_of_a_report_only_on_the_branch_is_listed` covers a branch report and no report. |
| 3 | Met | `specdesk/api.py:189`, tested by `test_one_task_comes_with_the_report_of_its_branch`. |
| 4 | Met | `specdesk/pullrequest.py:68-87`. The parametrized test covers a spec issue, the first of two matches, any case, an explicit override and no issue. |
| 5 | Met | The only git command in `report_text` is `show`. The pull request flow's own commands are unchanged. |
| 6 | Met | `test_queue.py` and `test_api_tasks.py` replace `subprocess.run` automatically, and `test_pullrequest.py` injects `FakeRun`. I searched the other tests and saw none that reaches the new `git show` path with a real git. |

## Scope and project rules
- No file on the "Do not touch" list changed. `Docs/Reports/jobbase-034.txt` holds only the base commit hash.
- The README sentence and decision 36 are present. Decision 36 also records which notes in entries 33 and 35 it replaces.

## Non-blocking notes
- **Polling cost:** every task listing, including the one in `queue_task`, starts one `git show` per task without a working tree report, with no timeout. A hung git would hang that request. The spec asks for no timeout, and both the report and decision 36 disclose this.
- **Untested branch:** no test covers a report that exists but cannot be read (`specdesk/queue.py:152-153`), where the result should be `None` without calling git.
- **Invisible character:** `specdesk/queue.py:159` has a literal byte order mark inside `removeprefix(...)`. Writing it as `"\ufeff"` would stop an editor or a later edit from silently losing it.
- **Real git not tried:** the tests use fakes only, as the report says. `Docs/Reports/NNN.md` in `git show` resolves from the repository root, so it assumes `--project` is that root.
- **Audit finding:** the report has no `Stats:` line. This is a soft finding and does not affect any criterion.
