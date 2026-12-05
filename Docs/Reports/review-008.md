Review: PASS

All 8 acceptance criteria are met by the code, and each has its own test. I found no defect that blocks the merge. This is a static review: I read the diff and the connected code (`store.py`, `intake.py`, `spec_check.py`, the task 009 spec) and ran no tests. The "102 passed" figure is the report's claim and I did not verify it.

## Criteria

| N | Result | Code | Test |
|---|---|---|---|
| 1 | met | `CREATE TABLE IF NOT EXISTS drafts` runs on every open (`specdesk/store.py:33`, `:90`); `save_draft` and `draft` at `:138-159` | `test_drafts_are_created_in_old_files_and_the_newest_is_returned` drops the table, reopens the file, and checks increasing ids, stored problems, newest and `None` |
| 2 | met | `store.py:161-167` raises `ValueError` before writing and `KeyError` when no row matches | `test_set_draft_status_checks_the_status_and_the_id` |
| 3 | met | `specdesk/handling.py:27-28` | `test_questions_are_returned_and_nothing_is_saved` |
| 4 | met | `handling.py:47-48` | `test_a_clean_spec_is_saved_as_a_draft` |
| 5 | met | `handling.py:34-45`: one `repair` call, with every problem message listed and no loop | `test_a_flawed_spec_is_repaired_once`, with both a clean and a still-flawed repair |
| 6 | met | `handling.py:38-40` catches and logs, then saves the original | `test_a_failing_repair_keeps_the_original_draft` |
| 7 | met | `handling.py:29-30` | `test_chat_is_returned_and_nothing_is_saved` |
| 8 | met | `save_draft` only inserts | `test_a_new_spec_keeps_the_approved_draft` |

## Scope and rules
- The changes stay within scope, apart from the workflow's report and job-base files. None of the "Do not touch" files changed.
- `docs/DECISIONS.md` only gains entry 11. It records the repair rule and the choices made where the spec is silent.
- The new code makes no Anthropic API call, and the tests use plain functions for `repair`.

## Notes (none blocking)
- **A worse repair wins:** if the repaired answer is a spec with more problems than the original, it replaces the original. This follows criterion 5, and decision 11 states it.
- **Fail-first evidence is partial:** the report says `tests/test_drafts.py` was not seen failing on its own. From the diff, `save_draft`, `draft` and `set_draft_status` are all new, so those tests could not pass on the base commit.
- **Audit finding:** the report has no `Stats:` line. This is a gap in the report only and does not affect the code.
