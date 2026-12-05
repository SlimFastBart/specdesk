# Review brief for task 020
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 3904e3311eef8e69d28ee309e255a23a4767f2d6 (git diff 3904e3311eef8e69d28ee309e255a23a4767f2d6...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-020.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 CLAUDE.md                    |   2 +
 Docs/Reports/020.md          |  27 +++++++++
 Docs/Reports/jobbase-020.txt |   1 +
 docs/DECISIONS.md            |   8 +++
 scripts/verify.py            |  33 +++++++++++
 spec-forge.json              |   2 +-
 tests/test_verify_script.py  | 137 +++++++++++++++++++++++++++++++++++++++++++
 7 files changed, 209 insertions(+), 1 deletion(-)
```

## Spec
```
# Task 020: one verify command for the server and the panel

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
The project gets a React and TypeScript panel in the folder `panel/` (already in the repository with its dependencies listed in `panel/package.json`; the owner installs them with `npm ci`). The verify command of spec-forge runs one program without a shell, so a script has to run the Python tests and then the panel's tests and build. Tasks 001 to 019 exist and are merged.

## Scope
- `scripts/verify.py` (new): `main(run=subprocess.run, root: Path = <repository root>, which=shutil.which) -> int` and `if __name__ == "__main__": raise SystemExit(main())`
- `spec-forge.json`: the `verify` value becomes `uv run --with pytest --with httpx python scripts/verify.py`
- `tests/test_verify_script.py` (new): tests that load the script with `importlib` from its path and pass a fake `run` and `which`
- `CLAUDE.md`: add two rules to the list (panel logic and components are tested with Vitest; panel tests never call a real server, they inject `fetch`)
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- everything under `specdesk/`, `panel/`, and the other tests

## Acceptance criteria
1. `main` first runs `[sys.executable, "-m", "pytest", "-q"]` in `root`; a non-zero exit code is returned at once and nothing else runs.
2. When `root/panel/package.json` does not exist, `main` returns the pytest exit code and runs nothing else.
3. When it exists and `root/panel/node_modules` exists, `main` then runs `<npm> --prefix panel test` and `<npm> --prefix panel run build` in `root`, one after the other, with `<npm>` the path `which("npm")` returns; the first non-zero code is returned; zero when all pass.
4. When `package.json` exists but `node_modules` does not, or `which("npm")` is `None`, `main` prints one line starting with `panel:` that names what is missing and returns 1 without running the panel commands.
5. Every command is a list of strings run without a shell; `main` itself never reads the environment or the real file system outside `root`.
6. `spec-forge.json` has the new verify command as a valid JSON file with its other keys unchanged (a test reads it).

## Tests
Each criterion has its own test; no real pytest, npm or model runs inside a test.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|-----------|------|
| 1 | pytest runs first in `root`; a non-zero code is returned at once | `test_pytest_failure_is_returned_at_once` |
| 2 | without `panel/package.json` only pytest runs and its code is returned | `test_without_panel_only_pytest_runs` |
| 3 | panel tests, then build, with the npm from `which`; first non-zero code, else zero | `test_panel_tests_and_build_run_in_order` |
| 4 | missing `node_modules` or npm: one `panel:` line, return 1, no panel commands | `test_missing_requirement_is_named_and_fails` |
| 5 | commands are string lists without a shell; no environment reads, nothing read outside `root` | `test_commands_are_string_lists_without_shell_or_environment` (commands, shell, environment); the file system part by reading `scripts/verify.py`, which only checks paths under `root` |
| 6 | `spec-forge.json` is valid JSON with the new verify command and the other keys unchanged | `test_spec_forge_config_uses_the_verify_script` |

## Changed files
- `scripts/verify.py` (new)
- `tests/test_verify_script.py` (new)
- `spec-forge.json`
- `CLAUDE.md`
- `docs/DECISIONS.md` (entry 24)
- `Docs/Reports/020.md` (this report)

## Test result
`uv run --with pytest --with httpx python -m pytest -q`: 268 passed, 2 warnings (deprecation warnings from FastAPI and Starlette).
Before `scripts/verify.py` existed and `spec-forge.json` changed, the 11 new test cases failed and the other 257 passed.

## What is left to do
- The new verify command itself (`python scripts/verify.py`), with the real npm tests and build, was not run: this session allows only the pytest command.
- Every checkout that is verified needs `npm ci` in `panel/`. This working copy has `panel/node_modules` (vite, vitest and typescript were found).

```
