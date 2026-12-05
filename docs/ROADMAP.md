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

