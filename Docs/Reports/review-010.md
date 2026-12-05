Review: PASS

I found no blocking defects. All 8 acceptance criteria are met by reading the code against `specdesk/api.py`, `intake.py` and `store.py`. This was a read-only review: I ran no tests, browser or script, so the reported "124 passed" is unverified.

## Criteria
| N | Result | Basis |
|---|---|---|
| 1 | met | `addQuestions` builds an `ol` with one input per question and "Send answers". It sends `1. ...` lines through `run` and `sendMessage`. |
| 2 | met | The panel sets the `<pre>` with `textContent`, lists any problems, and keeps Approve disabled while there are some, including after `setBusy(false)`. |
| 3 | met | The endpoints and the `draft_id` body match the API. The written path and the server's `detail` go to the status area. |
| 4 | met | `loadDraft` treats 404 as "no draft" and shows the panel only for status `draft`. |
| 5 | met | Every `fetch` goes through `reached`. After an unreachable action, `run` skips the refresh. If only the refresh fails, it stops at the first request, so one message appears. |
| 6 | met | I saw no `innerHTML` or similar in the file, and the existing whole-file test covers it. |
| 7 | met | `start.ps1` passes `--project` and `--port`, with the required defaults, and a text test checks this. |
| 8 | met | The old and new ids are all present. |

The Python modules and their tests are untouched. `DECISIONS.md` has entry 13. The roadmap ticks 006 to 009 and leaves 010 open, which fits the NEEDS-EYES status.

## Non-blocking findings
1. **Project files can shadow server imports** (`scripts/start.ps1:13`). `python -m` puts the current directory on `sys.path` ahead of `PYTHONPATH`, and the script keeps the caller's directory. If you start it from a project with a top-level `uvicorn.py`, `fastapi/` or `shlex.py`, Python imports that file instead of the real module, so the server can fail to start or run the project's code. Setting `$env:PYTHONSAFEPATH = "1"` around the call, and restoring it afterwards, should prevent this and leaves the tested command text unchanged. `claude` and its child processes would inherit the variable.
2. **Question forms stay active after sending** (`specdesk/static/index.html:106`). A second click on an old "Send answers" button sends the same answers again as a new message, which costs another model turn.
3. **A dropped stream still shows the browser's raw error** (`specdesk/static/index.html:269`). `reader.read()` isn't translated. This isn't a failed `fetch`, so criterion 5 holds, and the report and decision 13 disclose it. It still falls short of the goal of readable connection errors.
4. **Tests only check text.** They show that the expected code is present, not that it behaves correctly. This is what the spec asked for.
5. **The report has no `Stats:` line** (audit, soft).

## Still open for a person
These are the report's "Left to do" items:
- Try the page in a browser.
- Run `start.ps1` with and without `-Project`.
- Run the phase 1 gate with the real `claude`, including the `.cmd` wrapper risk carried over from report 009.

Passing this review doesn't show that the phase 1 gate is met.
