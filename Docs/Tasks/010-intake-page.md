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
