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
