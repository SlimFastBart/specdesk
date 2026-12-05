"""Issues and the pull request button over HTTP; gh and git are fakes, and starting any process fails the test."""

import inspect
import subprocess

import pytest
from fastapi.testclient import TestClient

from specdesk import api, github, pullrequest
from specdesk.github import GithubError, Issue, issue_prompt
from specdesk.pullrequest import PullRequestError
from specdesk.store import Store

ISSUE = Issue(12, "Search is slow", "It takes ten seconds.", "https://example.test/12", ("bug", "ui"))


@pytest.fixture(autouse=True)
def no_processes(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError(f"a process was started: {args}")

    monkeypatch.setattr(subprocess, "Popen", refuse)


class FakeIssues:
    def __init__(self, issues=(ISSUE,), error=None):
        self.issues = list(issues)
        self.error = error
        self.calls = []

    def list_issues(self, project_dir):
        self.calls.append(("list", project_dir))
        if self.error:
            raise self.error
        return self.issues

    def get_issue(self, project_dir, number):
        self.calls.append(("get", project_dir, number))
        if self.error:
            raise self.error
        return next(issue for issue in self.issues if issue.number == number)


class FakeOpener:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def __call__(self, project_dir, number, issue=None):
        self.calls.append((project_dir, number, issue))
        if self.error:
            raise self.error
        return "https://example.test/pull/3"


def no_model(*args):
    raise AssertionError("the model was called")


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


def client_for(store, project_dir, issues=None, opener=None):
    return TestClient(api.create_app(store, no_model, project_dir, issue_source=issues or FakeIssues(),
                                     pr_opener=opener or FakeOpener()))


def test_issues_are_listed_without_their_body(store, tmp_path):
    issues = FakeIssues()
    with client_for(store, tmp_path, issues) as client:
        response = client.get("/api/issues")
    assert response.status_code == 200
    assert response.json() == {"issues": [
        {"number": 12, "title": "Search is slow", "url": "https://example.test/12", "labels": ["bug", "ui"]}
    ]}
    assert issues.calls == [("list", tmp_path)]


def test_a_github_error_on_the_list_is_502(store, tmp_path):
    with client_for(store, tmp_path, FakeIssues(error=GithubError("gh-failed", "not signed in"))) as client:
        response = client.get("/api/issues")
    assert (response.status_code, response.json()) == (502, {"detail": "gh-failed: not signed in"})


@pytest.mark.parametrize("folder", [None, "missing"])
def test_without_a_project_folder_the_routes_are_404(store, tmp_path, folder):
    issues, opener = FakeIssues(), FakeOpener()
    with client_for(store, folder and tmp_path / folder, issues, opener) as client:
        responses = [client.get("/api/issues"), client.post("/api/issues/12/conversation"),
                     client.post("/api/tasks/031/pr", json={})]
    assert [response.status_code for response in responses] == [404, 404, 404]
    assert issues.calls == opener.calls == []
    assert store.conversations() == []


def test_an_issue_becomes_a_conversation_with_a_draft_and_no_message(store, tmp_path):
    issues = FakeIssues()
    with client_for(store, tmp_path, issues) as client:
        response = client.post("/api/issues/12/conversation")
    assert response.status_code == 201
    [conversation] = store.conversations()
    assert response.json() == {"conversation_id": conversation.id, "draft": issue_prompt(ISSUE)}
    assert (conversation.title, conversation.messages) == ("Issue #12: Search is slow", 0)
    assert issues.calls == [("get", tmp_path, 12)]


def test_an_unknown_issue_is_502_and_creates_nothing(store, tmp_path):
    with client_for(store, tmp_path, FakeIssues(error=GithubError("gh-failed", "no such issue"))) as client:
        response = client.post("/api/issues/99/conversation")
    assert (response.status_code, response.json()) == (502, {"detail": "gh-failed: no such issue"})
    assert store.conversations() == []


@pytest.mark.parametrize("number", ["0", "-1", "abc", "1.5", "9" * 5000])
def test_an_issue_number_that_is_not_a_positive_integer_is_404(store, tmp_path, number):
    issues = FakeIssues()
    with client_for(store, tmp_path, issues) as client:
        response = client.post(f"/api/issues/{number}/conversation")
    assert response.status_code == 404
    assert issues.calls == []
    assert store.conversations() == []


@pytest.mark.parametrize("body, issue", [({"issue": 12}, 12), ({}, None)])
def test_a_pull_request_is_opened(store, tmp_path, body, issue):
    opener = FakeOpener()
    with client_for(store, tmp_path, opener=opener) as client:
        response = client.post("/api/tasks/031/pr", json=body)
    assert (response.status_code, response.json()) == (201, {"url": "https://example.test/pull/3"})
    assert opener.calls == [(tmp_path, "031", issue)]


@pytest.mark.parametrize("reason, status", [
    ("unknown-task", 404), ("no-branch", 404), ("not-green", 409),
    ("push-failed", 502), ("pr-failed", 502), ("gh-missing", 502),
])
def test_pull_request_errors_have_their_status(store, tmp_path, reason, status):
    with client_for(store, tmp_path, opener=FakeOpener(PullRequestError(reason, "what happened"))) as client:
        response = client.post("/api/tasks/031/pr", json={})
    assert response.status_code == status
    expected = f"{reason}: what happened" if status == 502 else reason
    assert response.json() == {"detail": expected}


def test_a_pull_request_needs_a_json_body(store, tmp_path):
    opener = FakeOpener()
    with client_for(store, tmp_path, opener=opener) as client:
        # what another web page could send without asking the browser first
        responses = [client.post("/api/tasks/031/pr"),
                     client.post("/api/tasks/031/pr", content="{}", headers={"Content-Type": "text/plain"})]
    assert [response.status_code for response in responses] == [422, 422]
    assert opener.calls == []


def test_the_defaults_are_the_module_functions():
    parameters = inspect.signature(api.create_app).parameters
    assert parameters["issue_source"].default is github
    assert parameters["pr_opener"].default is pullrequest.open_pull_request
