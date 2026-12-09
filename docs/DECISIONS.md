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

## 8. The page does one thing at a time; the start command is the only wiring
Context: phase 0 needs a usable page and a way to start it; two turns at once in one conversation would resume the same session.
Decision: while the page sends or loads, it disables sending, switching and starting conversations. A conversation is created
with the first message, titled by its first 60 characters. A stream that ends without `done` or `error` is shown as an error.
`python -m specdesk` connects `Store` and `run_turn`; `main` takes the server function as a parameter, so tests replace uvicorn.
Consequence: one tab cannot run two answers in parallel; a second tab still can. `--claude-cmd` is split with `shlex.split`,
which treats a backslash as an escape, so Windows paths in it need forward slashes.

## 9. The intake protocol is two tags in plain text
Context: phase 1 must tell questions, a spec and plain talk apart in a streamed text answer.
Decision: the model answers with a `<questions>` block (numbered lines, at most three are kept), a `<spec>` block, or plain
text. Tags inside a Markdown code fence are examples. A complete spec wins over questions; a reply without a complete,
non-empty block is chat. A block ends at its first closing tag outside a fence.
Consequence: `parse_reply` never fails, so a badly formed answer shows up as chat. A spec that names `</spec>` outside a
code fence, even in inline code, is cut off there. A question that continues on a second line loses that line.

## 10. The spec check does not judge quoted code
Context: specs quote the very things the check looks for (`<title>`, `TODO`, the vague words), the repository's own specs included.
Decision: fenced blocks are ignored by every rule except that they count as a section's body; inline code is ignored by `vague`
and `placeholder`. A placeholder is `TODO` or `TBD` in capitals, `<...>`, or angle brackets around words, so links and
comparisons pass. `placeholder` is one problem that lists what was found. Without a `Status:` line, `header`, `turns` and
`model` are all reported; `criteria` is not reported for a missing or empty section.
Consequence: a placeholder left inside backticks is not caught, and an HTML tag such as `<br>` outside backticks is flagged.

## 11. A flawed spec is repaired once, and the draft is never lost
Context: a spec from the model can fail the check; asking again costs tokens and may not help.
Decision: `handle_reply` calls `repair` once, with every problem message. A repaired spec replaces the original, with
whatever problems it still has. When `repair` raises (the error is logged) or answers without a spec, the original is saved
with its problems. Every spec reply makes a new draft row; older drafts, approved ones too, stay. `save_draft`, like
`add_message`, raises `KeyError` for an unknown conversation. A chat outcome carries no text; the caller already has it.
Consequence: a saved draft can have problems, so whoever approves it must check them. A repair that makes a spec worse
still replaces the original.

## 12. Only the newest clean draft can be approved, and approval never overwrites
Context: an approved draft becomes a task file in another project, where an agent will carry it out.
Decision: approval needs the id of the conversation's newest draft, in status `draft` (so not rejected either) and without
problems. The file gets the next number after the highest one in `<project>/Docs/Tasks` (the folder is created when missing),
the title line is renumbered, and the file is opened for exclusive creation. Approvals and rejections run one at a time.
Rejecting marks the newest draft whatever its status; an approved one keeps its path, and its file stays.
The repair turn of a draft resumes the same session with the intake prompt. Its text is neither streamed nor stored; its usage
and cost are recorded, but `done` reports only the cost of the visible turn. A failed repair leaves the session as it was.
Consequence: an older or rejected draft is approved only by asking for the spec again. `--project` defaults to the current
directory, so approving writes there unless told otherwise.

