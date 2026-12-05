Review: PASS

All seven acceptance criteria are met by the code, and each has its own test in `tests/test_api.py`. I did not run the tests or the build because this review is read-only. The "34 passed" figure and the earlier failing run are the report's claims.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | Met | `send_message` stores the user message before building the stream. `_answer` passes the prompt and `store.session(id)` to the runner and emits `text` events, then `done` with `session_id` and `cost_usd`. The test checks what was stored at the moment of the call. |
| 2 | Met | The text parts are joined into one `assistant` message and the session id is saved. The test checks that the second turn resumes with it. |
| 3 | Met | `usage` events are forwarded with their numbers and recorded by `_record`, with the `result` cost on the last row. The rows are written when the turn ends. |
| 4 | Met | `ClaudeError` produces `event: error` and returns before any assistant message or session is saved. |
| 5 | Met | Blank text gives 422 before anything is stored. An unknown id, including `10**30`, gives 404 and the runner is not called. |
| 6 | Met | The session is read and written per conversation, and the test interleaves two conversations. |
| 7 | Met | The endpoint returns the latest windows and `total_cost()`. The test covers the empty state and the sum over three turns. |

The four endpoints and the `create_app` signature match the spec. `stream.py`, `runner.py`, `store.py` and their tests are not in the diff. `docs/DECISIONS.md` only has entry 7 appended, and it matches the code. `fastapi` is already a declared dependency, and the verify command in `spec-forge.json` supplies `pytest` and `httpx`.

## Audit findings
- **`docs/Reports/jobbase-004.txt` outside scope:** it holds only the base commit hash, and tasks 001 to 003 have the same kind of file. It looks like a workflow artifact, so it is not a problem.
- **No `Stats:` line in the report:** this is a report format gap and does not affect the code.

## Non-blocking notes for later tasks
1. **The `is_error` message can be overwritten** (`specdesk/api.py`, `_answer`). If the real runner yields an `is_error` result and `claude` then exits non-zero, `run_turn` raises `ClaudeError`. `error = str(failure)` then replaces the result's text, so the user could see "claude exited with code 1: …" instead of the actual reason, such as a usage limit. The cost is still counted. I did not check how the real `claude` exits in this case, and no test covers the two together. Keeping the first error (`error = error or str(failure)`) would fix it.
2. **Client disconnect** (`specdesk/api.py`, the comment on the `finally` block). The installed Starlette `StreamingResponse` does not explicitly close a synchronous generator when the client goes away. The `finally` block, and stopping the `claude` process, therefore appear to depend on the generator being garbage-collected. A cost not yet reported by a `result` event is not recorded. The comment "also when the turn fails or the client goes away" promises more than any test shows. The report does list disconnect as untested, so this should be tested when the real runner is wired in.
3. **Gaps the report already lists:** concurrent sends to one conversation, and non-`ClaudeError` failures ending the stream without an `error` event. Neither is required by this spec.
