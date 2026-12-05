# specdesk

A local web chat that turns one sentence into a spec and queues it for a coding agent
([spec-forge](https://github.com/SlimFastBart/spec-forge)). It talks to the model through the `claude` command line
tool on your own account, with no API key, and shows cost and the 5-hour usage window next to the conversation.

Status: phase 0 (feasibility spike and walking skeleton). See [docs/ROADMAP.md](docs/ROADMAP.md).

Built by a coding agent from written specs (`Docs/Tasks`), each task verified, reviewed and merged on its own.
Single-user and local by design: it runs on your machine and uses your own signed-in `claude`.

## Run

    uv run python -m specdesk          # http://127.0.0.1:8000

Needs `uv` and a signed-in `claude`.

Options: `--host`, `--port`, `--db` (SQLite file, default `specdesk.db`), `--claude-cmd` (default `claude`),
`--cwd` (directory `claude` runs in) and `--project` (project that approved specs are written to, default current).
`--claude-cmd` is split like a POSIX shell line, so on Windows write paths in it with forward slashes.

On Windows, this starts the server for a project (defaults: the current directory and port 8000):

    path\to\specdesk\scripts\start.ps1 -Project C:\path\to\project -Port 8000

`specdesk.db` is created in, and `claude` runs in, the directory you call the script from.

## Panel

The task queue, agent state and usage in the browser. Build it once in `panel/`:

    npm ci
    npm run build

The server then shows it at `/panel/` (http://127.0.0.1:8000/panel/); the chat page links to it. The server looks for
`panel/dist` when it starts, so restart it after the first build. For development, run `npm run dev` in `panel/` next to
the server on port 8000.

The panel shows the task queue.

## Evaluating the intake prompt

Run the cases with [evalkit](https://github.com/SlimFastBart/evalkit); every real run uses your `claude` account:

    python -m evalkit run evals/intake.jsonl --model-cmd "python -m specdesk.evalmodel" --out runs

Accept a run as the new baseline:

    python -m specdesk.evalgate accept runs/<run>.json

Check the baseline:

    python -m specdesk.evalgate check

`pytest` fails with the message of `check` when `specdesk/intake.py` changed `INTAKE_PROMPT` and the baseline did not
follow.

## Intake

1. Type one sentence about what you want.
2. If questions come back, fill in the answers and press "Send answers".
3. A spec draft opens in a panel, with any problems the check found. Approve is available when there are none.
4. Approve writes the spec to `<project>/Docs/Tasks/NNN-<slug>.md`; Reject discards the draft.

## Project context

Every turn sends the model a summary of the `--project` folder: its layout, test command, specs with the next number,
and the first lines of its `CLAUDE.md`. It is built anew each turn, so new files show up. The page shows the project
name, the test command and the next spec number above the message box.

## Routes

The queue of the `--project` folder as JSON; each answers 404 without a project folder.
A report that is not in the working tree is also read from the task's branch `task/NNN`.

- `GET /api/tasks`: every task in `Docs/Tasks`, in number order
- `GET /api/tasks/{number}`: one task (three-digit number) with the text of its spec and report
- `GET /api/agent`: what spec-forge's agent is doing
- `GET /api/history`: the latest 20 job runs, newest first, with duration, outcome and exit code
- `POST /api/tasks/{number}/run`: queue a `todo` task by writing `.spec-forge/inbox/NNN.run` inside the project, where
  the spec-forge watcher takes its jobs; answers 202, 404 for an unknown task, or 409 with `not-todo`, `already-queued`
  or `agent-busy`
- `POST /api/tasks/{number}/pr` with `{"issue": 12}` or `{}`: push the branch of a green task and open a pull request,
  which closes the issue when one is given; answers 201 with `url`, 404 with `unknown-task` or `no-branch`, 409 with
  `not-green`, or 502 for `push-failed`, `pr-failed` and `gh-missing`

GitHub issues of the project's repository, read through `gh`; both answer 404 without a project folder and 502 when `gh`
fails.

- `GET /api/issues`: the open issues with number, title, url and labels
- `POST /api/issues/{number}/conversation`: create a conversation for the issue; answers 201 with `conversation_id` and
  `draft`, the issue as a first message, which is not sent. The chat page opened at `/#c=<conversation_id>&draft=<draft,
  URL-encoded>` shows it in the message box
