"""Send a green task's branch for review: push it and open a pull request. Only call this at the owner's request."""

import json
import re
import shutil
import subprocess
from pathlib import Path

from specdesk.queue import Task, list_tasks, report_text


class PullRequestError(Exception):
    """No pull request was opened; reason is unknown-task, not-green, no-branch, gh-missing, push-failed or pr-failed."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def open_pull_request(project_dir: Path, number: str, issue: int | None = None, run=subprocess.run,
                      which=shutil.which) -> str:
    """Push task/NNN to origin, open a pull request for it and return its URL; or raise PullRequestError."""
    task = None
    if re.fullmatch(r"[0-9]{3}", number):
        task = next((task for task in list_tasks(project_dir, run) if task.number == number), None)
    if task is None:
        raise PullRequestError("unknown-task")
    if task.verdict != "GREEN":
        raise PullRequestError("not-green")
    branch = f"task/{number}"
    _command(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], "no-branch", project_dir, run)
    gh = which("gh")
    if gh is None:
        raise PullRequestError("gh-missing")
    base = _base_branch(project_dir)
    body = _body(project_dir, task, issue, run)
    _command(["git", "push", "-u", "origin", branch], "push-failed", project_dir, run)
    stdout = _command([gh, "pr", "create", "--base", base, "--head", branch, "--title",
                       f"Task {number}: {task.title}", "--body-file", "-"], "pr-failed", project_dir, run, body)
    urls = [line.strip() for line in stdout.splitlines() if line.strip().startswith("http")]
    if not urls:
        raise PullRequestError("pr-failed", "gh printed no URL")
    return urls[-1]


def _command(args: list[str], reason: str, project_dir: Path, run, stdin: str | None = None) -> str:
    """Run a command in the project and return its stdout; a failure is a PullRequestError with `reason`."""
    try:
        result = run(args, cwd=project_dir, input=stdin, capture_output=True, text=True, encoding="utf-8",
                     errors="replace")
    except OSError as error:
        raise PullRequestError(reason, str(error)) from error
    if result.returncode != 0:
        lines = (line.strip() for line in result.stderr.splitlines())
        raise PullRequestError(reason, next((line for line in lines if line), ""))
    return result.stdout


def _base_branch(project_dir: Path) -> str:
    try:
        base = json.loads((project_dir / "spec-forge.json").read_text(encoding="utf-8-sig"))["baseBranch"]
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return "main"
    return base if isinstance(base, str) and base else "main"


def _spec_issue(project_dir: Path, task: Task) -> str | None:
    """The number of the first "GitHub issue #N" in the task's spec."""
    path = project_dir / "Docs" / "Tasks" / f"{task.number}-{task.slug}.md"
    try:
        spec = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    match = re.search(r"GitHub issue #(\d+)", spec, re.IGNORECASE)
    return match[1] if match else None


def _body(project_dir: Path, task: Task, issue: int | None, run) -> str:
    report = report_text(project_dir, task.number, run) or ""
    if issue is None:
        issue = _spec_issue(project_dir, task)
    found = (re.search(pattern, report, re.MULTILINE) for pattern in (r"^#{1,6} .*", r"^Verdict:.*"))
    lines = [match[0].rstrip() for match in found if match]
    lines.append("Opened from specdesk.")
    if issue is not None:
        lines.append(f"Closes #{issue}")
    return "\n".join(lines) + "\n"
