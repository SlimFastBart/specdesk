Review: PASS

# Review of task 009: intake in the API

All nine acceptance criteria are met in the code, and each has a test. `stream.py`, `store.py`, `intake.py`, `spec_check.py` and `handling.py` are unchanged. I found nothing that blocks the merge.

I reviewed by reading only and did not run the tests. "117 passed" and "failed before the change" are the report's claims.

## Acceptance criteria
| N | Result | Evidence |
|---|---|---|
| 1 | met | `_turn` passes `INTAKE_PROMPT` on every turn, including the repair. `build_argv` puts `--append-system-prompt` after the stream flags and before `--resume`, and a runner test checks that order. |
| 2 | met | `handle_reply` gets the full text. `_repair` resumes the stored session, discards the streamed events and returns the text. A failed repair keeps the draft and the session. |
| 3 | met | `questions` and `spec` events are sent before `done`; chat sends nothing extra. |
| 4 | met | The visible text is stored before `handle_reply` runs, and the repair text is never stored. |
| 5 | met | The endpoint returns `id`, `markdown`, `problems`, `status` and `path`, or 404. |
| 6 | met | The file gets the next number, a slug of at most 40 characters and a rewritten title line. Status and path are stored. |
| 7 | met | Drafts with problems, older drafts, approved drafts and another conversation's drafts are refused before anything is written. The file is opened with `"x"`, so nothing is overwritten. |
| 8 | met | Reject marks the newest draft `rejected`. |
| 9 | met | Approval returns 409 with a message that names `--project`. |

The `--project` option, the signature updates in the existing tests and decision 12 match the scope.

## Findings (none blocking)
1. **`draft_id` can mismatch under concurrent turns** (`specdesk/api.py`, `_answer`). The id is read back with `store.draft(conversation_id)` after `handle_reply` has saved. If a second turn of the same conversation saves a draft in between, the first stream shows its own Markdown with the other draft's id, and approving it writes the other spec. The window is very small. A clean fix needs `handle_reply` to return the id, and `handling.py` was off limits here.
2. **A mistyped `--project` is not reported** (`_write_spec`). `mkdir(parents=True)` also creates a missing project directory, so approval succeeds into a new tree. Decision 12 only mentions creating the `Docs/Tasks` folder.
3. **Other file errors give a bare 500** (`approve_draft`). Only `FileExistsError` becomes a 409; a permission error, for example, does not. The draft stays in status `draft`.
4. **Numbering has an edge case** (`_next_number`). Any name starting with three or more digits and `-` counts. A file such as `2026-12-05-notes.md` in `Docs/Tasks` would make the next task number 2027, which is not three digits.
5. **The criterion 8 test uses only one draft** (`test_reject_marks_the_newest_draft`), so it does not show that older drafts are left alone. The code is correct.

## Report and audit
- **Stats line:** the audit's soft finding is correct, the report has no `Stats:` line. This does not affect the code.
- **Real `claude` run:** the report says none was made. Its concern about a `.cmd` wrapper cutting the multi-line prompt applies to installs of that kind. I found `claude.exe` in the user's `.local\bin` on this machine, but did not check which `claude` comes first on `PATH`. One real two-message conversation is still worth doing, at the latest with task 010.