## 13. The page shows one draft, and the start script keeps the caller's directory
Context: the page has to show questions and drafts, and `python -m specdesk` finds the package only from the repository,
while the start script is meant to be called for another project.
Decision: the spec panel holds the newest draft of the open conversation and closes after approval or rejection; the written
path stays in the status area. Errors of Approve and Reject go to that area, all others into the message list. After a
request that did not reach the server, the page skips its follow-up refresh. "Send answers" leaves the message box
untouched and does nothing while every answer is empty. `scripts/start.ps1` runs `python -m specdesk` through
`uv run --project <repository>` with `PYTHONPATH` set to the repository, and does not change directory.
Consequence: question forms are not rebuilt when a conversation is reopened; the questions are then plain text and are
answered in the message box. `specdesk.db` and the directory `claude` runs in follow where the script is called from, so
another directory shows other conversations.

## 14. The project summary is bounded, and only the layout and the rules give way
Context: the intake model should know the project it writes specs for, and the summary costs tokens on every use.
Decision: `project_summary` writes `Layout` (depth 3, 20 entries per folder, tool and build folders skipped),
`Test command`, `Specs` and `Rules` (first 40 lines of `CLAUDE.md`) in at most 6000 characters by default. Over the
limit, whole lines are cut from the end of `Layout`, then of `Rules`, each ending in `... truncated`. When the rest alone
does not fit, it raises `ValueError`, so the limit holds and no other section is cut. The next spec number is counted like
the one approval gives: from names starting with at least three digits and a hyphen. The test command is a guess from
text: any mention of `pytest` in `pyproject.toml`, a comment too, counts. Unreadable files and folders count as missing
or empty.
Consequence: callers must expect `ValueError` for a very small limit or very long spec names. `CLAUDE.md` is quoted as it
is, so its own headings appear under `Rules`. File names and rules of the target project become part of what is returned.

## 15. The intake model reads the project and may not change it
Context: a spec that names real files is better, but the model that writes it must leave the project as it found it.
Decision: every turn of `python -m specdesk` passes `--allowedTools Read Grep Glob` and
`--disallowedTools Edit Write MultiEdit NotebookEdit Bash`, and the intake prompt says to read before asking and never to
change files. `claude` runs in `--cwd`, which defaults to the `--project` directory (the current one without `--project`).
Consequence: what the model reads becomes part of the conversation sent to it. The rule is a list of names: a tool that is
not on it (`PowerShell`, MCP tools, subagents) is not blocked by these flags and depends on the permission settings of the
user's `claude`. The read tools are not confined to the project directory by specdesk.

## 16. A draft may only name paths that exist or are marked new
Context: a spec that names a file the project does not have sends the coding agent in the wrong direction.
Decision: with a project folder, `check_spec` reads the single-backtick spans of `Scope` and `Do not touch`, outside fenced
code. A span without whitespace that contains `/` or ends in a dot and 1 to 5 letters or digits is a path. It must exist
under the folder, unless it contains `*` or `(new)` follows it, spaces allowed in between. `(new)` covers only that
reference, so another unmarked mention of the same path is still checked. An absolute path, or one that climbs out with
`..`, is refused without looking at the disk; links inside the project are followed. Spellings of one path (`a`, `a/`,
`./a`) give one problem, with the code `missing-path`.
Consequence: URLs, routes such as `/api/usage` and dotted names such as `store.draft` count as paths in these two sections
and block approval. A draft is checked when it is saved, not again on approval.

## 17. The project summary is built for every turn and is never a reason to fail one
Context: the model should see the project as it is now, and the page should say which project the chat works on.
Decision: every turn, the repair turn too, passes `INTAKE_PROMPT`, a blank line and a fresh `project_summary` as the
system prompt. When building it raises, the error is logged and the prompt is `INTAKE_PROMPT` alone. `GET /api/context`
answers 404 without a project folder. It takes the next number from the helper that writes the summary's `Specs` section
(private to `context.py`), so the two agree and a summary that is too long does not break the endpoint. The page reloads
the line after every action.
Consequence: each turn reads the project folder once more and sends up to 6000 extra characters. A failed summary shows
only in the server log. `api.py` depends on a private function of `context.py`. Approval counts folders named like specs
and the summary does not, so with such a folder the shown number is not the one approval gives.

