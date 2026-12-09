"""The git actions on real, temporary repositories (no network, no model)."""

import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from specdesk import api, gitops
from specdesk.gitops import GitError
from specdesk.store import Store


def git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def repo(tmp_path):
    folder = tmp_path / "work"
    folder.mkdir()
    git(folder, "init", "-q", "-b", "main")
    git(folder, "config", "user.name", "Test")
    git(folder, "config", "user.email", "test@example.com")
    (folder / "a.txt").write_text("one\n", encoding="utf-8")
    git(folder, "add", "a.txt")
    git(folder, "commit", "-q", "-m", "first")
    return folder


@pytest.fixture
def remote(repo, tmp_path):
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "-u", "origin", "main")
    return bare


def test_status_lists_changed_new_and_staged_files(repo):
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    (repo / "b.txt").write_text("new\n", encoding="utf-8")
    (repo / "c.txt").write_text("staged\n", encoding="utf-8")
    git(repo, "add", "c.txt")
    current = gitops.status(repo)
    assert current.branch == "main" and current.upstream is None
    found = {change.path: (change.status, change.staged) for change in current.files}
    assert found == {"a.txt": ("modified", False), "b.txt": ("untracked", False), "c.txt": ("added", True)}


def test_status_of_a_clean_repo_is_empty_and_knows_the_upstream(repo, remote):
    current = gitops.status(repo)
    assert current.files == [] and current.upstream == "origin/main" and (current.ahead, current.behind) == (0, 0)


def test_commit_takes_only_the_chosen_files(repo):
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    (repo / "b.txt").write_text("new\n", encoding="utf-8")
    sha = gitops.commit(repo, ["b.txt"], "Add b", "because")
    assert git(repo, "show", "--name-only", "--format=%s%n%b", sha).split() == ["Add", "b", "because", "b.txt"]
    assert [change.path for change in gitops.status(repo).files] == ["a.txt"]


def test_commit_needs_a_summary_and_files(repo):
    with pytest.raises(GitError) as empty:
        gitops.commit(repo, ["a.txt"], "  ")
    with pytest.raises(GitError) as none:
        gitops.commit(repo, [], "Fix")
    assert (empty.value.reason, none.value.reason) == ("invalid", "nothing-to-commit")


@pytest.mark.parametrize("path", ["../outside.txt", "/etc/passwd", "-rf", "C:/Windows/x", "a/../../b", ""])
def test_paths_that_leave_the_project_are_refused(repo, path):
    with pytest.raises(GitError) as error:
        gitops.commit(repo, [path], "x")
    assert error.value.reason == "invalid"


def test_branches_create_and_switch(repo):
    gitops.new_branch(repo, "task/001-demo")
    assert gitops.status(repo).branch == "task/001-demo"
    gitops.checkout(repo, "main")
    assert gitops.status(repo).branch == "main" and set(gitops.branches(repo)) == {"main", "task/001-demo"}


@pytest.mark.parametrize("name", ["", "-x", "a..b", "x/", "x.lock", "a;rm", "--force"])
def test_bad_branch_names_are_refused(repo, name):
    with pytest.raises(GitError) as error:
        gitops.new_branch(repo, name)
    assert error.value.reason == "invalid"


def test_checkout_refuses_a_branch_that_does_not_exist(repo):
    with pytest.raises(GitError) as error:
        gitops.checkout(repo, "nope")
    assert error.value.reason == "failed"


def test_diff_of_a_changed_and_of_a_new_file(repo):
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    (repo / "b.txt").write_text("hello\n", encoding="utf-8")
    assert "-one" in gitops.diff(repo, "a.txt") and "+two" in gitops.diff(repo, "a.txt")
    assert "+hello" in gitops.diff(repo, "b.txt")


def test_log_and_revert_keep_history(repo):
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    sha = gitops.commit(repo, ["a.txt"], "Change a")
    assert gitops.log(repo)[0].subject == "Change a"
    gitops.revert(repo, sha)
    assert (repo / "a.txt").read_text(encoding="utf-8") == "one\n"
    assert [entry.subject for entry in gitops.log(repo)][1:] == ["Change a", "first"]
    with pytest.raises(GitError):
        gitops.revert(repo, "not a sha")


