# Review brief for task 005
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 172e099389ab11a9fd348bb105264f86e35c3fe3 (git diff 172e099389ab11a9fd348bb105264f86e35c3fe3...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-005.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | scope | docs/Reports/jobbase-005.txt changed outside the spec's scope | new file outside the folders where new files are fine |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 README.md                    |   4 +
 docs/DECISIONS.md            |   8 ++
 docs/ROADMAP.md              |   2 +-
 docs/Reports/005.md          |  39 +++++++++
 docs/Reports/jobbase-005.txt |   1 +
 specdesk/__main__.py         |  56 ++++++++++++
 specdesk/api.py              |   8 +-
 specdesk/static/index.html   | 204 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_main.py           |  95 ++++++++++++++++++++
 tests/test_page.py           |  56 ++++++++++++
 10 files changed, 471 insertions(+), 2 deletions(-)
```

## Spec
```
# Task 005: the chat page and the start command

Status: todo   Model: sonnet   Turns: 60

## Goal
Make it usable: a plain web page that chats and streams, and a command that starts the server. Tasks 001 to 004 exist and are merged. This is the gate of phase 0 (docs/ROADMAP.md): a chat through `claude -p` with session resume streams into the browser.

## Scope
- `specdesk/static/index.html` (new): one self-contained file (no build step, no external scripts or fonts) with the chat UI
- `specdesk/__main__.py` (new): `main(argv: list[str] | None = None) -> int` that starts uvicorn; options `--host` (default `127.0.0.1`), `--port` (default 8000), `--db` (default `specdesk.db`), `--claude-cmd` (default `claude`, split with `shlex.split`), `--cwd` (default the current directory)
- `specdesk/api.py`: `GET /` serves the page
- `tests/test_page.py`, `tests/test_main.py` (new); update `README.md` with the run command; in `docs/ROADMAP.md` tick the last item of phase 0
- `docs/DECISIONS.md`: append an entry when the task makes a design decision (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/runner.py`, `specdesk/store.py` and their tests

## Acceptance criteria
1. `GET /` returns the page with status 200 and `text/html`.
2. The page has a message box, a send button, a message list, a conversation list and a status line for usage; each has an `id` that a test finds in the HTML (`input`, `send`, `messages`, `conversations`, `usage`).
3. The page sends messages with `fetch` to `/api/conversations/{id}/messages` and reads the response body as a stream (`ReadableStream` reader), appending each `text` event to the open assistant message as it arrives; a test checks the HTML contains the fetch call and the reader loop.
4. The status line shows the 5-hour usage as a percentage and the total cost, taken from `usage` events and `GET /api/usage`; `error` events are shown in the message list.
5. The page escapes everything it inserts (it uses `textContent`, never `innerHTML` with model text); a test checks the HTML does not assign model text to `innerHTML`.
6. `main` builds the app with a real `Store` on `--db` and the real runner with `--claude-cmd` and `--cwd`, and starts uvicorn on `--host`/`--port`; tests call `main` with uvicorn replaced by a fake (inject it as a parameter) and check the values passed. `--host` other than `127.0.0.1` or `localhost` prints a warning on stderr that the app is for local single-user use.
7. `python -m specdesk --help` works and mentions that the app uses the signed-in `claude` and no API key.

## Tests
Each criterion has its own test; the page is only checked as text (no browser needed).

```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES

All tests pass, but the page's JavaScript has never run: the tests read the page as text, and no browser or live `claude`
was used. The phase 0 gate (a chat streams into the browser) needs one manual check.

| N | criterion | test |
|---|---|---|
| 1 | `GET /` returns the page with status 200 and `text/html` | `test_root_serves_the_page` |
| 2 | Message box, send button, message list, conversation list and usage status line have their ids | `test_page_has_the_chat_elements` |
| 3 | Messages sent with `fetch`; the answer is read with a stream reader and `text` events are appended as they arrive | `test_page_streams_the_answer_with_a_reader` (text check) |
| 4 | Status line shows 5-hour percentage and total cost from `usage` events and `GET /api/usage`; `error` events are listed | `test_page_shows_usage_cost_and_errors` (text check) |
| 5 | Inserted text is escaped: `textContent`, no `innerHTML` | `test_page_never_inserts_text_as_html` |
| 6 | `main` builds the app with `Store` on `--db` and the real runner with `--claude-cmd` and `--cwd`, starts the server on `--host`/`--port`, warns for a non-local host | `test_main_builds_the_app_from_the_options` (fake `claude` script), `test_main_defaults`, `test_main_warns_about_a_host_that_is_not_local` |
| 7 | `python -m specdesk --help` works and mentions the signed-in `claude` and no API key | `test_help_runs_as_a_module_and_names_the_model_access` |

## Changed files
- `specdesk/static/index.html` (new)
- `specdesk/__main__.py` (new)
- `specdesk/api.py` (`GET /`)
- `tests/test_page.py`, `tests/test_main.py` (new)
- `README.md` (run options)
- `docs/ROADMAP.md` (last item of phase 0 ticked)
- `docs/DECISIONS.md` (entry 8 appended)
- `docs/Reports/005.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 44 passed, 2 warnings in 6.28s, on Windows.
Both warnings are deprecation notices raised inside FastAPI.
Before `specdesk/__main__.py` existed, the run failed at collection with `ModuleNotFoundError`. On the first run with the
implementation, two page tests failed because their text patterns were wrong; the patterns were corrected, not the page.

## Left to do
- Manual check: run `uv run python -m specdesk`, open http://127.0.0.1:8000 and send two messages in one conversation.
  Expected: the answer appears piece by piece, the second answer remembers the first, the status line shows a percentage
  and a cost, and the browser console has no errors. If this fails, untick the last item of phase 0 in `docs/ROADMAP.md`.
- `--claude-cmd` is split with `shlex.split` as specified, so a Windows path with backslashes is mangled; use forward slashes.
- Still open from task 004: two browser tabs can send to one conversation at the same time; a client that disconnects
  mid-answer is not tested.

```