## 18. The intake model gets only the three read tools
Context: the block list of entry 15 names tools one by one, which leaves others open (`PowerShell`, MCP tools,
subagents). A manual check with the real `claude` showed that `--tools "Read,Grep,Glob"` removes every writing tool, and
that the model then answers that it cannot create files.
Decision: every turn of `python -m specdesk` also passes `--tools Read,Grep,Glob` and `--strict-mcp-config`, so MCP
servers from the user's settings are not loaded. `--allowedTools` and `--disallowedTools` stay. Both layers stay because
`--tools` removes the tools, and the block list protects against a later change of the first.
Consequence: this replaces the note in entry 15 that tools outside the list are not blocked. The intake model cannot use
any MCP server, a read-only one too. The installed `claude` must know both flags. The read tools are still not confined to
the project directory by specdesk.

## 19. The task list is read from spec-forge's files, and one function counts task numbers
Context: phase 3 shows the queue of the connected project. Entry 17 left the page and the approval counting task numbers
differently, and `api.py` using a private function of `context.py`.
Decision: `specdesk/queue.py` reads specs, reports, `events.jsonl` and `agent_status.txt` on every call and writes
nothing. Unreadable files count as empty, bytes that are not UTF-8 are replaced, and event lines that cannot be understood
are skipped. The agent state comes from the last non-empty status line only; every line other than `RUNNING` or `DONE`,
`idle` too, gives `unknown`. `context.next_task_number` counts spec files, not folders, and the summary, `GET /api/context`
and approval all use it.
Consequence: this replaces the notes in entry 17 about the private function and the differing numbers. A folder named
like a spec no longer raises the number of an approval. When `Docs/Tasks` cannot be listed, the number is `001` instead of
an error; an approval still never overwrites a file.

## 20. The queue is served as JSON, and a task is looked up in the list
Context: the panel needs the queue of the connected project. A task number arrives in the URL and leads to files.
Decision: `GET /api/tasks`, `GET /api/tasks/{number}` and `GET /api/agent` return what `queue.py` reads, and answer 404
without a project folder. One task is found only for a number of exactly three digits, by looking it up in `list_tasks`;
the paths of its spec and report are built from the task found. Both texts are read as UTF-8, a byte order mark is
dropped, and bad bytes are replaced. An unreadable spec is `""`, a missing or unreadable report `null`.
Consequence: a task numbered 1000 or higher is in the list but cannot be read on its own. When two specs share a number,
the first by slug is returned. Reading one task reads every spec in the folder.

## 21. A task is queued by creating its run file
Context: the owner should start a task without creating a file by hand. spec-forge takes a job when
`Docs/Tasks/inbox/NNN.run` appears.
Decision: `queue.queue_task`, served as `POST /api/tasks/{number}/run`, creates that file empty and never overwrites one.
It refuses, in this order, a number that is not three digits or has no spec (`unknown-task`, 404), a status other than
`todo` in any case (`not-todo`), an existing run file (`already-queued`) and a running agent (`agent-busy`, the last
three 409). The reason is the `detail` of the answer. The file name is built from the task found in `list_tasks`.
Consequence: this replaces the note in entry 19 that `queue.py` writes nothing. An `unknown` agent state does not block,
and neither does another task's run file that the agent has not taken yet. A task numbered 1000 or higher cannot be
queued. The route takes no body and checks no origin, so a web page open in the owner's browser can send this request to
the local server and start a `todo` task.

## 22. Job history is paired from the event file, and the chat cost has its own key
Context: the panel should show how long each job took and what the intake chat has cost.
Decision: `queue.job_history`, served as `GET /api/history` (the latest 20 runs), reads `events.jsonl` on every call. A
`job_finished` closes the latest open `job_started` of its job; an earlier start of that job stays unfinished, and a finish
without a start is ignored. Newest means last started in file order. `seconds` is rounded down, and is `None` for a finish
before its start, a time that does not parse, or two times of which only one has an offset. An `outcome` that is not text
or an `exit` that is not an integer is `None`. `GET /api/usage` adds `chat_cost_usd`, the same sum as `total_cost_usd`.
Consequence: `job_interrupted` is skipped, so an interrupted run looks like one still running. Durations are only as good
as the event times: in this project's `events.jsonl` on 2026-12-05 every `job_finished` carries the same time as its
start, which gives 0 seconds for each finished run.

