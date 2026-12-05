Review: PASS

# Review of task 026

Base `ef29e98`, one commit: `a593ed3 Job 026`.

## Acceptance criteria

| N | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | `README.md` contains `The panel shows the task queue.` exactly once | Met | A search finds the line once, at `README.md:39`. It is on its own line at the end of the Panel section (which starts at line 28), just before `## Intake` at line 41. |
| 2 | A test in `tests/test_package.py` reads `README.md` and asserts criterion 1 | Met | `test_readme_has_panel_queue_line_once` (`tests/test_package.py:9`) reads the README as UTF-8 and asserts that the exact line occurs once. It finds the file relative to the test, so it does not depend on the working directory. |

## Scope and project rules

- The code changes are limited to `README.md` and `tests/test_package.py`. The other two files in the diff, `Docs/Reports/026.md` and `Docs/Reports/jobbase-026.txt`, are workflow records.
- The test would fail on the base commit, because the diff shows that this change adds the sentence.
- The task changes no behaviour, structure or default, so it needs no `docs/DECISIONS.md` entry.
- The new test calls no model or server.

## Findings

No blocking findings.

- **Minor, from the audit:** the report has no `Stats:` line. This does not affect either acceptance criterion.

## Not verified

I did not run the tests or the build, since this review is read-only. The counts in the report (282 pytest and 27 Vitest tests passing, and 1 failure before the README change) are the builder's claims.
