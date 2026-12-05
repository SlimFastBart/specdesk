Review: PASS

Task 029 meets all six acceptance criteria. I found no blocking defects. This was a read-only review of the brief and `git diff 4a51105...HEAD`. I did not run tests or a build, so the reported results (299 Python tests, 27 panel tests, panel build, and the earlier `ImportError`) are unverified.

## Criteria
| N | Result | Evidence |
|---|---|---|
| 1 | Met | `specdesk/github.py` builds the specified `gh issue list` arguments and `run` keywords, with no shell. It keeps gh's order and takes each label's `name`. The test compares the whole call exactly, and the default limit of 30 has its own test. |
| 2 | Met | `get_issue` runs `issue view <number>` through the same helper and returns one `Issue`. The whole call is asserted. |
| 3 | Met | The path comes from `which("gh")`. `None` raises `gh-missing` for both functions, and `run` is not called. |
| 4 | Met | A non-zero exit gives `gh-failed` with the first non-empty stderr line, stripped, or `""` if there is none. `OSError` gives `gh-failed`. Invalid JSON, a wrong top-level shape, or a missing `number` or `title` gives `bad-output`. |
| 5 | Met | A missing or `null` `body` gives `""`, and missing or `null` `labels` gives `()`. The test covers the missing case for both functions. |
| 6 | Met | The module neither reads the environment or a token nor opens a file. A static test checks its imports and names. |

## Scope and project rules
- The changes are `specdesk/github.py`, `tests/test_github.py`, entry 32 in `docs/DECISIONS.md`, and the two workflow files under `Docs/Reports/`. I saw no out-of-scope edits.
- The tests use a fake `run` and `which`, so no real `gh` or model is called.
- The decision entry has context, decision and consequence.

## Notes (not blocking)
- **No timeout on the `gh` call:** a hung `gh` would block its caller. The spec does not ask for a timeout, and both the report and entry 32 disclose this. Settle it before task 031 adds routes.
- **Missing `url` is `bad-output`:** the spec does not cover this case. The choice is recorded in entry 32, but no test covers it. A test with `url` removed would pin it down.
- **Value types are not checked:** an item with `"number": null` or `"title": null` is accepted, because only absent keys are rejected. That satisfies "items without `number` or `title`" read as missing keys.
- **Output that is not valid UTF-8:** the helper catches only `OSError` around `run`, so a decoding failure there would not become a `GithubError`. I did not reproduce this, and it is unlikely if `gh` writes UTF-8.
- **Audit finding:** the report has no `Stats:` line (soft). It does not affect any acceptance criterion.
