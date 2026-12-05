# Task 037: a prompt change must come with an eval that did not get worse

Status: todo   Depends on: 035, 036   Model: sonnet   Turns: 100

## Goal
The intake prompt decides the quality of every spec. A change to it must not go in unless a real run of the cases is not worse than the last accepted one. This task adds the gate: a baseline file that records the hash of the prompt and the accepted run, a check that fails when the prompt changed without a new baseline, and a command that accepts a new baseline only when evalkit finds no regression. Tasks 001 to 036 exist and are merged.

## Scope
- `specdesk/evalgate.py` (new)
  - `prompt_hash(prompt: str = INTAKE_PROMPT) -> str`: the hex SHA-256 of the prompt encoded as UTF-8
  - `check(baseline_path: Path) -> list[str]`: returns problems as messages; `[]` when the file exists, is a JSON object with a string `prompt_sha256`, and that value equals `prompt_hash()`; a missing file, invalid JSON or a missing field gives one message; a different hash gives the message `the intake prompt changed since the baseline: run the cases and accept the run with python -m specdesk.evalgate accept RUN.json`
  - `accept(baseline_path: Path, run_path: Path, *, compare=subprocess.run) -> tuple[bool, str]`: when `baseline_path` names a previous run (`"run"` is a path string, relative to the baseline file's folder) that exists, it runs `[sys.executable, "-m", "evalkit", "compare", <previous run>, <run_path>, "--fail-on-regression"]` through `compare` (no shell, `encoding="utf-8"`, `errors="replace"`, `capture_output=True`, `text=True`); a non-zero return code gives `(False, <the command's output>)` and changes nothing on disk; otherwise (or when there is no previous run) the new run must be a JSON object in the format that evalkit writes: `{"schema": 1, "run_id": ..., "results": [...]}` where each result has `case_id`, `error` and `checks` (a list of objects with a boolean `passed`); a result counts as passed when `error` is null, `checks` is not empty and every check has `passed` true; the run is refused with the `case_id` of each failed result (a case that ran several times is listed once) when any result did not pass, when `results` is empty, or when the JSON has another shape (a message that says what is missing); then the run is copied to `baseline-run.json` next to the baseline file and the baseline is rewritten as `{"prompt_sha256": <hash>, "run": "baseline-run.json"}` with a final newline; returns `(True, message)`
  - `main(argv=None, compare=subprocess.run) -> int` with the commands `check [--baseline PATH]` and `accept RUN [--baseline PATH]`; the default baseline path is `evals/baseline.json` relative to the repository root; `check` prints each problem and returns 1 when there is one; `accept` prints the message and returns 0 or 1
- `evals/baseline.json` (new): `{"prompt_sha256": "dab811d6981f4ea2055e38a9cf4efae8cba631a280c9bf21217239e22ca44f93", "run": null}` with a final newline (no run has been accepted yet; the first `accept` needs no previous run)
- `tests/test_evalgate.py` (new)
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/intake.py`, `specdesk/api.py`, `specdesk/__main__.py`, `evals/intake.jsonl`, `panel/`, `scripts/`, `README.md`

## Acceptance criteria
1. `prompt_hash()` equals the SHA-256 of `INTAKE_PROMPT` computed in the test with `hashlib`.
2. `check` returns `[]` for a baseline with the current hash, and one message for each of: missing file, invalid JSON, no `prompt_sha256`, another hash (with the message given above for the last).
3. `accept` with no previous run and a run in which all cases passed writes `baseline-run.json` and a baseline with the current hash and `"run": "baseline-run.json"`, and returns `True`.
4. `accept` with a previous run calls `compare` with exactly the argument list given above; with return code 1 it returns `False`, with the output of the command, and the baseline and `baseline-run.json` are byte for byte what they were before.
5. `accept` returns `False` and changes nothing when the new run has a result that did not pass (an `error`, no checks, or a check with `passed` false; the message names its `case_id`), when `results` is empty, or when the file is not in evalkit's format; also when there is no previous run.
6. `main check` returns 0 or 1 and prints the problems; `main accept` returns 0 or 1 by the result of `accept`.
7. The real file `evals/baseline.json` passes `check` (a test on the repository's own file).
8. No test starts a real `evalkit`, `claude` or `git`.

## Tests
One or more tests per criterion, with a temporary folder and a fake `compare` that records its arguments; the run files in the tests are written in evalkit's real format, for example `{"schema": 1, "run_id": "r1", "model": "m", "started": "t", "results": [{"case_id": "a", "attempt": 1, "output": "x", "error": null, "seconds": 0.1, "checks": [{"passed": true, "detail": ""}]}], "meta": {}}`.
