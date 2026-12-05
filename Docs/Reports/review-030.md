Review: PASS

# Review of task 030

All eight acceptance criteria are met by the code in `specdesk/pullrequest.py`, and each has a test in `tests/test_pullrequest.py` using a temporary project and a fake `run`. I did not run the tests or the build, as the brief forbids it, so the reported 338 Python and 27 panel passes are unconfirmed.

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Three-digit number, existing task, verdict `GREEN` | Met | `fullmatch` on `[0-9]{3}`, then a `list_tasks` lookup. Tests cover malformed, unknown and non-green cases. |
| 2 | Branch check | Met | The `rev-parse` command matches the spec, runs with `cwd=project_dir`, and a failure gives `no-branch`. |
| 3 | Base branch | Met | `_base_branch` falls back to `main` for a missing, unreadable or malformed config. A non-text or empty value also falls back, and the report says so. |
| 4 | Push, then `gh pr create` | Met | Both are string lists with no shell, and the body goes on stdin. `push-failed` and `pr-failed` carry the first non-empty stderr line. `gh-missing` is raised before the push. |
| 5 | Body | Met | It has the heading, the `Verdict:` line, the origin line and the optional `Closes #N`. |
| 6 | Returned URL | Met | It returns the last stripped stdout line starting with `http`, otherwise `pr-failed`. |
| 7 | Nothing pushed when a check fails | Met | All checks come before the push. The not-green test also asserts that `run` was never called. |
| 8 | Only `rev-parse` and `push` for git | Met | The tests compare the full command list for success, a failed push and a failed `gh`. |

## Scope and project rules
- The diff touches none of the protected paths.
- Entry 33 in `docs/DECISIONS.md` has context, decision and consequence. It says why this is the only place that pushes and that it needs the owner's request.
- A search of the Python files in `specdesk/` and `scripts/` found no other push and no caller of `open_pull_request`.
- Neither the code nor the tests call a model, and the tests use no real git, `gh` or network.

## Audit finding
The missing `Stats:` line (soft) does not affect any criterion. I found no `Stats:` line in reports 026 to 029 either.

## Minor notes (not blocking)
- `_body` takes the first line starting `Verdict:`, while `list_tasks` takes the first one followed by an upper-case word. A report with an earlier free-text `Verdict:` line would put that line in the pull request body.
- The "first heading" pattern would also match a `#` line inside a code block that comes before the real heading.
- The commands have no timeout, so a `git push` waiting for credentials could block the caller. The report and entry 33 both disclose this. Whoever connects this function to the API or panel should deal with it then.
