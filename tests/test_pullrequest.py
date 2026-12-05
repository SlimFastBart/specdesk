import json
import subprocess

import pytest

from specdesk.pullrequest import PullRequestError, open_pull_request

GH = "C:/tools/gh.exe"
URL = "https://github.com/example/demo/pull/5"
REV_PARSE = ["git", "rev-parse", "--verify", "--quiet", "refs/heads/task/007"]
PUSH = ["git", "push", "-u", "origin", "task/007"]
SHOW = ["git", "show", "task/007:Docs/Reports/007.md"]


def create(base="main"):
    return [GH, "pr", "create", "--base", base, "--head", "task/007", "--title", "Task 007: Add a thing",
            "--body-file", "-"]


class FakeRun:
    """Answers by command: "show", "rev-parse", "push" or "pr"; all but "show" succeed unless told otherwise."""

    def __init__(self, **results):
        self.results = {"show": (128, "", "fatal: invalid object name"), "rev-parse": (0, "abc\n", ""),
                        "push": (0, "", ""), "pr": (0, URL + "\n", ""), **results}
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        result = self.results[args[1]]
        if isinstance(result, OSError):
            raise result
        return subprocess.CompletedProcess(args, *result)

    @property
    def commands(self):
        return [args for args, _ in self.calls]


def which(name):
    return GH


@pytest.fixture
def project(tmp_path):
    write(tmp_path, "Docs/Tasks/007-thing.md", "# Task 007: Add a thing\n\nStatus: todo\n")
    write(tmp_path, "Docs/Reports/007.md", "Status: GREEN\n\n# Report 007\n\nVerdict: GREEN\n\n## More\n")
    return tmp_path


def write(project, name, text):
    path = project / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def failure(project, run, number="007", which=which):
    with pytest.raises(PullRequestError) as caught:
        open_pull_request(project, number, run=run, which=which)
    return caught.value


@pytest.mark.parametrize("number", ["008", "7", "0007", "007\n", "../007", "٠٠٧"])
def test_unknown_or_malformed_number_is_unknown_task(project, number):
    run = FakeRun()
    assert failure(project, run, number).reason == "unknown-task"
    assert run.calls == []


@pytest.mark.parametrize("report", [None, "no verdict\n", "Verdict: RED\n", "Verdict: NEEDS-EYES\n"])
def test_task_without_green_verdict_is_not_green(project, report):
    path = project / "Docs/Reports/007.md"
    path.unlink() if report is None else write(project, "Docs/Reports/007.md", report)
    run = FakeRun()
    assert failure(project, run).reason == "not-green"
    assert run.commands == ([SHOW] if report is None else [])


def test_missing_branch_is_no_branch(project):
    run = FakeRun(**{"rev-parse": (1, "", "")})
    assert failure(project, run).reason == "no-branch"
    assert run.commands == [REV_PARSE]
    assert run.calls[0][1]["cwd"] == project


@pytest.mark.parametrize("config, base", [
    (json.dumps({"baseBranch": "develop"}), "develop"),
    ("\ufeff" + json.dumps({"baseBranch": "develop"}), "develop"),
    (None, "main"),
    ("{}", "main"),
    ("not json", "main"),
    ("[]", "main"),
    (json.dumps({"baseBranch": 3}), "main"),
    (json.dumps({"baseBranch": ""}), "main"),
])
def test_base_branch_comes_from_spec_forge_json(project, config, base):
    if config is not None:
        write(project, "spec-forge.json", config)
    run = FakeRun()
    open_pull_request(project, "007", run=run, which=which)
    assert run.commands[-1] == create(base)


def test_pushes_then_creates_without_a_shell_in_the_project(project):
    run = FakeRun()
    open_pull_request(project, "007", run=run, which=which)
    assert run.commands == [REV_PARSE, PUSH, create()]
    for args, kwargs in run.calls:
        assert all(isinstance(arg, str) for arg in args)
        assert kwargs["cwd"] == project
        assert not kwargs.get("shell")
    assert run.calls[-1][1]["input"].endswith("Opened from specdesk.\n")


@pytest.mark.parametrize("step, reason", [("push", "push-failed"), ("pr", "pr-failed")])
def test_failing_command_gives_first_stderr_line(project, step, reason):
    run = FakeRun(**{step: (1, "", "\n  boom  \nmore\n")})
    error = failure(project, run)
    assert (error.reason, error.detail) == (reason, "boom")
    assert run.commands[-1][1] == step


