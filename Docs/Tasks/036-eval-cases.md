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
