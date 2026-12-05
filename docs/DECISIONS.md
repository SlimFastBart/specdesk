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