## 23. The panel skeleton is made by hand, the panel's code by the agent
Context: the headless builder may run only the verify command, so it cannot run `npm install`. The panel needs Vite, React, TypeScript and Vitest.
Decision: the skeleton (`panel/package.json`, lock file, Vite and TypeScript config, one placeholder test) was written and checked by hand; the panel's logic and components are built by tasks 020 to 025. `scripts/verify.py` (task 020) runs pytest and then the panel's tests and build.
Consequence: a fresh checkout needs `npm ci` in `panel/` before the verify command passes. Vitest 3 is used because Vitest 2 types do not match Vite 6.

## 24. One script verifies the server and the panel
Context: the verify command of spec-forge runs one program without a shell, and the project now has Python and panel tests.
Decision: the verify command runs `scripts/verify.py`: pytest, then, when `panel/package.json` exists, the panel's tests
and build with the `npm` found on `PATH`. The first non-zero exit code ends the run. Missing `panel/node_modules` or `npm`
prints a `panel:` line and fails; the script installs nothing.
Consequence: every checkout that is verified, a fresh worktree too, needs Node.js and `npm ci` in `panel/`, also for a task
that changes only Python.

## 25. The panel calls the server through one typed module
Context: the panel reads the queue from the server, and its parts need one way to do that and to report a failure.
Decision: `panel/src/api.ts` is the only place in the panel that calls `fetch`. `createApi` takes the fetch function,
so tests inject a fake one. Every failed request throws `ApiError`: a status of 400 or more carries the server's `detail`
text, else the status text; a rejected fetch has status 0 and `server not reachable`. The types in `panel/src/types.ts`
are written by hand after `specdesk/api.py`.
Consequence: a changed route needs the types changed too, and no test notices a mismatch. A successful answer is not
checked against its type; one that is not JSON throws the parser's error instead of `ApiError`.

## 26. The task table only shows what it is given
Context: the panel shows the queue with a Run button per task; loading and refreshing the data is not the table's job.
Decision: `TaskTable` gets tasks, runs, `agentBusy` and `onRun` as props; it does not fetch and keeps no state. A task's
duration is that of the first run of its job in `runs`, which the server sends latest start first. Run shows only for
status `todo`. Status and verdict chips take their class from the value; the styles are plain CSS in `styles.css`.
Consequence: runs in another order would show the wrong duration. The server sends only the latest 20 runs, so older tasks
show `-`. A status or verdict without its own colour gets the grey chip. A second click before `agentBusy` turns true
calls `onRun` again.

## 27. The status bar gets the time from its caller
Context: the panel shows the agent's state, the usage windows, the 5-hour reset and the chat cost; the countdown depends on
the current time.
Decision: `StatusBar` gets `agent`, `usage` and `now` as props; it does not fetch, set timers or read the clock. Minutes to
the reset are rounded up. The 5-hour meter is marked from the unrounded value 0.8. Without `usage` every value shows `-`.
A running agent without a job shows `unknown`.
Consequence: the countdown moves only when the caller passes a new `now`. A value just under 0.8 can read `80%` without the
mark.

## 28. The panel polls, one load at a time
Context: the panel has to follow a queue that changes outside it, without piling up requests on a slow server.
Decision: `usePolling` loads at start and every 5 seconds. A tick during a load is skipped; a `refresh` during a load runs
one more load after it, so the refresh after Run never settles for data read before the task was queued. `App` loads
tasks, agent, history and usage together and takes all four or none. The status bar and the table appear after the first
successful load; later failures keep the last data under an alert. A failed Run does not refresh, so its message stays
until the next successful load.
Consequence: one failing route freezes the whole panel; without a project folder it shows only the error, not the usage.
A load that never answers stops the polling until the page is reloaded. A message from Run can vanish quickly when a load
is already under way. The countdown moves once per successful load.

