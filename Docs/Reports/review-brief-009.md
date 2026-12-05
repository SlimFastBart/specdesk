# Review brief for task 009
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 681b9d29c7b7ed6f1981440afe6de89ac443123d (git diff 681b9d29c7b7ed6f1981440afe6de89ac443123d...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-009.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/009.md          |  41 +++++++
 Docs/Reports/jobbase-009.txt |   1 +
 docs/DECISIONS.md            |  11 ++
 specdesk/__main__.py         |   9 +-
 specdesk/api.py              | 125 ++++++++++++++++++++--
 specdesk/runner.py           |   7 +-
 tests/test_api.py            |   2 +-
 tests/test_api_intake.py     | 250 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_main.py           |  28 ++++-
 tests/test_runner.py         |  13 +++
 10 files changed, 468 insertions(+), 19 deletions(-)
```

## Spec
```
# Task 009: intake in the API

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Make the chat behave as an intake desk: the model gets the protocol, questions and spec drafts reach the browser as events, and an approved draft is written to the target project. Tasks 001 to 008 exist and are merged.

## Scope
- `specdesk/runner.py`: `run_turn` and `build_argv` get an optional `system_prompt: str | None = None`; when given, `--append-system-prompt <text>` is added to the arguments (before `--resume`)
- `specdesk/api.py`: `create_app(store, run_turn, project_dir: Path | None = None)`; the turn runner type gets a third argument `system_prompt: str | None`; the intake logic below
- `specdesk/__main__.py`: option `--project DIR` (default the current directory) passed as `project_dir`, and the real runner gets `INTAKE_PROMPT` from `specdesk.intake`
- `tests/test_api_intake.py` (new), small updates to `tests/test_runner.py`, `tests/test_api.py`, `tests/test_main.py` where signatures changed
- `docs/DECISIONS.md`: append an entry for the approval rule (project rule); no other change to existing docs

## Do not touch
- `specdesk/stream.py`, `specdesk/store.py`, `specdesk/intake.py`, `specdesk/spec_check.py`, `specdesk/handling.py`

## Acceptance criteria
1. Every turn passes `INTAKE_PROMPT` as the system prompt to the runner (the runner adds `--append-system-prompt` with it; a runner test checks the argument order: base, `-p`, stream flags, system prompt, then `--resume`).
2. After the model's answer ends, `handle_reply` (task 008) runs on the full text; the repair callback runs one more turn of the same conversation with the problem text and returns its full text (without streaming it to the client).
3. A `questions` outcome is sent as `event: questions` with `data: {"items": [...]}` before `event: done`; a `spec` outcome as `event: spec` with `data: {"markdown": "...", "problems": [...], "draft_id": N}`; a chat outcome sends nothing extra.
4. The stored assistant message is still the full text of the answer the client saw.
5. `GET /api/conversations/{id}/draft` returns the newest draft (`id`, `markdown`, `problems`, `status`, `path`) or 404 when there is none.
6. `POST /api/conversations/{id}/draft/approve` with body `{"draft_id": N}` writes the draft to `<project_dir>/Docs/Tasks/NNN-<slug>.md` where NNN is the next free three-digit number (highest existing number among the files there plus one, starting at 001) and the slug comes from the title line (lower case, words joined by `-`, at most 40 characters); the number in the title line `# Task NNN:` is rewritten to that number; the status becomes `approved` with the path stored; the response is `{"path": "...", "number": "NNN"}`.
7. Approving a draft with problems returns 409 and writes nothing; approving a draft that is not the newest, is already approved, or does not belong to that conversation returns 409/404 and writes nothing; an existing file is never overwritten.
8. `POST /api/conversations/{id}/draft/reject` marks the newest draft `rejected`.
9. Without `project_dir` the approve endpoint returns 409 with a clear message.

## Tests
Each criterion has its own test in `tests/test_api_intake.py`, using a fake runner and `tmp_path` as the project.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | Every turn passes `INTAKE_PROMPT` to the runner; `--append-system-prompt` comes after the stream flags and before `--resume` | `test_every_turn_gets_the_intake_prompt`; argument order: `test_build_argv_puts_the_system_prompt_before_resume` (`tests/test_runner.py`) |
| 2 | `handle_reply` runs on the full answer; the repair is one more turn of the same conversation, not streamed | `test_a_flawed_spec_is_repaired_in_the_same_conversation_without_streaming`, `test_a_failed_repair_keeps_the_draft_and_the_session` |
| 3 | `questions` and `spec` events come before `done`; chat sends nothing extra | `test_questions_spec_and_chat_events` |
| 4 | The stored assistant message is the full text the client saw | `test_the_stored_message_is_the_text_the_client_saw` |
| 5 | `GET .../draft` returns the newest draft or 404 | `test_the_newest_draft_can_be_read` |
| 6 | Approval writes `Docs/Tasks/NNN-<slug>.md`, renumbers the title, stores status and path | `test_approve_writes_the_next_numbered_file` |
| 7 | Problems, not newest, already approved or wrong conversation give 409/404 and write nothing; no overwrite | `test_approve_refuses_what_must_not_be_written` |
| 8 | `POST .../draft/reject` marks the newest draft `rejected` | `test_reject_marks_the_newest_draft` |
| 9 | Without `project_dir`, approval returns 409 with a clear message | `test_approve_without_a_project_directory` |

## Changed files
- `specdesk/api.py` (intake logic, draft endpoints, `project_dir`)
- `specdesk/runner.py` (`system_prompt`)
- `specdesk/__main__.py` (`--project`; the runner forwards the system prompt, which the API sets to `INTAKE_PROMPT`)
- `tests/test_api_intake.py` (new)
- `tests/test_api.py`, `tests/test_runner.py`, `tests/test_main.py` (new signatures; tests for the system prompt and `--project`)
- `docs/DECISIONS.md` (entry 12 appended)
- `Docs/Reports/009.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 117 passed, 2 warnings (deprecation notices from FastAPI and
Starlette), on Windows. The same command, run after the tests were written and before the code changed, failed.

## Left to do
Nothing required by the specification.

Not verified:
- No run against the real `claude`. `INTAKE_PROMPT` has several lines and double quotes and is now a command line argument.
  If `claude` on Windows is a `.cmd` wrapper (as installed by npm) rather than `claude.exe`, `cmd.exe` is likely to cut the
  argument at the first line break and lose `--resume` after it. Check with one real two-message conversation.

Choices where the specification is silent (see decision 12):
- A rejected draft cannot be approved.
- Rejecting an already approved draft marks it `rejected`; its path and file stay.
- A draft of another conversation gets 409, the same as any id that is not the newest.
- `done` reports the cost of the visible turn only; `/api/usage` includes the repair.

```
