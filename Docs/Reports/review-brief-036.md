# Review brief for task 036
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 6377f43d2a1630af018649f41de8882811fe04b6 (git diff 6377f43d2a1630af018649f41de8882811fe04b6...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-036.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/036.md          | 25 +++++++++++++++++++
 Docs/Reports/jobbase-036.txt |  1 +
 docs/DECISIONS.md            | 10 ++++++++
 evals/intake.jsonl           | 10 ++++++++
 tests/test_eval_cases.py     | 57 ++++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 103 insertions(+)
```

## Spec
```
# Task 036: the cases that measure the intake prompt

Status: todo   Depends on: 035   Model: sonnet   Turns: 80

## Goal
The evalkit tool reads cases from a JSON Lines file. This task writes the file for the intake prompt and a test that keeps it valid, so that a broken case file fails the build instead of the real run. The output of the model command from task 035 ends with a line such as `[spec_check: 0 problems]`, which the cases check. Tasks 001 to 035 exist and are merged.

## Scope
- `evals/intake.jsonl` (new): 10 cases, one JSON object per line, with the fields `id`, `prompt`, `checks` and `tags`
  - 4 cases tagged `spec`: a clear request that names a file and a behaviour (two in English, two in Polish); their checks are `contains` `<spec>`, `contains` `[spec_check: 0 problems]`, `contains` `## Acceptance criteria` and `regex` `Status: todo`
  - 3 cases tagged `questions`: a request that is too vague to test (for example "make it better", "dodaj coś do panelu"); their checks are `contains` `<questions>` and `contains` `[reply: questions]`
  - 2 cases tagged `chat`: a greeting and a question about what specdesk is; their checks are `contains` `[reply: chat]` and `not_contains` `<spec>`
  - 1 case tagged `judge`: a clear request with a `judge` check whose rubric says that every acceptance criterion can be checked by a test, with `min_score` 4
- `tests/test_eval_cases.py` (new)
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- everything under `specdesk/`, `panel/`, `scripts/`, `README.md`

## Acceptance criteria
1. `evals/intake.jsonl` has exactly 10 lines that are valid JSON objects; every `id` is a unique non-empty string; every `prompt` is a non-empty string.
2. Every case has at least one check; every check has a `type` from this list: `contains`, `not_contains`, `regex`, `max_chars`, `min_chars`, `json_valid`, `json_field`, `judge`; `contains`, `not_contains` and `regex` have a string `value`; every `regex` value compiles; a `judge` check has a string `rubric`.
3. The tags are as listed in Scope: 4 `spec`, 3 `questions`, 2 `chat`, 1 `judge`, and every case has exactly one of these tags.
4. Every `spec` case contains all four checks listed above.
5. The test reads the file with the standard library only; it does not import `evalkit`.

## Tests
One test for each of criteria 1 to 4, reading the real file `evals/intake.jsonl` relative to the repository root.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | Exactly 10 lines of valid JSON objects, unique non-empty `id`, non-empty `prompt` | `test_there_are_ten_cases_with_unique_ids_and_prompts` |
| 2 | Every case has checks of a listed type with the required fields; every `regex` compiles | `test_every_check_is_well_formed` |
| 3 | 4 `spec`, 3 `questions`, 2 `chat`, 1 `judge`, exactly one tag per case | `test_the_tags_have_the_listed_counts` |
| 4 | Every `spec` case contains the four listed checks | `test_every_spec_case_has_the_four_spec_checks` |
| 5 | The test uses the standard library only and does not import `evalkit` | no test; the imports of `tests/test_eval_cases.py` are `json`, `re`, `collections` and `pathlib` |

## Changed files
- `evals/intake.jsonl` (new)
- `tests/test_eval_cases.py` (new)
- `docs/DECISIONS.md` (entry 38)
- `Docs/Reports/036.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`: 388 pytest tests passed (2 deprecation warnings from dependencies), 33 panel tests passed, panel build succeeded. Before `evals/intake.jsonl` existed, the 4 new tests failed with `FileNotFoundError` and the other 384 passed.

## Notes
- Decision 37 says a case must check the last line only, but the specification asks for `contains`, which looks at the whole reply. The cases follow the specification; a reply that quotes the expected last line could pass wrongly. An end-anchored `regex` check would close this.

## Left to do
Nothing in the specification. The cases were not run with evalkit or a real `claude`, so how the intake prompt scores on them is unknown.

```