## 29. The server serves the built panel
Context: the chat and the panel should be reachable at one address, and the panel's build output is not there in a fresh
checkout.
Decision: `create_app` takes `panel_dir` and mounts it at `/panel` as static files only when it holds an `index.html`.
`python -m specdesk` passes `panel/dist` of the repository, found from the package's own location, not from the current
directory. The chat page always links to `/panel/`.
Consequence: without a build the app starts as before and the link answers 404. The check runs once at start, so a first
build needs a restart. An installation without the repository around the package has no panel.

## 30. The run file goes where the watcher looks, and a bare idle line is idle
Context: the gate check of phase 3 found two faults. Decision 21 named the wrong folder, `Docs/Tasks/inbox`: the
spec-forge watcher takes jobs from `.spec-forge/inbox/NNN.run` inside the project, so a queued job was never picked up.
The cause: the folder of another agent was assumed instead of read from spec-forge. A watcher with nothing to do writes
`<time> idle`, which entry 19 mapped to `unknown`.
Decision: `queue.queue_task` writes `.spec-forge/inbox/NNN.run`, creating the folders, and only a file there counts as
`already-queued`. A last status line of a time and `idle`, with or without further words, is state `idle` without job and
outcome.
Consequence: this replaces the folder in entry 21 and the note about `idle` in entry 19. Run files left in
`Docs/Tasks/inbox` are neither moved nor removed; such a task has to be queued again.

## 31. A task with a verdict has no Run button
Context: the agent does not rewrite the `Status:` line of a spec, so a task that already ran is still `todo` and showed a
Run button.
Decision: Run shows only for status `todo` (without case) and verdict `null`.
Consequence: this narrows the rule in entry 26. A task with any verdict, also `RED`, cannot be started again from the
panel.

## 32. GitHub issues are read through gh
Context: phase 4 turns a GitHub issue into a task, and specdesk should hold no token.
Decision: `specdesk/github.py` runs the installed `gh` in the project folder, which also picks the repository. It only
lists open issues and views one. Every failure is a `GithubError` with reason `gh-missing`, `gh-failed` or `bad-output`.
An item without `url` is `bad-output` too, and a `null` body or labels counts as missing.
Consequence: sign-in and repository detection are left to `gh`. The call has no timeout, so a `gh` that hangs blocks its
caller.

## 33. Pushing happens only in open_pull_request, at the owner's request
Context: spec-forge leaves a task's branch in the project and never pushes it. A push publishes code and is hard to take
back.
Decision: `specdesk/pullrequest.py` is the only place in specdesk that pushes, and `open_pull_request` may be called only
on the owner's explicit request, never as a side effect of a finished task, a poll or a start. It takes only a task with
verdict `GREEN`, checks the task, the branch and `gh` before it pushes, and its only git commands are `rev-parse` and a
plain `push` of `task/NNN`.
Consequence: a green branch stays local until the owner asks. When `gh` fails after the push, the branch stays on
`origin`; nothing is undone. The commands have no timeout, so a `git` or `gh` that hangs blocks its caller.

## 34. An issue becomes a chat draft; a pull request is a route
Context: the panel and the chat page need the issues and the pull request button over HTTP.
Decision: `POST /api/issues/{number}/conversation` only creates a conversation and returns the issue as a draft message.
The page takes it from `#c=<id>&draft=<text>` into the message box and does not send it, so the owner reads the text
first. `POST /api/tasks/{number}/pr` requires a JSON body, also an empty object. `create_app` takes `issue_source`
(anything with `list_issues` and `get_issue`, by default the `github` module) and `pr_opener`.
Consequence: issue text, written by anyone who can open an issue, reaches the model only when the owner sends it. A
reload of an address with a draft fills the box again. Every call of the conversation route creates a new conversation.

