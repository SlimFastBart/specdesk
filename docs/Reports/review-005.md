Review: PASS

I found no blocking defect. All seven acceptance criteria are met on reading the code and tests. This was a read-only review: I ran no tests and no browser, so the "44 passed" result comes from the report.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | met | `GET /` returns a `FileResponse` with `text/html` (`specdesk/api.py:99`); `test_root_serves_the_page` checks status and content type. |
| 2 | met | `input`, `send`, `messages`, `conversations` and `usage` ids are in `specdesk/static/index.html:31-39`; tested. |
| 3 | met | The page POSTs with `fetch`, reads with `getReader()` and appends each `text` event to the open assistant message (`index.html:143-179`); the test checks the fetch call and reader loop. |
| 4 | met | The 5-hour value is scaled from 0–1 to a percentage, matching `docs/SPIKE-claude-p.md`. `usage` events carry no cost, so the total comes from `GET /api/usage`, refreshed after each action. `error` events go into the message list. |
| 5 | met | Model and user text goes in through `textContent`. The page contains no `innerHTML`, `outerHTML`, `insertAdjacentHTML` or `document.write`. |
| 6 | met | `main` wires `Store`, `run_turn`, `--claude-cmd` and `--cwd`, takes the server function as a parameter and warns for other hosts. The tests cover options, defaults, resume and the warning. |
| 7 | met | The help text names the signed-in `claude` and says no API key is needed; a subprocess test runs `python -m specdesk --help`. |

## Scope and project rules
- The diff from the base commit shows no change to `stream.py`, `runner.py`, `store.py` or their tests.
- `README.md` and `docs/ROADMAP.md` are updated as the spec asks, and entry 8 in `docs/DECISIONS.md` matches the code.
- No Anthropic API call is added, and the new tests use a fake `claude` script, an injected runner or a patched `run_turn`.

## Audit findings
- `docs/Reports/jobbase-005.txt` holds only the base commit hash. Tasks 001–004 have the same kind of file, so I read it as workflow bookkeeping, not a scope breach.
- The missing `Stats:` line has no effect on the code or the acceptance criteria.

## For the owner
- **Phase 0 gate is not yet shown to work.** The page's JavaScript has never run, as the report says (`NEEDS-EYES`), yet the roadmap item is ticked as the spec requires. Do the manual check under "Left to do" in `docs/Reports/005.md`, and untick the item if it fails.

## Non-blocking notes
1. **No `Host` or `Origin` check (follow-up task).** The API from task 004 has no login, and I saw no check of either header in `api.py`. This task makes the server startable. A malicious website using DNS rebinding could then reach `127.0.0.1:8000`, read conversations and send prompts to your signed-in `claude`. The spec does not ask for protection; restricting accepted host names would close this route.
2. **Empty `--claude-cmd`.** `--claude-cmd ""` starts the server, but `base` is empty, so `base[0]` in `runner.py:36` raises `IndexError` on the first message. The page would only report a broken or incomplete answer. Rejecting it in `main` would give a clear message at startup.
3. **Untested page behaviour.** Entry 8 records the busy lock, the 60-character title and the error for a stream that ends early. `tests/test_page.py` checks none of them, although the project rules ask for a test for behaviour changes. The spec limits page tests to text checks, so the manual check is a good place to try them.
