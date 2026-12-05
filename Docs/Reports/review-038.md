Review: PASS

Task 038 meets all four acceptance criteria, and I found no blocking defects. I reviewed `git diff 47fc040...HEAD` read-only and ran no tests or build, so the test counts are the report's claim.

## Acceptance criteria

| # | Result | Evidence |
|---|---|---|
| 1 | Met | `README.md:41` has the heading, once in the file. The three commands at `README.md:45`, `:49` and `:53` match the Scope text exactly. The section follows the panel section, is in English, and has the `pytest` sentence (`README.md:55-56`). |
| 2 | Met, by reading | `tests/test_evalgate.py:229-238` reads the real README and asserts the heading count and each command separately. Each full command string appears only once in the README, so removing any one of them fails its assertion. The report says openly that removing a single command was not tried in a run. |
| 3 | Met | `README.md:39` still has `The panel shows the task queue.`, once in the file, which is what `tests/test_package.py:10-13` checks. |
| 4 | Met | `docs/ROADMAP.md:69-75` has `## Phase 5 (evaluation)` at the end, with four ticked items for tasks 035 to 038 and the open gate line worded as in Scope. |

## Scope and project rules
- Nothing under `specdesk/`, `evals/`, `panel/` or `scripts/` changed.
- `docs/DECISIONS.md` has the new entry 40 with context, decision and consequence.
- The documented `accept` and `check` subcommands exist in `specdesk/evalgate.py:113-131`.
- The `pytest` sentence is consistent with the code: `test_the_repository_baseline_passes_the_check` asserts `check(REAL_BASELINE) == []`, and a changed prompt makes `check` return its "intake prompt changed" message.

## Minor notes (not blocking)
- The report has no `Stats:` line (the audit's soft finding).
- `.gitignore` does not list `runs`, so output from the documented `--out runs` can show up as untracked files. The report already notes this, and it was outside the task's scope. It is worth a small follow-up before the phase 5 gate check.
- The new README section does not say that `evalkit` has to be installed, only links to it. It also does not say that `accept` refuses a run with a failed case or a regression. The spec asked for neither.
- The eval commands were not run for real. That remains the open phase 5 gate line in the roadmap.
