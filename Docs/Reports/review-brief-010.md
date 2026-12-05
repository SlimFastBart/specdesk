# Review brief for task 010
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 54d8bb03713d3f0b60f579f9ad88fef593e3d6ef (git diff 54d8bb03713d3f0b60f579f9ad88fef593e3d6ef...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-010.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/010.md          |  43 +++++++++++++
 Docs/Reports/jobbase-010.txt |   1 +
 README.md                    |  19 +++++-
 docs/DECISIONS.md            |  12 ++++
 docs/ROADMAP.md              |   8 +++
 scripts/start.ps1            |  17 +++++
 specdesk/static/index.html   | 143 ++++++++++++++++++++++++++++++++++++++-----
 tests/test_page.py           |  82 +++++++++++++++++++++++++
 8 files changed, 308 insertions(+), 17 deletions(-)
```

## Spec
```
# Task 010: the intake page

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Show questions and spec drafts in the chat page, let the user approve or reject a draft, and make connection errors readable. Tasks 001 to 009 exist and are merged. This is the gate of phase 1 (docs/ROADMAP.md): a sentence in the chat becomes a spec file that spec-forge accepts unchanged.

## Scope
- `specdesk/static/index.html`: the changes below (still one self-contained file, no build step, no external scripts)
- `scripts/start.ps1` (new): starts the server for a project (parameters `-Project` and `-Port`, defaults the current directory and 8000)
- `tests/test_page.py`: new tests; keep the existing ones passing
- `README.md`: the intake flow in a few lines, and the start script
- `docs/ROADMAP.md`: add a section for phase 1 with these items as unticked tasks and tick the items of tasks 006 to 010 once they are done; no other change
- `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule)

## Do not touch
- the Python modules and their tests

## Acceptance criteria
1. A `questions` event is shown as a numbered list in the message list with one text input per question and a button "Send answers"; sending composes one user message from the numbered answers (`1. ...`, one per line) through the normal send path.
2. A `spec` event opens a spec panel with the Markdown (shown as plain text in a `<pre>`, set with `textContent`), the problems as a list when there are any, and the buttons Approve and Reject; Approve is disabled while there are problems.
3. Approve calls `POST /api/conversations/{id}/draft/approve` with the draft id and shows the written path; Reject calls the reject endpoint and hides the panel; both show errors from the server in the status area.
4. Opening a conversation loads its newest draft with `GET /api/conversations/{id}/draft` (when it is still `draft`, the panel is shown again).
5. A failed `fetch` (server not reachable) shows one message "Server not reachable. Start it with python -m specdesk" instead of the browser's raw error, once per failed attempt and never one per queued message.
6. Nothing from the model or the server is assigned with `innerHTML`; a test still checks this over the whole file.
7. `scripts/start.ps1` calls `python -m specdesk` with `--project` and `--port`; a test checks the script text (no PowerShell needed).
8. All ids of the old page keep working (`input`, `send`, `messages`, `conversations`, `usage`) and the new ones exist: `spec-panel`, `spec-text`, `spec-problems`, `approve`, `reject`.

## Tests
Each criterion has its own test in `tests/test_page.py`; the page is checked as text.

```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES

The tests pass, but they read the page and the start script as text: neither has been run. Someone has to try both.

| N | criterion | test |
|---|---|---|
| 1 | `questions` shows a numbered list with inputs and "Send answers", which sends one numbered message through the normal send path | `test_questions_are_numbered_inputs_sent_as_one_message` |
| 2 | `spec` opens the panel with Markdown in a `<pre>`, the problems, Approve and Reject; problems disable Approve | `test_a_spec_opens_the_panel_with_problems_blocking_approval` |
| 3 | Approve and Reject call their endpoints; the written path and server errors show in the status area | `test_approve_and_reject_call_the_server_and_report_in_the_status_area` |
| 4 | Opening a conversation shows its newest draft when it is still `draft` | `test_opening_a_conversation_loads_its_open_draft` |
| 5 | A failed `fetch` shows one readable message per attempt | `test_an_unreachable_server_is_reported_once` |
| 6 | Nothing is assigned with `innerHTML`, checked over the whole file | `test_page_never_inserts_text_as_html` (existing) |
| 7 | `scripts/start.ps1` calls `python -m specdesk` with `--project` and `--port` | `test_start_script_passes_project_and_port` |
| 8 | Old ids keep working and the new ids exist | `test_page_has_the_old_and_the_new_ids`, `test_page_has_the_chat_elements` |

## Changed files
- `specdesk/static/index.html` (questions, spec panel, status area, readable connection errors, server error details)
- `scripts/start.ps1` (new)
- `tests/test_page.py` (seven new tests)
- `README.md` (intake flow, start script, `--project`)
- `docs/ROADMAP.md` (phase 1 section; tasks 006 to 009 ticked)
- `docs/DECISIONS.md` (entry 13 appended)
- `Docs/Reports/010.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 124 passed, 2 warnings (deprecation notices from FastAPI and
Starlette). Before the page and script changes, the same command gave 7 failed (the new tests), 117 passed.
Criterion 6 has no new test: the existing one already covers the whole file and passed before and after.

## Left to do
1. Try the page in a browser: questions and "Send answers", a spec with and without problems, Approve, Reject, reopening
   a conversation with a draft, and sending with the server stopped.
2. Run `scripts/start.ps1` from another project directory, with and without `-Project`.
3. Phase 1 gate, with the real `claude`: a sentence in the chat becomes a spec file that spec-forge accepts unchanged.
   Report 009 names a risk here: if `claude` on Windows is a `.cmd` wrapper, the multi-line system prompt is likely to be
   cut and `--resume` lost.
4. After 1 and 2, tick task 010 in `docs/ROADMAP.md`.

Limits (see decision 13):
- Question inputs are not rebuilt when a conversation is reopened; answer in the message box then.
- A connection lost in the middle of a streamed answer is not a failed `fetch`, so it still shows the browser's own error.
- `start.ps1` leaves `specdesk.db` and the directory `claude` runs in at wherever it is called from.

```
