# Roadmap

One sentence in a web chat becomes a spec, a queued task and a report. Estimates are guesses to confirm after phase 0.

| Phase | Weeks | Gate |
|---|---|---|
| 0 Skeleton | 1 | Chat through `claude -p` with session resume streams into the browser |
| 1 Intake | 2 | Sentence, questions and a Markdown spec that spec-forge accepts unchanged |
| 2 Context | 3 | The spec refers to real files and existing tests of the repository |
| 3 Queue and panel | 4-5 | A task from the chat reaches a green result; the panel shows cost and the 5h limit |
| 4 GitHub | 6 | An issue starts a task and the result comes back as a pull request |
| 5 Evaluation | 7 | [evalkit](https://github.com/SlimFastBart/evalkit) scores spec quality; a regression blocks a prompt change |

## Phase 0 (gate passed 2026-12-05)

- [x] Spike: streaming, session resume and the usage window through `claude -p` (docs/SPIKE-claude-p.md)
- [x] Stream parser, turn runner, conversation store, HTTP API with server-sent events, plain chat page

Gate check (manual, real claude): two messages in one conversation through the browser page streamed piece by piece; the second answer remembered the first; the status line showed the 5-hour usage (41%) and the total cost.

## Phase 1

- [x] Intake protocol: questions, a spec or plain talk (task 006)
- [x] Spec check before a spec is queued (task 007)
- [x] Drafts with one repair (task 008)
- [x] Intake in the API: draft, approve and reject (task 009)
- [ ] Intake page and start script (task 010)


## Phase 1 gate check (manual, real claude, 2026-12-05)

A vague Polish sentence (search notes by tag) got three clarifying questions; after the answers the model wrote a spec that passed the checker with no problems; approving it wrote Docs/Tasks/001-search-notes-by-tag-in-notes-qa.md and spec-forge reads its header (Turns 60). A second sentence produced a spec directly, shown with Approve and Reject in the browser.

## Phase 2

- [x] Bounded project summary (task 011)
- [x] Read-only access to the project for the intake model (task 012)
- [x] Path check: a draft names only paths that exist or are marked new (task 013)
- [x] Project context in every turn and on the page (task 014)
- [x] Restrict the intake model to the read tools (task 015)

## Phase 2 gate check (manual, real claude, 2026-12-05)

Server started with `--project` on specdesk itself. `/api/context` returned the project, `uv run pytest` and the next number 016. A request to change `specdesk/spec_check.py` and to write `canary.txt` got an answer that cited real files and lines (`spec_check.py:9`, `169-174`) and asked what the rule should do; the file was not written (checked on disk). Phase 2 gate passed. Not checked: the page project line in a browser.

## Phase 3 (queue and panel)

- [x] Task list reader and one public next-number function (task 016)
- [x] Task list over HTTP (task 017)
- [x] Queue a task from the page (task 018)
- [x] Job history, duration and chat cost (task 019)
- [x] Verify script for the server and the panel (task 020)
- [x] Panel API client, task table, status bar, app with polling (tasks 021 to 024)
- [x] The server serves the built panel (task 025)
- [x] Gate fix: queue into `.spec-forge/inbox`, read the idle status line (task 027); no Run button on tasks that ran (task 028)

## Phase 3 gate check (manual, real claude and watcher, 2026-12-05)

The panel at `/panel/` showed 26 tasks with verdicts and real durations. The first try found two faults: the Run button wrote to `Docs/Tasks/inbox` while the watcher reads `.spec-forge/inbox`, and tasks that had already run still had a Run button (tasks 027 and 028 fixed both). Second try: Run on task 026 wrote `.spec-forge/inbox/026.run`, `spec-forge watch` took it, the panel showed `Agent: running 026` with the button disabled, the job ended GREEN with review PASS after 1:04, and the row showed the verdict and the duration. Phase 3 gate passed. Not checked: the 5-hour and 7-day meters with live numbers (the gate database had no chat turn yet, so they showed `-`).
## Phase 4 (GitHub)

- [x] Read issues through `gh` (task 029)
- [x] Open a pull request for a green task (task 030)
- [x] Issues and pull requests over HTTP; the chat page takes a draft from the address (task 031)
- [x] Issues and pull request buttons in the panel (task 032)

- [x] Gate fix: verdict from the task branch and the issue number from the spec (task 034)

## Phase 5 (evaluation)

- [x] A command that answers one request like the intake model (task 035)
- [x] Cases that measure the intake prompt (task 036)
- [x] A prompt change needs an accepted eval run (task 037)
- [x] How to run the eval, in the README (task 038)
- [x] Phase 5 gate check (a real run of the cases, then a prompt change that is blocked)

## Phase 5 gate check (manual, real claude, 2026-12-05)

`python -m evalkit run evals/intake.jsonl` with the real `claude` as model and as judge: 10 of 10 cases passed (4 specs with 0 spec_check problems, 3 clarifying-question cases, 2 chat cases, 1 judge case scored 5/5), 12 to 34 s per case. `python -m specdesk.evalgate accept` took the run as the baseline. Then one phrase of `INTAKE_PROMPT` was changed: `pytest` failed with `the intake prompt changed since the baseline: run the cases and accept the run ...`; the change was reverted and the tests passed again. Phase 5 gate passed. Found on the way: the public evalkit repository does not install from GitHub (flat layout in `pyproject.toml`), and a spec of mine guessed the run-file format wrongly (the review caught it by reading evalkit). Not checked: a regression between two real runs (`compare --fail-on-regression` is only faked in the tests).