def test_push_sets_the_upstream_once_and_pull_is_fast_forward_only(repo, remote, tmp_path):
    gitops.new_branch(repo, "feature")
    (repo / "f.txt").write_text("f\n", encoding="utf-8")
    gitops.commit(repo, ["f.txt"], "Add f")
    gitops.push(repo)
    assert gitops.status(repo).upstream == "origin/feature"
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "-b", "feature", str(remote), str(other)], check=True)
    git(other, "config", "user.name", "Other")
    git(other, "config", "user.email", "other@example.com")
    (other / "g.txt").write_text("g\n", encoding="utf-8")
    git(other, "add", "g.txt")
    git(other, "commit", "-q", "-m", "Add g")
    git(other, "push", "-q")
    assert gitops.status(repo).behind == 0  # not fetched yet
    gitops.pull(repo)
    assert (repo / "g.txt").is_file()


def test_pull_refuses_a_diverged_branch(repo, remote, tmp_path):
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "-b", "main", str(remote), str(other)], check=True)
    git(other, "config", "user.name", "Other")
    git(other, "config", "user.email", "other@example.com")
    (other / "x.txt").write_text("x\n", encoding="utf-8")
    git(other, "add", "x.txt")
    git(other, "commit", "-q", "-m", "remote change")
    git(other, "push", "-q")
    (repo / "y.txt").write_text("y\n", encoding="utf-8")
    gitops.commit(repo, ["y.txt"], "local change")
    with pytest.raises(GitError) as error:
        gitops.pull(repo)
    assert error.value.reason == "failed"
    assert [entry.subject for entry in gitops.log(repo)] == ["local change", "first"]


def test_missing_git_is_reported(repo):
    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    with pytest.raises(GitError) as error:
        gitops.status(repo, run=no_git)
    assert error.value.reason == "git-missing"


def client_for(project_dir):
    return TestClient(api.create_app(Store(":memory:"), None, project_dir))


def test_the_routes_walk_through_a_commit(repo):
    client = client_for(repo)
    (repo / "n.txt").write_text("n\n", encoding="utf-8")
    state = client.get("/api/git").json()
    assert state["branch"] == "main" and state["branches"] == ["main"]
    assert state["files"] == [{"path": "n.txt", "status": "untracked", "staged": False}]
    assert "+n" in client.get("/api/git/diff", params={"path": "n.txt"}).json()["diff"]
    sent = client.post("/api/git/commit", json={"paths": ["n.txt"], "summary": "Add n"})
    assert sent.status_code == 201 and client.get("/api/git").json()["files"] == []
    assert client.get("/api/git/log").json()["commits"][0]["subject"] == "Add n"
    assert client.post("/api/git/branch", json={"name": "next"}).status_code == 201
    assert client.get("/api/git").json()["branch"] == "next"
    assert client.post("/api/git/checkout", json={"name": "main"}).status_code == 200


def test_the_routes_map_errors_to_status_codes(repo):
    client = client_for(repo)
    assert client.post("/api/git/branch", json={"name": "bad..name"}).status_code == 400
    assert client.post("/api/git/checkout", json={"name": "nope"}).status_code == 409
    assert client.post("/api/git/commit", json={"paths": [], "summary": "x"}).status_code == 409
    assert client.post("/api/git/revert", json={"sha": "zz"}).status_code == 400
    assert client.post("/api/git/push").status_code == 409  # no origin
    assert TestClient(api.create_app(Store(":memory:"), None, None)).get("/api/git").status_code == 404

def test_spaces_in_a_branch_name_become_dashes(repo):
    assert gitops.new_branch(repo, "  Test   branch  ") == "Test-branch"
    assert gitops.status(repo).branch == "Test-branch"


def test_a_commit_can_be_looked_into(repo):
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    (repo / "b.txt").write_text("new\n", encoding="utf-8")
    sha = gitops.commit(repo, ["a.txt", "b.txt"], "Change a, add b")
    files = {change.path: change.status for change in gitops.commit_files(repo, sha)}
    assert files == {"a.txt": "modified", "b.txt": "added"}
    assert "-one" in gitops.diff(repo, "a.txt", sha) and "+two" in gitops.diff(repo, "a.txt", sha)
    assert "+new" in gitops.diff(repo, "b.txt", sha)
    for bad in ("zz", "", "--all"):
        with pytest.raises(GitError):
            gitops.commit_files(repo, bad)
        with pytest.raises(GitError):
            gitops.diff(repo, "a.txt", bad or "x")


def test_the_routes_show_a_commit_and_clean_the_branch_name(repo):
    client = client_for(repo)
    (repo / "n.txt").write_text("n\n", encoding="utf-8")
    sha = client.post("/api/git/commit", json={"paths": ["n.txt"], "summary": "Add n"}).json()["sha"]
    assert client.get(f"/api/git/commits/{sha}/files").json()["files"] == [
        {"path": "n.txt", "status": "added", "staged": False}
    ]
    assert "+n" in client.get("/api/git/diff", params={"path": "n.txt", "sha": sha}).json()["diff"]
    assert client.post("/api/git/branch", json={"name": "my feature"}).json() == {"branch": "my-feature"}
    assert client.get("/api/git/commits/zz/files").status_code == 400


