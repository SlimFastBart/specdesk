"""The gate that lets a prompt change in only with an eval run that did not get worse."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from specdesk.evalgate import accept, check, main, prompt_hash
from specdesk.intake import INTAKE_PROMPT

CURRENT = hashlib.sha256(INTAKE_PROMPT.encode("utf-8")).hexdigest()
CHANGED = (
    "the intake prompt changed since the baseline: run the cases and accept the run with "
    "python -m specdesk.evalgate accept RUN.json"
)
REAL_BASELINE = Path(__file__).resolve().parent.parent / "evals" / "baseline.json"
PASSED = [{"passed": True, "detail": ""}]


@pytest.fixture(autouse=True)
def no_processes(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError(f"a test started a process: {args}")

    monkeypatch.setattr(subprocess, "Popen", refuse)


class Compare:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.calls = []
        self.result = (returncode, stdout, stderr)

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        return subprocess.CompletedProcess(args, *self.result)


def result(case_id="a", attempt=1, error=None, checks=PASSED):
    return {"case_id": case_id, "attempt": attempt, "output": "x", "error": error, "seconds": 0.1, "checks": checks}


def run_text(*results, run_id="r1"):
    run = {"schema": 1, "run_id": run_id, "model": "m", "started": "t", "results": list(results), "meta": {}}
    return json.dumps(run)


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def files(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def with_previous(folder):
    """A baseline of an older prompt that names an accepted run."""
    write(folder / "baseline-run.json", run_text(result(), run_id="r0"))
    return write(folder / "baseline.json", json.dumps({"prompt_sha256": "old", "run": "baseline-run.json"}))


def test_prompt_hash_is_the_sha256_of_the_intake_prompt():
    assert prompt_hash() == CURRENT
    assert prompt_hash("zażółć") == hashlib.sha256("zażółć".encode("utf-8")).hexdigest()


def test_check_accepts_a_baseline_with_the_current_hash(tmp_path):
    baseline = write(tmp_path / "baseline.json", json.dumps({"prompt_sha256": CURRENT, "run": None}))

    assert check(baseline) == []


@pytest.mark.parametrize("text", [None, "{", "{}", "[]", '{"prompt_sha256": 1}'])
def test_check_reports_one_problem_for_an_unusable_baseline(tmp_path, text):
    baseline = tmp_path / "baseline.json"
    if text is not None:
        write(baseline, text)

    problems = check(baseline)

    assert len(problems) == 1
    assert problems != [CHANGED]


def test_check_reports_a_changed_prompt(tmp_path):
    baseline = write(tmp_path / "baseline.json", json.dumps({"prompt_sha256": "old"}))

    assert check(baseline) == [CHANGED]


@pytest.mark.parametrize(
    "text",
    [
        None,
        '{"prompt_sha256": "old", "run": null}',
        '{"prompt_sha256": "old", "run": "gone.json"}',
    ],
)
def test_accept_without_a_previous_run_writes_the_baseline(tmp_path, text):
    folder = tmp_path / "evals"
    folder.mkdir()
    baseline = folder / "baseline.json"
    if text is not None:
        write(baseline, text)
    run = write(tmp_path / "new.json", run_text(result("a"), result("b")))
    compare = Compare()

    accepted, message = accept(baseline, run, compare=compare)

    assert accepted, message
    assert compare.calls == []
    assert (folder / "baseline-run.json").read_bytes() == run.read_bytes()
    assert baseline.read_bytes().endswith(b"}\n")
    assert json.loads(baseline.read_text(encoding="utf-8")) == {"prompt_sha256": CURRENT, "run": "baseline-run.json"}


def test_accept_compares_with_the_previous_run(tmp_path):
    baseline = with_previous(tmp_path)
    run = write(tmp_path / "new.json", run_text(result()))
    compare = Compare()

    accepted, message = accept(baseline, run, compare=compare)

    assert accepted, message
    [(args, kwargs)] = compare.calls
    previous = str(tmp_path / "baseline-run.json")
    assert args == [sys.executable, "-m", "evalkit", "compare", previous, str(run), "--fail-on-regression"]
    assert kwargs == {"encoding": "utf-8", "errors": "replace", "capture_output": True, "text": True}
    assert (tmp_path / "baseline-run.json").read_bytes() == run.read_bytes()
    assert check(baseline) == []


def test_accept_refuses_a_regression_and_changes_nothing(tmp_path):
    baseline = with_previous(tmp_path)
    run = write(tmp_path / "new.json", run_text(result()))
    before = files(tmp_path)

    accepted, message = accept(baseline, run, compare=Compare(1, "case a got worse\n", "warning\n"))

    assert not accepted
    assert "case a got worse" in message
    assert "warning" in message
    assert files(tmp_path) == before


@pytest.mark.parametrize("previous", [False, True])
@pytest.mark.parametrize(
    "failed",
    [
        result("bad", error="timeout"),
        result("bad", checks=[]),
        result("bad", checks=[*PASSED, {"passed": False, "detail": "no"}]),
    ],
)
def test_accept_refuses_a_failed_result_and_names_its_case(tmp_path, previous, failed):
    baseline = with_previous(tmp_path) if previous else tmp_path / "baseline.json"
    run = write(tmp_path / "new.json", run_text(result("good"), failed, {**failed, "attempt": 2}))
    before = files(tmp_path)

    accepted, message = accept(baseline, run, compare=Compare())

    assert not accepted
    assert message.count("bad") == 1
    assert "good" not in message
    assert files(tmp_path) == before


@pytest.mark.parametrize("previous", [False, True])
@pytest.mark.parametrize(
    ("text", "said"),
    [
        (None, "cannot read"),
        ("{", "cannot read"),
        ("[]", "object"),
        (json.dumps({"run_id": "r", "results": [result()]}), "schema"),
        (json.dumps({"schema": 2, "run_id": "r", "results": [result()]}), "schema"),
        (json.dumps({"schema": 1, "results": [result()]}), "run_id"),
        (json.dumps({"schema": 1, "run_id": "r"}), "results"),
        (run_text(), "results"),
        (run_text("a"), "object"),
        (run_text({"error": None, "checks": PASSED}), "case_id"),
        (run_text({"case_id": "a", "checks": PASSED}), "error"),
        (run_text({"case_id": "a", "error": None}), "checks"),
        (run_text(result(checks=["yes"])), "passed"),
        (run_text(result(checks=[{"detail": ""}])), "passed"),
        (run_text(result(checks=[{"passed": "true"}])), "passed"),
    ],
)
def test_accept_refuses_a_file_that_is_not_an_evalkit_run(tmp_path, previous, text, said):
    baseline = with_previous(tmp_path) if previous else tmp_path / "baseline.json"
    run = tmp_path / "new.json"
    if text is not None:
        write(run, text)
    before = files(tmp_path)

    accepted, message = accept(baseline, run, compare=Compare())

    assert not accepted
    assert said in message
    assert files(tmp_path) == before


def test_main_check_prints_the_problems(tmp_path, capsys):
    baseline = write(tmp_path / "baseline.json", json.dumps({"prompt_sha256": "old"}))

    assert main(["check", "--baseline", str(baseline)]) == 1
    assert capsys.readouterr().out == CHANGED + "\n"

    write(baseline, json.dumps({"prompt_sha256": CURRENT}))

    assert main(["check", "--baseline", str(baseline)]) == 0
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(("returncode", "code"), [(0, 0), (1, 1)])
def test_main_accept_returns_the_result_of_accept(tmp_path, capsys, returncode, code):
    baseline = with_previous(tmp_path)
    run = write(tmp_path / "new.json", run_text(result()))
    compare = Compare(returncode, "compared\n")

    assert main(["accept", str(run), "--baseline", str(baseline)], compare=compare) == code
    assert len(compare.calls) == 1
    assert capsys.readouterr().out.strip()


def test_the_readme_has_the_eval_section_and_its_three_commands():
    readme = (REAL_BASELINE.parent.parent / "README.md").read_text(encoding="utf-8")

    assert readme.splitlines().count("## Evaluating the intake prompt") == 1
    for command in (
        'python -m evalkit run evals/intake.jsonl --model-cmd "python -m specdesk.evalmodel" --out runs',
        "python -m specdesk.evalgate accept runs/<run>.json",
        "python -m specdesk.evalgate check",
    ):
        assert command in readme


def test_the_repository_baseline_passes_the_check(capsys):
    assert check(REAL_BASELINE) == []
    assert main(["check"]) == 0
    assert REAL_BASELINE.read_bytes().endswith(b"\n")
