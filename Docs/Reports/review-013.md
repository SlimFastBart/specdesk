Review: PASS

I reviewed `git diff 54e631d...HEAD` for task 013 and found no blocking defects. I did not run the tests or a build, since this review is read-only. `Docs/Reports/run-013.log` contains "169 passed", which matches the report.

## Acceptance criteria
| # | Result | Evidence |
|---|--------|----------|
| 1 | Met | Existing files and folders pass (`specdesk/spec_check.py:151`). Test: `test_existing_paths_give_no_problem`. |
| 2 | Met | Problems are keyed by normalised path (`spec_check.py:155`), so a repeated path is reported once. Tests: `test_a_missing_path_is_reported_once`, `test_each_missing_path_is_its_own_problem`. |
| 3 | Met | A reference followed by `(new)` is skipped before any other path check (`spec_check.py:145`). The mark covers only that reference, as the rule's wording ("a reference counts as `new` when…") says. |
| 4 | Met | Globs, spans containing spaces, non-paths and double-backtick spans are skipped (`spec_check.py:143`). |
| 5 | Met | `..` escapes and POSIX or Windows absolute paths are reported as outside the project, without looking at the disk (`spec_check.py:149`). |
| 6 | Met | Only the `Scope` and `Do not touch` lines are passed to the path check (`spec_check.py:184`). |
| 7 | Met | The rule is skipped without `project_dir`. The diff only appends to `tests/test_spec_check.py`. |
| 8 | Met | The folder is passed from `create_app` through `_answer` and `handle_reply`, for both the first check and the check after repair. The API test covers the repair prompt, the draft's problems, the 409 and that no file is written. |

## Scope and project rules
- None of the "Do not touch" files changed.
- `docs/DECISIONS.md` only gains entry 16, which matches the code.
- The one changed test input (`greet.py` marked `(new)` in `tests/test_api_intake.py`) is needed because the temporary project has no such file. The report discloses it.
- Tests use the injected runner, and the diff adds no model or API calls.

## Non-blocking notes
- **Lenient normalisation:** `posixpath.normpath` runs before the existence check (`spec_check.py:147-151`). So `app.py/` passes although `app.py` is a file, and `nofolder/../app.py` passes although `nofolder` does not exist. Both are unlikely in a real spec.
- **False positives:** URLs, routes such as `/api/usage` and dotted names such as `store.draft` in the two checked sections block approval. This follows the rule as written, and both the report and decision 16 say so. The owner may want to narrow the rule later.
- **Prompt gap:** the report notes that the intake prompt does not mention `(new)`, so a draft that creates files may use up its one repair turn learning it. `specdesk/intake.py` was off limits for this task, so this is a candidate follow-up.
- **Audit:** the report has no `Stats:` line (soft finding). It does not affect the behaviour.
