Review: PASS

I reviewed `git diff 6a42240...HEAD` (one commit, `e2fbf97`) and checked it against `specdesk/queue.py` and `panel/src/types.ts`. I did not run tests or the build, as the review is read-only, so the reported results (268 Python tests, 12 panel tests, build OK) are unverified.

## Acceptance criteria
| N | Result | Evidence |
|---|--------|----------|
| 1 | met | `panel/src/format.ts:2` handles `null`, `m:ss` and `h:mm:ss`. The test covers 0, 9, 125, 3599, 3600, 36309 and `null`. The server sends whole seconds, never negative (`specdesk/queue.py:120`). |
| 2 | met | Rows follow the order of `tasks` and have the five cells. The duration comes from the first matching run (`panel/src/TaskTable.tsx:41`), which is the newest because `job_history` returns the latest start first (`specdesk/queue.py:141`). The test covers a newest run that is unfinished with an older finished one, and expects `-`. |
| 3 | met | `Chip` builds `chip chip-<lowercase, spaces as dashes>`, and an empty or `null` value shows `-`. Tested. |
| 4 | met | The Run button appears only for `todo`, compared without case, and is disabled while `agentBusy`. The test checks that `onRun` is called once, with the task number. |
| 5 | met | `No tasks yet` is rendered with no table. Tested. |
| 6 | met | The component uses no hooks and does no fetching. It has its own test. |

## Scope and project rules
- All the code files in scope are present, and `styles.css` is imported in `main.tsx`. It has a colour for each of todo, running, done, green, needs-eyes and red.
- No file on the "Do not touch" list changed. The other changed files are the report and the job base file.
- Decision 26 is appended to `docs/DECISIONS.md` with context, decision and consequence. Its claims about run order and the limit of 20 runs match `queue.py`.
- The new tests inject or stub everything and call no server or model.

## Findings (none blocking)
- **Audit, soft:** the report has no `Stats:` line. The spec does not ask for one.
- **Run order:** the duration is correct only while `runs` arrives latest start first. This holds for the current server and is recorded in decision 26 and in a comment on the prop.
- **Nit:** `panel/src/styles.css:1` also sets the page-wide `body` font, slightly beyond "styles for the table and the status chips".
- **Nit:** `vi.unstubAllGlobals()` is the last line of the last test in `TaskTable.test.tsx`, so it is skipped if an assertion before it fails. Nothing runs after it in that file today.
- **Process:** the report says the builder ran read-only shell commands although the task said they would be refused. It disclosed this, and I saw no out-of-scope change in the diff.

## Open
- `App.tsx` does not render `TaskTable` yet, as the spec's "Do not touch" list requires, so the table is not visible in the panel.
- Nobody has checked the styles by eye. No criterion asks for that.
