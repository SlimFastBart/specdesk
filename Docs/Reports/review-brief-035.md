# Review brief for task 035
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 0ffa545a5ee3f3749eb11212f34287ac5246a491 (git diff 0ffa545a5ee3f3749eb11212f34287ac5246a491...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-035.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/035.md          |  28 ++++++++++
 Docs/Reports/jobbase-035.txt |   1 +
 docs/DECISIONS.md            |  12 +++++
 specdesk/evalmodel.py        |  86 ++++++++++++++++++++++++++++++
 tests/test_evalmodel.py      | 124 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 251 insertions(+)
```

## Spec
```
# Task 035: a command that answers one request like the intake model and says how the answer checks out

Status: todo   Depends on: none   Model: sonnet   Turns: 80

## Goal
Phase 5 measures the quality of the specs that the intake model writes. The evalkit tool (`python -m evalkit run CASES --model-cmd "..."`) runs a command that reads a prompt on stdin and writes the answer on stdout. This task adds that command for specdesk: it asks the intake model one request, prints the answer, and adds one last line that a case can check. Tasks 001 to 034 exist and are merged.

## Scope
- `specdesk/evalmodel.py` (new): `answer(request: str, *, turn, project_dir: Path | None = None) -> str` and `main(argv: list[str] | None = None, turn=None, stdin=None, stdout=None) -> int`
  - `turn` is a callable with the signature `turn(prompt, system_prompt) -> Iterator[StreamEvent]`; by default it calls `specdesk.runner.run_turn` with `system_prompt` set, `tools`, `allowed_tools` and `disallowed_tools` set to `READ_ONLY_TOOLS` and `BLOCKED_TOOLS` of `specdesk.intake`, and `base` from `--claude-cmd` (default `claude`, split like a POSIX shell line) and `cwd` from `--project`
  - the system prompt is `INTAKE_PROMPT` and nothing else (no project summary), so that a run does not depend on the project state
  - the text of the events of kind `text` is joined; an event of kind `result` with `is_error` set raises `ClaudeError`
  - the answer is the joined text, a newline, and one final line: `[spec_check: N problems]` when the reply is a spec (`N` is the number of problems from `check_spec(markdown, project_dir)`), `[reply: questions]` for questions, `[reply: chat]` for plain text; the final line is the last line of the output
  - `main` reads the request from stdin (UTF-8), writes the answer to stdout (UTF-8) and returns 0; when `ClaudeError` is raised it prints the message to stderr and returns 1
- `tests/test_evalmodel.py` (new)
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/intake.py`, `specdesk/spec_check.py`, `specdesk/runner.py`, `specdesk/api.py`, `specdesk/handling.py`, `specdesk/__main__.py`, `panel/`, `scripts/`

## Acceptance criteria
1. A reply with a valid spec gives the text, then `[spec_check: 0 problems]` as the last line; a spec with problems gives the right count (for example `[spec_check: 2 problems]`, and `1 problems` is not special-cased).
2. A reply with `<questions>` ends with `[reply: questions]`; a reply with no tags ends with `[reply: chat]`.
3. The system prompt passed to `turn` equals `INTAKE_PROMPT` exactly.
4. The default `turn` builds its tools from `READ_ONLY_TOOLS` and `BLOCKED_TOOLS` (checked on the arguments handed to a fake `run_turn`, no real claude).
5. `main` reads the request from the given stdin object and writes only the answer to the given stdout object; an error event gives exit code 1, a message on stderr and nothing on stdout.
6. `python -m specdesk.evalmodel` works as a module (it has an `if __name__ == "__main__"` guard that exits with the return of `main`).
7. No test starts a real `claude`.

## Tests
One test per criterion with a fake `turn` that yields `StreamEvent` objects; criterion 4 monkeypatches `run_turn` in `specdesk.evalmodel`.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | A spec reply gives the text and `[spec_check: N problems]` with the right count | `test_a_spec_ends_with_the_number_of_its_problems` |
| 2 | Questions end with `[reply: questions]`, untagged text with `[reply: chat]` | `test_questions_and_chat_are_named_in_the_last_line` |
| 3 | The system prompt passed to `turn` equals `INTAKE_PROMPT` | `test_the_system_prompt_is_the_intake_prompt_only` |
| 4 | The default `turn` builds its tools from `READ_ONLY_TOOLS` and `BLOCKED_TOOLS` | `test_the_default_turn_runs_claude_with_the_intake_tools` |
| 5 | `main` reads the given stdin and writes only the answer; an error event gives exit 1, a message on stderr, nothing on stdout | `test_main_writes_only_the_answer_and_reports_an_error` |
| 6 | `python -m specdesk.evalmodel` works as a module and exits with the return of `main` | `test_it_runs_as_a_module_and_exits_with_the_return_of_main` |
| 7 | No test starts a real `claude` | no single test; the tests in `tests/test_evalmodel.py` inject `turn`, replace `run_turn`, or (module test) name a command that does not exist |

## Changed files
- `specdesk/evalmodel.py` (new)
- `tests/test_evalmodel.py` (new)
- `docs/DECISIONS.md` (entry 37)
- `Docs/Reports/035.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`: 384 pytest tests passed (2 deprecation warnings from dependencies), 33 panel tests passed, panel build succeeded. Before the implementation, the run failed at collection because `specdesk.evalmodel` did not exist.

## Notes
- Without `--project`, claude runs in the current directory and the paths a spec names are not checked.
- The answer has no newline after the last line.

## Left to do
Nothing in the specification. The command was not tried with a real `claude` or with evalkit.

```