# --- phase 8: the agent's trail and merge ---

def make_task_branch(repo, number="007", body="work\n"):
    git(repo, "checkout", "-q", "-b", f"task/{number}")
    (repo / f"t{number}.txt").write_text(body, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", f"Job {number}")
    git(repo, "checkout", "-q", "main")


def test_log_marks_the_task_a_commit_belongs_to(repo):
    git(repo, "checkout", "-q", "-b", "task/007")
    (repo / "x.txt").write_text("x\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "Job 007: needs-eyes (exit 0)")
    by_subject = {entry.subject: entry.task for entry in gitops.log(repo)}
    assert by_subject["Job 007: needs-eyes (exit 0)"] == "007"
    assert by_subject["first"] is None


def test_task_commits_lists_only_that_task(repo):
    make_task_branch(repo, "007")
    make_task_branch(repo, "008")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge 007", "task/007")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge 008", "task/008")
    assert [entry.subject for entry in gitops.task_commits(repo, "007")] == ["Job 007"]
    assert gitops.task_commits(repo, "999") == []
    with pytest.raises(GitError) as bad:
        gitops.task_commits(repo, "7;rm")
    assert bad.value.reason == "invalid"


def test_merge_preview_shows_what_would_come_in(repo):
    make_task_branch(repo, "007")
    preview = gitops.merge_preview(repo, "task/007")
    assert [entry.subject for entry in preview.commits] == ["Job 007"]
    assert [change.path for change in preview.files] == ["t007.txt"]
    assert preview.can_merge is True


def test_merge_makes_a_merge_commit_and_keeps_history(repo):
    make_task_branch(repo, "007")
    sha = gitops.merge(repo, "task/007")
    assert sha and "t007.txt" in git(repo, "ls-files")
    assert git(repo, "log", "-1", "--format=%P").split().__len__() == 2


def test_merge_refuses_a_dirty_tree(repo):
    make_task_branch(repo, "007")
    (repo / "a.txt").write_text("dirty\n", encoding="utf-8")
    with pytest.raises(GitError) as error:
        gitops.merge(repo, "task/007")
    assert error.value.reason == "invalid" and "commit" in error.value.detail


def test_merge_conflict_is_aborted_and_names_the_files(repo):
    git(repo, "checkout", "-q", "-b", "task/007")
    (repo / "a.txt").write_text("branch\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "Job 007")
    git(repo, "checkout", "-q", "main")
    (repo / "a.txt").write_text("main\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "main change")
    preview = gitops.merge_preview(repo, "task/007")
    assert preview.can_merge is False and preview.conflicts == ["a.txt"]
    with pytest.raises(GitError) as error:
        gitops.merge(repo, "task/007")
    assert error.value.reason == "failed" and "a.txt" in error.value.detail
    assert gitops.status(repo).files == []
    assert (repo / "a.txt").read_text(encoding="utf-8") == "main\n"


def test_merge_rejects_bad_and_current_branch_names(repo):
    for name in ("bad..name", "main", "nope"):
        with pytest.raises(GitError):
            gitops.merge(repo, name)


def test_the_merge_routes(repo):
    make_task_branch(repo, "007")
    client = client_for(repo)
    preview = client.get("/api/git/merge-preview", params={"branch": "task/007"}).json()
    assert preview["can_merge"] is True and preview["files"][0]["path"] == "t007.txt"
    assert client.get("/api/git/log").json()["commits"][0]["task"] is None
    done = client.post("/api/git/merge", json={"name": "task/007"})
    assert done.status_code == 201 and done.json()["sha"]
    assert client.get("/api/tasks/007/commits").json()["commits"][0]["subject"] == "Job 007"
    assert client.post("/api/git/merge", json={"name": "task/007"}).status_code == 409


# --- phase 8, round 2: discard, stash, search, whole file, diverged pull, revert of a merge ---

def test_discard_restores_a_tracked_file_and_removes_an_untracked_one(repo):
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    (repo / "new.txt").write_text("new\n", encoding="utf-8")
    gitops.discard(repo, "a.txt")
    gitops.discard(repo, "new.txt")
    assert (repo / "a.txt").read_text(encoding="utf-8") == "one\n"
    assert not (repo / "new.txt").exists()
    assert gitops.status(repo).files == []


def test_discard_refuses_paths_outside_the_project(repo, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("keep\n", encoding="utf-8")
    for bad in ("../outside.txt", str(outside), "", "missing.txt"):
        with pytest.raises(GitError):
            gitops.discard(repo, bad)
    assert outside.read_text(encoding="utf-8") == "keep\n"


def test_stash_puts_changes_aside_and_pop_brings_them_back(repo):
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    (repo / "new.txt").write_text("new\n", encoding="utf-8")
    gitops.stash(repo, "half done")
    assert gitops.status(repo).files == []
    assert [entry.message for entry in gitops.stashes(repo)][0].endswith("half done")
    gitops.stash_pop(repo)
    assert gitops.stashes(repo) == []
    assert {change.path for change in gitops.status(repo).files} == {"a.txt", "new.txt"}


def test_stash_and_pop_with_nothing_to_do_say_so(repo):
    for action in (gitops.stash, gitops.stash_pop):
        with pytest.raises(GitError) as error:
            action(repo)
        assert error.value.reason == "nothing-to-commit"


def test_log_search_by_text_author_file_and_agent(repo):
    (repo / "b.txt").write_text("b\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Spec Agent", "commit", "-q", "-m", "Job 012: build the thing")
    (repo / "c.txt").write_text("c\n", encoding="utf-8")
    gitops.commit(repo, ["c.txt"], "Tidy the notes")
    subjects = lambda **kw: [entry.subject for entry in gitops.log(repo, **kw)]
    assert subjects(query="notes") == ["Tidy the notes"]
    assert subjects(author="Spec Agent") == ["Job 012: build the thing"]
    assert subjects(path="b.txt") == ["Job 012: build the thing"]
    assert subjects(agent_only=True) == ["Job 012: build the thing"]
    assert subjects(query="nothing like this") == []


def test_file_content_of_the_working_tree_and_of_a_commit(repo):
    sha = git(repo, "rev-parse", "--short", "HEAD").strip()
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    assert gitops.file_content(repo, "a.txt") == "two\n"
    assert gitops.file_content(repo, "a.txt", sha) == "one\n"
    for bad in ("../x", "missing.txt", ""):
        with pytest.raises(GitError):
            gitops.file_content(repo, bad)


def test_a_diverged_pull_names_the_files_both_sides_touched(repo, remote, tmp_path):
    other = tmp_path / "other2"
    subprocess.run(["git", "clone", "-q", "-b", "main", str(remote), str(other)], check=True)
    git(other, "config", "user.name", "Other")
    git(other, "config", "user.email", "other@example.com")
    (other / "a.txt").write_text("remote\n", encoding="utf-8")
    git(other, "commit", "-q", "-am", "remote edit")
    git(other, "push", "-q")
    (repo / "a.txt").write_text("local\n", encoding="utf-8")
    gitops.commit(repo, ["a.txt"], "local edit")
    with pytest.raises(GitError) as error:
        gitops.pull(repo)
    assert error.value.reason == "failed" and "a.txt" in error.value.detail and "diverged" in error.value.detail


def test_revert_of_a_merge_commit_keeps_the_mainline(repo):
    make_task_branch(repo, "007")
    sha = gitops.merge(repo, "task/007")
    gitops.revert(repo, sha)
    assert "t007.txt" not in git(repo, "ls-files")


def test_the_routes_for_discard_stash_search_and_file(repo):
    client = client_for(repo)
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    state = client.get("/api/git").json()
    assert state["root"] == str(repo) and state["stashes"] == 0
    assert client.post("/api/git/stash", json={"name": "wip"}).status_code == 201
    assert client.get("/api/git").json()["stashes"] == 1
    assert client.get("/api/git/stashes").json()["stashes"][0]["message"].endswith("wip")
    assert client.post("/api/git/stash/pop").status_code == 200
    assert client.get("/api/git/file", params={"path": "a.txt"}).json()["content"] == "changed\n"
    assert client.post("/api/git/discard", json={"path": "a.txt"}).status_code == 200
    assert client.post("/api/git/discard", json={"path": "../x"}).status_code == 400
    found = client.get("/api/git/log", params={"q": "first"}).json()["commits"]
    assert [entry["subject"] for entry in found] == ["first"]


def test_a_merge_commit_shows_what_it_brought_in(repo):
    make_task_branch(repo, "007")
    sha = gitops.merge(repo, "task/007")
    assert [change.path for change in gitops.commit_files(repo, sha)] == ["t007.txt"]
    assert "+work" in gitops.diff(repo, "t007.txt", sha)
