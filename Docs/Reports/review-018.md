Review: PASS

Task 018 meets all five acceptance criteria. I found no blocking defect. This was a read-only review of the diff against `0f12544`, so I did not run the tests. The reported "243 passed" and the earlier failing run are unverified.

## Criteria
| # | Result | Evidence |
|---|---|---|
| 1 | Met | `specdesk/queue.py:146-157` creates `inbox` if needed, creates `NNN.run` empty with exclusive mode and returns the path. `test_queuing_writes_an_empty_run_file_and_creates_the_inbox` covers both a missing and an existing inbox. |
| 2 | Met | `queue.py:139-150` raises all four reasons, and the status comparison ignores case. The parametrized refusal test also checks that nothing was written, and a separate test covers `ToDo` with a finished agent. |
| 3 | Met | The number must fully match `[0-9]{3}`, and the file name comes from the task found. The test covers `../x`, a backslash variant, a trailing newline and `1000` with a matching spec, and compares the whole temporary tree. |
| 4 | Met | `specdesk/api.py:292-298` returns 202 with `{"queued": "NNN"}`, 404 for `unknown-task`, 409 for the other reasons, and 404 without a project folder. API tests cover 202, `unknown-task`, `not-todo`, `agent-busy` and both no-folder cases. `already-queued` is covered under criterion 5. |
| 5 | Met | `test_queuing_twice_is_refused_the_second_time`. |

## Scope and project rules
- The diff stat shows only in-scope files plus the report and jobbase file. No "Do not touch" file changed.
- `docs/DECISIONS.md` entry 21 has context, decision and consequence, and says it replaces the "writes nothing" note in entry 19.
- The README documents the route.
- The new tests use temporary projects, with no real model or spec-forge run.
- The queue stays file-based.

## Notes (not blocking)
1. **Cross-site POST (for the owner to decide):** `api.py:292` takes no body and I found no origin check in `specdesk/`. A web page open in the owner's browser can POST to the local server and start any `todo` task, and the numbers are easy to guess. That starts an agent job the owner did not ask for. The spec does not require protection, and both the report and entry 21 disclose the gap. It is worth a follow-up task, ideally before the page gets a run button, such as requiring a custom header or checking `Origin`.
2. **Several tasks can be queued while the agent is idle:** another task's pending `.run` file does not block queuing. This matches the spec, which defines busy as `agent_state` saying `running`, and it is disclosed.
3. **Filesystem errors give a 500:** if `inbox` exists as a file, or the folder cannot be written, the `OSError` from `queue.py:151-153` is not turned into a `QueueError`. The spec defines no reason for this case.
4. **Untested race branch:** no test reaches the `FileExistsError` path at `queue.py:154-156`. The code reads correctly.
5. **Test-first evidence:** the report says the API tests were not seen failing on their own, because the earlier run stopped at the `QueueError` import. From the diff, the route did not exist before, so their expected status codes or `detail` values could not have been returned.
6. **Audit (soft):** the report has no `Stats:` line.
7. **Session note:** the report says the builder ran some read-only shell commands besides the test command, and that one later command was refused. The diff shows nothing that follows from either.
