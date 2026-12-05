# Decisions

## 1. Model access is the `claude` command line tool, not the API
Context: the owner wants chat tokens to come out of the same subscription window as the agents.
Decision: the backend runs `claude -p` with `--output-format stream-json` and resumes sessions with `--resume`.
Consequence: no API key; the 5-hour window is shared with every agent, so the panel shows it and the queue respects it.
Local, single-user use only; sharing the app on one subscription is not allowed.

## 2. Stack
Context: portfolio project for AI engineer roles.
Decision: Python with FastAPI and SQLite on the server; React with TypeScript for the panel (phase 3).
Consequence: phase 0 uses one plain HTML page with no build step, to prove streaming before any front-end tooling.

## 3. Tests never call a real model
Decision: tests use a fake `claude` script or an injected turn runner.
Consequence: the suite is fast and free; the feasibility of the real tool is covered by docs/SPIKE-claude-p.md.

## 4. The stream parser is lenient
Context: the output of `claude -p` mixes the events we need with noise (hooks, other message types), and its format is not ours to control.
Decision: `parse_line` never raises; unknown or invalid lines give `None`, and a field of the wrong type takes its default.
Consequence: a format change in the tool shows up as missing text or usage, not as a crash, so callers must handle a turn that ends without them.

## 5. A turn is a blocking generator with helper threads and a hard deadline
Context: events must arrive while `claude` runs, a full pipe must not stall it, and a hung turn must end on Windows and POSIX.
Decision: `run_turn` is synchronous; threads write stdin, read stdout into a queue and drain stderr. The loop waits on the queue
until the deadline, then kills the process tree (`taskkill /T` on Windows, its own process group elsewhere). A caller that
closes the generator early kills the tree too.
Consequence: async callers must run it in a thread. The deadline includes time the caller spends between events. On Windows,
a child left behind by a `claude` that has already exited cannot be found by `taskkill`: the turn times out, the child survives.

## 6. The store is one SQLite connection behind a lock
Context: the web server calls the store from several threads, and `":memory:"` gives every new connection its own empty database.
Decision: `Store` opens one connection with `check_same_thread=False` and a lock around every use; each write is its own transaction.
Order is by row id, not by timestamp. `set_session`, like `add_message`, raises `KeyError` for an unknown conversation;
`messages` and `session` give an empty result.
Consequence: store calls run one at a time, which is enough for a single local user. Nothing deletes rows, so ids keep increasing.
There is no schema version: a later change to a table needs its own migration.

## 7. A turn is saved only when it succeeds, its usage always
Context: the HTTP API streams an answer while `claude` runs, and a turn can fail after it has produced text and spent money.
Decision: the assistant message and the session id are saved after the runner finishes without error. A `result` marked
`is_error` counts as a failure like `ClaudeError`: `event: error`, nothing saved but the user message. A turn without text
saves no assistant message. Usage rows are written when the turn ends, however it ends, with the turn's cost on its last row;
a turn with a cost but no usage event repeats the latest known windows.
Consequence: a failed turn leaves a user message without an answer, and the next message resumes the last successful session.
A turn that fails before its `result` event adds no cost, because the cost is only known from that event.