## 35. The panel loads the issues once, and opens a pull request only on a click
Context: loading the issues runs `gh`, which has no timeout and can fail while the rest of the panel works.
Decision: the panel asks for the issues once at start, apart from the poll. A failure shows `Issues not available`, and
its message stays in the alert whenever there is no other error. `Pull request` shows on every task with verdict `GREEN`
and calls the route without an issue number, with the body `{}`.
Consequence: new issues, and issues after a failure, need a reload of the panel. A pull request opened from the panel is
not tied to an issue. Only the link of the last pull request is shown, and it is gone after a reload.

## 36. The report is also read from the task branch, and the issue from the spec
Context: the live check of phase 4 found that a green task's report is only on its branch `task/NNN` until the pull
request is merged, so the panel showed no verdict and no `Pull request` button, and that the pull request closed no issue.
Decision: `queue.report_text` reads `Docs/Reports/NNN.md` from the working tree and, only when that file is missing, with
`git show task/NNN:Docs/Reports/NNN.md`. A file that is there but cannot be read gives `None`. The task list, the task
route and the pull request body use it. Without a given issue, `open_pull_request` takes the number of the first
`GitHub issue #N` (any case) in the spec.
Consequence: this replaces the note in entry 33 that its only git commands are `rev-parse` and `push`: `show` is added,
which changes nothing. It also replaces the note in entry 35 that a pull request from the panel is not tied to an issue.
Every listing runs one `git` process for each task without a report in the working tree, so each poll of the panel gets
slower with many such tasks. The command has no timeout. A report in the working tree wins over a newer one on the branch.
A spec that only mentions another `GitHub issue #N` closes that issue on merge.

## 37. The eval command asks the intake model without the project summary
Context: phase 5 measures the specs of the intake model with evalkit, which runs a command that reads a prompt on stdin
and writes the answer on stdout.
Decision: `python -m specdesk.evalmodel` sends one request with `INTAKE_PROMPT` as the whole system prompt, without the
project summary, and with the intake's tool lists. It prints the reply and one last line: `[spec_check: N problems]`,
`[reply: questions]` or `[reply: chat]`. Without `--project`, claude runs in the current directory and the paths a spec
names are not checked.
Consequence: a run does not depend on the project summary, so it measures less than what the chat sends. With the
read-only tools the model can still read the directory it runs in, so cases that must compare need the same directory.
Every real run uses the owner's claude account. A reply can contain text that looks like the last line, so a case must
check the last line only.

## 38. The intake cases are a file in the repository, checked by the tests
Context: evalkit reads its cases from a JSON Lines file. A broken file would only show in a real run, which uses the
owner's claude account.
Decision: `evals/intake.jsonl` holds 10 cases for the intake prompt, each with one tag: 4 `spec`, 3 `questions`, 2 `chat`
and 1 `judge`. `tests/test_eval_cases.py` checks the file with the standard library only, without importing `evalkit`.
The cases look for the last line of the eval command with `contains`.
Consequence: adding or removing a case also means changing the counts in the test. The test knows the format of evalkit
only from its own list of check types, so a change in evalkit does not fail the build. Unlike what entry 37 asks,
`contains` looks at the whole reply, so a reply that quotes the expected last line can pass a case it should fail.