@pytest.mark.parametrize("step, reason", [("rev-parse", "no-branch"), ("push", "push-failed"), ("pr", "pr-failed")])
def test_command_that_cannot_start_gives_the_reason_of_its_step(project, step, reason):
    error = failure(project, FakeRun(**{step: OSError("cannot start")}))
    assert (error.reason, error.detail) == (reason, "cannot start")


def test_missing_gh_is_gh_missing(project):
    run = FakeRun()
    assert failure(project, run, which=lambda name: None).reason == "gh-missing"
    assert "push" not in [args[1] for args in run.commands]


@pytest.mark.parametrize("issue, last", [(None, ""), (12, "Closes #12\n")])
def test_body_has_heading_verdict_origin_and_issue(project, issue, last):
    run = FakeRun()
    open_pull_request(project, "007", issue, run=run, which=which)
    assert run.calls[-1][1]["input"] == "# Report 007\nVerdict: GREEN\nOpened from specdesk.\n" + last


def test_body_without_a_heading_in_the_report(project):
    write(project, "Docs/Reports/007.md", "Verdict: GREEN\n")
    run = FakeRun()
    open_pull_request(project, "007", run=run, which=which)
    assert run.calls[-1][1]["input"] == "Verdict: GREEN\nOpened from specdesk.\n"


@pytest.mark.parametrize("goal, issue, last", [
    ("Fix GitHub issue #12.", None, "Closes #12\n"),
    ("fix github ISSUE #12, not GitHub issue #13", None, "Closes #12\n"),
    ("Fix GitHub issue #12.", 7, "Closes #7\n"),
    ("Fix issue #12 and #13.", 7, "Closes #7\n"),
    ("Fix issue #12.", None, ""),
])
def test_the_issue_comes_from_the_argument_or_the_spec(project, goal, issue, last):
    write(project, "Docs/Tasks/007-thing.md", f"# Task 007: Add a thing\n\nStatus: todo\n\n## Goal\n{goal}\n")
    run = FakeRun()
    open_pull_request(project, "007", issue, run=run, which=which)
    assert run.calls[-1][1]["input"] == "# Report 007\nVerdict: GREEN\nOpened from specdesk.\n" + last


def test_a_report_only_on_the_branch_opens_the_pull_request_and_fills_the_body(project):
    (project / "Docs/Reports/007.md").unlink()
    run = FakeRun(show=(0, "# Report 007\n\nVerdict: GREEN\n", ""))
    assert open_pull_request(project, "007", run=run, which=which) == URL
    assert run.commands == [SHOW, REV_PARSE, SHOW, PUSH, create()]
    assert run.calls[-1][1]["input"] == "# Report 007\nVerdict: GREEN\nOpened from specdesk.\n"


def test_returns_the_last_http_line_of_gh_stdout(project):
    run = FakeRun(pr=(0, f"https://example.test/first\n{URL}\nDone\n\n", ""))
    assert open_pull_request(project, "007", run=run, which=which) == URL


@pytest.mark.parametrize("stdout", ["", "created\n"])
def test_gh_stdout_without_url_is_pr_failed(project, stdout):
    assert failure(project, FakeRun(pr=(0, stdout, ""))).reason == "pr-failed"


@pytest.mark.parametrize("number, results, gh", [
    ("7", {}, GH),
    ("008", {}, GH),
    ("007", {"rev-parse": (1, "", "")}, GH),
    ("007", {}, None),
])
def test_nothing_is_pushed_when_a_check_fails(project, number, results, gh):
    run = FakeRun(**results)
    failure(project, run, number, which=lambda name: gh)
    assert not any("push" in args or "create" in args for args in run.commands)


@pytest.mark.parametrize("results", [{}, {"push": (1, "", "rejected")}, {"pr": (1, "", "exists")}])
def test_only_rev_parse_and_push_are_run_by_git(project, results):
    run = FakeRun(**results)
    try:
        open_pull_request(project, "007", run=run, which=which)
    except PullRequestError:
        pass
    expected = [REV_PARSE, PUSH] if "push" in results else [REV_PARSE, PUSH, create()]
    assert run.commands == expected
