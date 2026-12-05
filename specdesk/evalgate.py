"""Let a change of the intake prompt in only with an eval run that did not get worse: `python -m specdesk.evalgate`."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from specdesk.intake import INTAKE_PROMPT

DEFAULT_BASELINE = Path(__file__).resolve().parent.parent / "evals" / "baseline.json"
RUN_COPY = "baseline-run.json"
CHANGED = (
    "the intake prompt changed since the baseline: run the cases and accept the run with "
    "python -m specdesk.evalgate accept RUN.json"
)


def prompt_hash(prompt: str = INTAKE_PROMPT) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _read_json(path: Path):
    return json.loads(path.read_bytes().decode("utf-8"))


def check(baseline_path: Path) -> list[str]:
    """Return the problems of the baseline; an empty list means the prompt is the accepted one."""
    try:
        baseline = _read_json(baseline_path)
    except (OSError, ValueError) as error:
        return [f"cannot read the baseline {baseline_path}: {error}"]
    if not isinstance(baseline, dict) or not isinstance(baseline.get("prompt_sha256"), str):
        return [f"the baseline {baseline_path} has no string prompt_sha256"]
    if baseline["prompt_sha256"] != prompt_hash():
        return [CHANGED]
    return []


def _previous_run(baseline_path: Path) -> Path | None:
    try:
        baseline = _read_json(baseline_path)
    except (OSError, ValueError):
        return None
    name = baseline.get("run") if isinstance(baseline, dict) else None
    if not isinstance(name, str):
        return None
    path = baseline_path.parent / name
    return path if path.is_file() else None


def _refusal(run) -> str:
    """Say why a run cannot be accepted, or return "" when all its results passed."""
    if not isinstance(run, dict):
        return "the run is not a JSON object"
    if run.get("schema") != 1:
        return 'the run has no "schema": 1'
    if not isinstance(run.get("run_id"), str):
        return "the run has no string run_id"
    results = run.get("results")
    if not isinstance(results, list) or not results:
        return "the run has no list of results, or the list is empty"
    failed = {}  # a dict keeps the order and lists a repeated case once
    for result in results:
        if not isinstance(result, dict):
            return "a result is not a JSON object"
        if not isinstance(result.get("case_id"), str):
            return "a result has no string case_id"
        case_id = result["case_id"]
        if "error" not in result:
            return f"the result of {case_id} has no error field"
        checks = result.get("checks")
        if not isinstance(checks, list):
            return f"the result of {case_id} has no list of checks"
        if not all(isinstance(item, dict) and isinstance(item.get("passed"), bool) for item in checks):
            return f"a check of {case_id} has no boolean passed"
        if result["error"] is not None or not checks or not all(item["passed"] for item in checks):
            failed[case_id] = None
    return f"cases that did not pass: {', '.join(failed)}" if failed else ""


def accept(baseline_path: Path, run_path: Path, *, compare=subprocess.run) -> tuple[bool, str]:
    """Make the run the new baseline, unless it is worse than the previous one or has a result that did not pass."""
    previous = _previous_run(baseline_path)
    if previous:
        done = compare(
            [sys.executable, "-m", "evalkit", "compare", str(previous), str(run_path), "--fail-on-regression"],
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            text=True,
        )
        if done.returncode != 0:
            return False, f"{done.stdout}{done.stderr}"

    try:
        content = run_path.read_bytes()
        run = json.loads(content.decode("utf-8"))
    except (OSError, ValueError) as error:
        return False, f"cannot read the run {run_path}: {error}"
    refusal = _refusal(run)
    if refusal:
        return False, refusal

    # the bytes that were checked are written, also when the run file is the old copy itself
    (baseline_path.parent / RUN_COPY).write_bytes(content)
    baseline = {"prompt_sha256": prompt_hash(), "run": RUN_COPY}
    baseline_path.write_text(json.dumps(baseline) + "\n", encoding="utf-8", newline="\n")
    return True, f"accepted {run_path} as the new baseline in {baseline_path}"


def main(argv: list[str] | None = None, compare=subprocess.run) -> int:
    parser = argparse.ArgumentParser(prog="specdesk.evalgate", description="Gate changes of the intake prompt.")
    commands = parser.add_subparsers(dest="command", required=True)
    check_command = commands.add_parser("check", help="fail when the prompt changed since the baseline")
    accept_command = commands.add_parser("accept", help="make an evalkit run the new baseline")
    accept_command.add_argument("run", type=Path, metavar="RUN")
    for command in (check_command, accept_command):
        command.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE, help="default: %(default)s")
    args = parser.parse_args(argv)

    if args.command == "check":
        problems = check(args.baseline)
        for problem in problems:
            print(problem)
        return 1 if problems else 0

    accepted, message = accept(args.baseline, args.run, compare=compare)
    print(message)
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.exit(main())