## 39. A prompt change needs an accepted eval run
Context: the intake prompt decides the quality of every spec, and a test cannot measure it without a real model.
Decision: `evals/baseline.json` holds the SHA-256 of `INTAKE_PROMPT` and the accepted run. `python -m specdesk.evalgate
check` fails when the prompt has another hash, and a test runs the same check on the repository's file.
`python -m specdesk.evalgate accept RUN.json` compares the run with the previous one through `evalkit compare
--fail-on-regression`, refuses it unless every result passed, copies it to `evals/baseline-run.json` and writes the new
hash. The first baseline has no run.
Consequence: a changed prompt fails the tests until a run is accepted, and `evalkit` must be installed once there is a
previous run. The gate does not know which prompt produced a run, so an old run can be accepted for a new prompt.
Changes of the cases, the model or the tool lists do not trip it, and the hash can be edited by hand. A baseline that
cannot be read, or names a missing run, counts as no previous run, so nothing is compared.

## 40. The README says how to run the eval, and a test holds its commands
Context: the gate of entry 39 only helps if the owner knows the commands that run, accept and check an eval.
Decision: the README section `## Evaluating the intake prompt` lists the three commands, and a test in
`tests/test_evalgate.py` reads the real README and fails when its heading or one of the commands is missing. The roadmap
lists phase 5 with its gate check still open.
Consequence: changing a command or its wording in the README also means changing the test. The test compares text only,
so a command that stops working does not fail it.

