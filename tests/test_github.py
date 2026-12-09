import ast
import inspect
import json
import subprocess

import pytest

from specdesk import github
from specdesk.github import GithubError, Issue, get_issue, issue_prompt, list_issues

GH = "C:/tools/gh.exe"
FIELDS = "number,title,body,url,labels"


def item(number=7, **extra):
    return {"number": number, "title": f"Title {number}", "body": "Text", "url": f"https://example.test/{number}",
            "labels": [{"name": "bug", "color": "red"}, {"name": "ui"}], **extra}


class FakeRun:
    def __init__(self, stdout="[]", returncode=0, stderr="", error=None):
        self.result = subprocess.CompletedProcess([], returncode, stdout, stderr)
        self.error = error
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        if self.error:
            raise self.error
        return self.result


def which(name):
    return GH if name == "gh" else None


def both(tmp_path, run, which=which):
    return [lambda: list_issues(tmp_path, run=run, which=which), lambda: get_issue(tmp_path, 7, run=run, which=which)]


def failure(call):
    with pytest.raises(GithubError) as caught:
        call()
    return caught.value


def test_list_issues_runs_gh_and_keeps_order(tmp_path):
    run = FakeRun(json.dumps([item(9), item(3)]))
    issues = list_issues(tmp_path, limit=5, run=run, which=which)
    assert run.calls == [([GH, "issue", "list", "--state", "open", "--limit", "5", "--json", FIELDS],
                          {"cwd": tmp_path, "capture_output": True, "text": True, "encoding": "utf-8"})]
    assert issues[0] == Issue(9, "Title 9", "Text", "https://example.test/9", ("bug", "ui"))
    assert [issue.number for issue in issues] == [9, 3]


def test_list_issues_default_limit_is_30(tmp_path):
    run = FakeRun()
    assert list_issues(tmp_path, run=run, which=which) == []
    assert run.calls[0][0][6] == "30"


def test_get_issue_runs_gh_view(tmp_path):
    run = FakeRun(json.dumps(item(7)))
    issue = get_issue(tmp_path, 7, run=run, which=which)
    assert run.calls == [([GH, "issue", "view", "7", "--json", FIELDS],
                          {"cwd": tmp_path, "capture_output": True, "text": True, "encoding": "utf-8"})]
    assert issue == Issue(7, "Title 7", "Text", "https://example.test/7", ("bug", "ui"))


def test_missing_gh_is_gh_missing(tmp_path):
    run = FakeRun()
    for call in both(tmp_path, run, which=lambda name: None):
        assert failure(call).reason == "gh-missing"
    assert run.calls == []


def test_non_zero_exit_is_gh_failed_with_first_stderr_line(tmp_path):
    for call in both(tmp_path, FakeRun(returncode=1, stderr="\n  \nnot a git repository\nmore\n")):
        error = failure(call)
        assert (error.reason, error.detail) == ("gh-failed", "not a git repository")


def test_non_zero_exit_without_stderr_has_empty_detail(tmp_path):
    for call in both(tmp_path, FakeRun(returncode=1)):
        error = failure(call)
        assert (error.reason, error.detail) == ("gh-failed", "")


def test_os_error_is_gh_failed(tmp_path):
    for call in both(tmp_path, FakeRun(error=OSError("cannot start"))):
        error = failure(call)
        assert (error.reason, error.detail) == ("gh-failed", "cannot start")


@pytest.mark.parametrize("stdout", ["", "not json", "null", "5", '"text"', "{}"])
def test_unusable_output_is_bad_output(tmp_path, stdout):
    for call in both(tmp_path, FakeRun(stdout)):
        assert failure(call).reason == "bad-output"


@pytest.mark.parametrize("key", ["number", "title"])
def test_item_without_number_or_title_is_bad_output(tmp_path, key):
    broken = item()
    del broken[key]
    assert failure(lambda: list_issues(tmp_path, run=FakeRun(json.dumps([item(), broken])), which=which)).reason == "bad-output"
    assert failure(lambda: get_issue(tmp_path, 7, run=FakeRun(json.dumps(broken)), which=which)).reason == "bad-output"


def test_missing_body_and_labels_get_defaults(tmp_path):
    bare = item()
    del bare["body"], bare["labels"]
    listed = list_issues(tmp_path, run=FakeRun(json.dumps([bare])), which=which)[0]
    viewed = get_issue(tmp_path, 7, run=FakeRun(json.dumps(bare)), which=which)
    for issue in (listed, viewed):
        assert (issue.body, issue.labels) == ("", ())


def test_issue_prompt_is_title_line_body_and_url():
    issue = Issue(7, "Search is slow", "First line.\n\nSecond *line*.", "https://example.test/7", ("bug",))
    assert issue_prompt(issue) == (
        "GitHub issue #7: Search is slow\n\nFirst line.\n\nSecond *line*.\n\nhttps://example.test/7"
    )


@pytest.mark.parametrize("body", ["", " \n"])
def test_issue_prompt_leaves_out_an_empty_body(body):
    issue = Issue(7, "Search is slow", body, "https://example.test/7", ())
    assert issue_prompt(issue) == "GitHub issue #7: Search is slow\n\nhttps://example.test/7"


def test_module_reads_no_environment_token_or_file():
    tree = ast.parse(inspect.getsource(github))
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert imported == {"json", "shutil", "subprocess", "dataclasses", "pathlib"}
    used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    used |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not used & {"open", "read_text", "read_bytes", "environ", "getenv"}
