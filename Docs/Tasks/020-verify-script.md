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
