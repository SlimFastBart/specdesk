"""Read the open issues of the project folder's repository through the gh command line tool."""

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

FIELDS = "number,title,body,url,labels"


@dataclass(frozen=True)
class Issue:
    number: int
    title: str
    body: str
    url: str
    labels: tuple[str, ...]


class GithubError(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def list_issues(project_dir: Path, limit: int = 30, run=subprocess.run, which=shutil.which) -> list[Issue]:
    data = _gh_json(project_dir, ["issue", "list", "--state", "open", "--limit", str(limit)], run, which)
    if not isinstance(data, list):
        raise GithubError("bad-output", "expected a list of issues")
    return [_issue(item) for item in data]


def get_issue(project_dir: Path, number: int, run=subprocess.run, which=shutil.which) -> Issue:
    return _issue(_gh_json(project_dir, ["issue", "view", str(number)], run, which))


def issue_prompt(issue: Issue) -> str:
    """The first chat message that turns an issue into a spec."""
    parts = [f"GitHub issue #{issue.number}: {issue.title}", issue.body.strip(), issue.url]
    return "\n\n".join(part for part in parts if part)


def _gh_json(project_dir: Path, args: list[str], run, which):
    gh = which("gh")
    if gh is None:
        raise GithubError("gh-missing")
    try:
        result = run([gh, *args, "--json", FIELDS], cwd=project_dir, capture_output=True, text=True,
                     encoding="utf-8")
    except OSError as error:
        raise GithubError("gh-failed", str(error)) from error
    if result.returncode != 0:
        lines = (line.strip() for line in result.stderr.splitlines())
        raise GithubError("gh-failed", next((line for line in lines if line), ""))
    try:
        return json.loads(result.stdout)
    except ValueError as error:
        raise GithubError("bad-output", str(error)) from error


def _issue(item) -> Issue:
    try:
        return Issue(item["number"], item["title"], item.get("body") or "", item["url"],
                     tuple(label["name"] for label in item.get("labels") or ()))
    except (KeyError, TypeError) as error:
        raise GithubError("bad-output", f"unexpected issue: {error}") from error