## 41. A desktop client in Avalonia with a chat
Context: the web panel is the main view, but a native window is a useful second client and shows MVVM on .NET.
Decision: `desktop/` holds an Avalonia 12 app (C#, MVVM with CommunityToolkit.Mvvm, net9.0) with three tabs: the queue (reads the routes, can queue a todo task), the spec chat (creates a conversation, streams the server-sent events, approves or rejects the draft) and project memory (asks the docsearch `/ask` route on port 8001). The server stays the only place with logic; the app holds no state of its own.
Consequence: CI builds the app; the screens are checked by hand and the view models have no tests yet, because the clients are not behind an interface. A busy chat turn can take minutes, so the streaming client has no timeout.


## 42. Deleting chats on the server; the queue order lives in the desktop app
Context: the desktop client needs to remove chats, order the queue by drag and drop, and let project memory choose a document set and take an uploaded PDF.
Decision: `DELETE /api/conversations/{id}` removes a conversation with its messages and drafts (204, 404 when unknown) and `PATCH` renames it. Pinned chats are only a view setting, kept in a small file next to the app. The queue order has no server support: the app keeps an ordered "Up next" list and its "Start queue" button sends the first task to the existing run route when the agent is idle, then the next. The memory tab uses the docsearch `/corpora`, `/upload` and `/uploads` routes, so docsearch must be started with `--corpora ... --corpus-root ... --uploads-dir ...`.
Consequence: the order is lost when the app closes, and only the app can run a queue; a server-side queue would be a separate decision. Covered by a store test and an API test; the drag and drop itself is checked by hand.

## 43. Screenshots in the spec chat; accepting a result; a rebuild button
Context: a spec often starts from something on screen, the finished tasks need a human verdict, and every rebuild of the desktop app meant asking for a restart.
Decision: a chat message may carry up to 4 PNG or JPEG screenshots (5 MB each, checked by their first bytes). The server writes them to an attachments folder next to the database and gives the model their paths in the prompt; claude reads them with its Read tool, and `--add-dir` makes the folder readable. The history keeps only the file names. The app pastes with Ctrl+V or picks files. A task with a non-green verdict can be marked completed (`POST /api/tasks/{n}/accept`, kept as a marker file) or run again with a comment that is appended to the spec. The sidebar shows "Rebuild and restart" when the app sits inside its source folder: it starts a PowerShell helper that waits for the app to exit, runs `dotnet build` and opens the new build.
Consequence: attachments are never deleted by the server. The restart helper is Windows only and builds into the folder of the running app. Covered by API tests for images and accept/rerun, and by source checks for the desktop parts; the paste itself and the restart are checked by hand.

## 44. One button system and one card control in the desktop app
Context: every button carried its own padding, font size and height, and every panel repeated Border, ScrollViewer and margins, so new controls such as the Attach button looked like exceptions.
Decision: `Button` has one base look (soft, outlined); classes combine on it: `accent` (filled), `ghost`, `sm`, `lg`, `icon`. Views set no padding, font size, height or colour on a button. `Controls/Card.cs` is the one surface: optional `Title` and `Actions` row, optional `Scroll` body whose scroll bar sits 2 px from the edge while the content keeps the card padding, and the style classes `zone` (drop and list areas) and `modal` (dialogs; `Border.backdrop` dims behind it). The dialog shadow is a theme resource.
Consequence: a new screen uses `ctl:Card` and the button classes instead of new styles. A scroll area that shares a card with fixed parts (the chat messages, the answer text) still uses `ScrollViewer.edge`. Guarded by source checks; the look itself is checked by hand.

## 45. A Git tab replaces Memory, and specdesk lives inside the project it serves
Context: the Memory tab belongs to project-memory, which is its own project. The loop spec, queue, agent, branch task/NNN had no review step inside the app. The goal is one specdesk per repository.
Decision: the desktop client drops Memory and gets a Git tab: branch list, New branch, Pull, Push, changed files with a diff, a commit form, the latest commits with Revert. `specdesk/gitops.py` runs plain git commands; there is no force push, no reset and no rebase, and undo is `git revert`. Push and pull run only on a click. Installed as `<project>/spec-desk/`, specdesk takes the folder above as the project and keeps its data in `spec-desk/data/` (git-ignored). `--project` and `--db` still override both. `SPECDESK_URL` points the client at another server.
Consequence: `spec-desk/` is committed with the repository, its data is not. Tests run on real temporary git repositories, never on the project. The watcher and the inbox on the same root are the next step (7.5), then a run in a second real repository (7.6).
## 46. Default port 8731

**Context.** Port 8000 collides with other local tools (the Unreal MCP server listens there), so specdesk could not run next to it.

**Decision.** The server, scripts/start.ps1, the desktop client and the README default to 8731. --port and SPECDESK_URL still override it.

**Consequence.** Anyone with a saved link or script on 8000 must update it. Nothing else changes.

## 47. The agent's trail and merge in the Git tab

**Context.** The Git tab was a plain git client. Agent commits (`Job NNN`) and `task/NNN` branches already carry the queue task number, but nothing used it, and bringing an agent branch into `main` meant leaving the app.

**Decision.** `Job NNN` commits are marked with their task (log, History row, `GET /api/tasks/{number}/commits`). A branch is merged into the current one with `--no-ff` after a preview (`GET /api/git/merge-preview`: commits, files, conflicts via `git merge-tree`). A dirty tracked tree, a missing or current branch, and a branch with nothing new are refused; a conflict is aborted at once with `git merge --abort` and names its files. Still no force, reset or rebase.

**Consequence.** Undo of a merge is `git revert -m 1`, which the tab does not offer yet. The Queue tab does not list a task's commits yet; the route exists for it. Tests: 8 new in `tests/test_gitops.py` (real temporary repos), 510 pass.

## 48. Git tab: discard, stash, search, split diff, file watching

**Context.** After merge and the agent trail, the tab still lacked the everyday tools of a git client, and it polled every 5 s.

**Decision.** Discard throws away one file (tracked: back to HEAD, new: deleted) and asks twice in the client; stash puts every change aside, new files included, and pop brings the newest back. History searches by text, `author:` and `file:` and can show only `Job NNN` commits. The diff pane shows unified, side by side (built in the client from the unified text) or the whole file (`GET /api/git/file`). A diverged pull reports how many commits each side has and which files both touched. Reverting a merge commit uses `-m 1`. The client watches the project folder (`root` from `/api/git`) and refreshes 0.5 s after a change; the timer is only a 30 s fallback. The Queue detail lists the commits of the task.

**Consequence.** Discard cannot be undone; the second click is the only guard. The watcher ignores build folders, `.venv`, `node_modules` and git object files, so a change only in those never refreshes the tab before the timer. Tests: 9 new in `tests/test_gitops.py`, 519 pass.
