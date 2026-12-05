Review: PASS

Task 017 meets all four acceptance criteria. I found no blocking defects. I reviewed the diff against `ef949e7` and read `specdesk/api.py` and `specdesk/queue.py`. I ran no tests, so the test results below are the builder's own.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | Met | `GET /api/tasks` (`specdesk/api.py:278`) returns `asdict` of every `Task`, so all fields are present and `None` becomes `null`. `list_tasks` sorts by number. `project()` returns 404 for a missing project folder. The tests cover field values, order (specs written out of order) and both no-folder cases. |
| 2 | Met | `specdesk/api.py:282-290` accepts only `[0-9]{3}` with `fullmatch`, then looks the number up in `list_tasks`. Spec and report paths are built from the task found, not from the input. The traversal test covers encoded forms of `../x` and `001/../../x` and asserts that `Path.read_text` is never called. Tests also cover an unknown number and a report that is present or absent. |
| 3 | Met | `GET /api/agent` returns `asdict(agent_state(...))`. Tests cover the unknown and running states and 404 without a folder. |
| 4 | Met | `_file_text` and `queue._read` both use `errors="replace"`. The test writes bad bytes to both the spec and the report and expects 200 with replacement characters. |

## Scope and project rules
- The code, test and doc changes are within Scope. The other two files in the diff are the report and the job base file under `Docs/Reports/`. No "Do not touch" file changed.
- `docs/DECISIONS.md` entry 20 has context, decision and consequence, including the limit for tasks numbered 1000 or higher and the handling of duplicate numbers.
- `README.md` had no route list according to the report. The new "Routes" section lists only the three new routes, which is reasonable.
- The new tests use a temporary project and pass no turn runner, so no model can be called.

## Notes (none blocking)
- **Missing `Stats:` line:** the audit flagged this as soft. It does not affect the code or the criteria.
- **Instruction breach:** the report says the builder ran read-only shell commands although told to run only the test command. It disclosed this, and I saw nothing in the diff that suggests those commands changed anything.
- **Test results:** the report gives 219 passed, and 11 failed with 208 passed before the implementation. I did not reproduce either run.
- **Possible edge case, from reading the code only:** a `.spec-forge/events.jsonl` line with an unpaired surrogate escape such as `"\ud800"` in `time` would pass through `queue._job_times`. It would probably cause a 500 when the response is encoded. This is not the bad-bytes case in criterion 4, the parsing is in `queue.py` (off limits for this task), and spec-forge is unlikely to write such a value.
- **Small duplication:** `/api/context` (`specdesk/api.py:270-271`) repeats the check now in `project()`. Leaving it alone keeps this change narrow.
