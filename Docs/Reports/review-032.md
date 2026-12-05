Review: PASS

# Review of task 032: issues and pull request buttons in the panel

I read the diff from `d402c12` to `HEAD`, the changed source files, `specdesk/api.py`, `specdesk/pullrequest.py` and `panel/src/usePolling.ts`. I did not run tests or a build (read-only), so the report's "363 Python tests, 33 panel tests, type check and panel build" is unverified by me.

## Acceptance criteria

| # | Result | Evidence |
|---|---|---|
| 1 | Met | `panel/src/api.ts:40-54` uses the routes and JSON shapes in `specdesk/api.py`. The new api test checks the paths, methods, bodies, mapping and errors. |
| 2 | Met | `panel/src/IssueList.tsx` shows `#number`, title, label chips, `Make a spec` and `No open issues`. Both cases are tested. |
| 3 | Met | `panel/src/TaskTable.tsx:51-57` shows the button only on `GREEN` and disables it while `agentBusy`. The test covers `null`, `GREEN`, `NEEDS-EYES`, `RED`, disabled and a single call. |
| 4 | Met | `panel/src/App.tsx:68-84` and `:107-115`. The test checks the link and the exact encoded address, including `#`, `&`, `+`, `%` and a newline. The chat page reads the draft with `URLSearchParams` on the hash. |
| 5 | Met | Issues load apart from the poll. Their error stays in the alert after later successful polls, and `Issues not available` shows. This is tested. |
| 6 | Met | The new tests inject a fake `fetch`, pass a fake api or only render props. |

## Scope and rules
- The diff of the "Do not touch" paths is empty. The other changes outside the Scope list are the report and `jobbase-032.txt`.
- `docs/DECISIONS.md` has entry 35, and the phase 4 items in `docs/ROADMAP.md` are ticked, with the manual gate check marked as still to do.
- The changed selector in `TaskTable.test.tsx` (`td:last-child` to `td:nth-child(6)`) still checks the same action cell. It does not weaken the test.
- Sending `{}` when the issue is omitted is a sound reading of "no body field": the route requires a JSON body, and there is no `issue` field in it.

## Findings (none blocking)
1. **No in-progress state on `Pull request`** (`panel/src/App.tsx:77-84`). The push and `gh pr create` can take a while, and the button stays enabled. A second click sends a second request, which can put a `pr-failed` alert next to the link from the first. With two different tasks clicked quickly, the link shown is whichever request finishes last.
2. **Action errors are short-lived** (`panel/src/App.tsx:52`, `:73`, `:82`). The next successful poll, at most about 5 seconds later, clears a pull request or `Make a spec` error. This follows the existing behaviour for `Run`, but a `push-failed: …` message can be gone before it is read.
3. **No loading text for issues** (`panel/src/App.tsx:115`). The issues section is empty until `gh` answers, and stays empty if `gh` hangs.
4. **Audit note:** the report has no `Stats:` line (soft). It does not affect the code.

## Open for the owner
The report says the panel was not tried in a browser, the default `navigate` has no test, and the phase 4 gate check (a real issue to a real pull request) has not been done.
