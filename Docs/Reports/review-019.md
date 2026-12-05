Review: PASS

All five acceptance criteria are met by the diff against `d5079be`. I found no blocking defect. I did not run the tests, because the brief forbids build and verify, so "257 passed" and the before-implementation failures are the builder's claims.

## Criteria

| # | Result | Evidence (from reading the code and tests) |
|---|---|---|
| 1 | met | `job_history` (`specdesk/queue.py:123`) pairs by job, returns the latest start first and cuts at `limit`. An unfinished start keeps all four fields `None`. The pairing, `limit` and default of 20 are tested. |
| 2 | met | `_seconds` (`specdesk/queue.py:114`) floors to whole seconds. It returns `None` for an earlier finish, an unparsable time, or a mix of times with and without an offset. Each case is in the parametrized test. |
| 3 | met | `_events` skips broken, non-object and too deeply nested lines, and records without text `job`, `event` and `time`. Unknown events are ignored and a missing file gives `[]`. This is tested. |
| 4 | met | `GET /api/history` returns `{"runs": [...]}`. The 404 cases for no folder and a missing folder are added to the existing parametrized test. |
| 5 | met | `chat_cost_usd` is added next to the existing keys. It comes from `store.total_cost()`, which uses SQL `TOTAL`, so an empty table gives 0.0. Both the empty and summed cases are tested. |

## Scope and project rules
- The diff stat shows none of the "Do not touch" files changed.
- Decision 22, the roadmap ticks and the README route are present.
- The `_job_times` refactor onto `_events` keeps the old behaviour: the last event wins for each (job, event).
- Task 016 is ticked in the roadmap although its job ended red. The merge commit `a32a8ae` says it was red by scope only and was merged, so the tick is reasonable.

## For the owner
- **Durations are wrong on real data.** I confirmed the report's claim in `.spec-forge/events.jsonl`: all 18 `job_finished` events have the same time as their `job_started`. The route will therefore show 0 seconds for every finished run. The code does what the spec says with these times. That spec-forge writes the wrong time is the builder's inference, which I did not check either. Don't show durations in the panel until the source is checked.
- **Interrupted runs look unfinished.** `job_interrupted` is skipped, as criterion 3 implies, so the interrupted run of job 011 can't be told apart from a running one. Decision 22 records this.
- **Repeated starts.** With two starts before one finish, the finish closes the later start. The spec's wording allows other readings; this choice is recorded in decision 22 and tested.
- **Session conduct.** The report says the builder ran read-only shell commands although the task allowed only the test command, and that a later script that would have edited tests was refused. I could not verify either from the diff.

## Minor, not blocking
- The report has no `Stats:` line (the audit's soft finding).
- `chat_cost_usd` duplicates `total_cost_usd`. The spec asked for the key, and the decision says the two are the same sum.
- From reading only, untested: a hand-corrupted event whose `job`, `time` or `outcome` holds a lone surrogate escape such as `\ud800` would pass `_events` and could make `/api/history` fail while encoding the response. It is very unlikely in a file that spec-forge writes.
