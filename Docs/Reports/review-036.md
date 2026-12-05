Review: PASS

Task 036 meets its five acceptance criteria and stays within scope. I found no blocking defects. I reviewed by reading the diff and the related code, and ran no tests, so the report's result (388 pytest and 33 panel tests passed) is unverified.

## Acceptance criteria

| # | Result | Evidence |
|---|--------|----------|
| 1 | Met | `evals/intake.jsonl` has 10 JSON object lines with distinct, non-empty `id` values and non-empty prompts. `test_there_are_ten_cases_with_unique_ids_and_prompts` covers this. |
| 2 | Met | Every case has checks of an allowed type with the required string fields. The only regex, `Status: todo`, is valid. `test_every_check_is_well_formed` covers this. |
| 3 | Met | There are 4 `spec`, 3 `questions`, 2 `chat` and 1 `judge` cases, each with exactly one tag. `test_the_tags_have_the_listed_counts` covers this. |
| 4 | Met | All four `spec` cases carry the four listed checks. `test_every_spec_case_has_the_four_spec_checks` covers this. |
| 5 | Met | `tests/test_eval_cases.py` imports only `json`, `re`, `collections` and `pathlib`. |

## Scope and content
- **Files:** nothing under `specdesk/`, `panel/`, `scripts/` or `README.md` changed. Decision 38 was appended to `docs/DECISIONS.md`. The other two added files are the report and the job base file.
- **Check strings:** the last-line values match what `specdesk/evalmodel.py:32-36` prints. The tags and headings match the format in `INTAKE_PROMPT`.
- **Prompts:** the `spec` cases are two English and two Polish, and each names a file and a behaviour. The `questions` and `chat` prompts fit their categories. The `judge` case has the requested rubric and `min_score` 4.

## Non-blocking notes
1. **`contains` can give a false pass.** Entry 37 says a case must check only the last line, but `contains` searches the whole reply. A reply that quotes `[spec_check: 0 problems]` while its real last line differs would pass that check. The spec explicitly requires `contains`, and both the report and decision 38 disclose the conflict. A follow-up task could switch the last-line checks to an end-anchored `regex`.
2. **The test guards less than the whole Scope.** It does not check the required checks of the `questions`, `chat` and `judge` cases, `min_score`, or that `regex` checks compile against anything evalkit-specific. A later edit could drop `[reply: chat]` or `min_score` without failing the build. The spec asks only for tests of criteria 1 to 4, and the current data is correct.
3. **Audit finding:** the report has no `Stats:` line. This is a soft reporting gap and does not affect the deliverable.
4. **Not measured:** the cases were not run with evalkit or a real `claude`, as the report says. Whether evalkit accepts the file and how the intake prompt scores on it remain unknown.
