"""The git actions behind the Git tab: status, branches, commit, pull, push, diff, log and revert.

Only plain, reversible actions. There is no force push, no reset and no rebase: undo is `git revert`, as in
spec-forge. Push and pull are only called at the owner's request.
"""

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

MAX_DIFF_CHARS = 200_000
_BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
_SHA = re.compile(r"[0-9a-f]{4,40}")
_JOB = re.compile(r"Job (\d{1,6})(?!\d)")
_LOG_FORMAT = "--format=%h%x1f%s%x1f%an%x1f%cr"


class GitError(Exception):
    """An action did not happen; reason is invalid, nothing-to-commit, failed or git-missing."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


@dataclass
class FileChange:
    path: str
    status: str  # modified, added, deleted, renamed, untracked, conflict
    staged: bool


@dataclass
class GitStatus:
    branch: str
    upstream: str | None
    ahead: int
    behind: int
    files: list[FileChange] = field(default_factory=list)


@dataclass
class Commit:
    sha: str
    subject: str
    author: str
    when: str
    task: str | None = None  # the queue task a "Job NNN" commit belongs to


def _git(project_dir: Path, args: list[str], run=subprocess.run, stdin: str | None = None,
         ok: tuple[int, ...] = (0,)) -> str:
    """Run git in the project and return stdout; a failure is a GitError carrying git's first error line."""
    try:
        result = run(["git", *args], cwd=project_dir, input=stdin, capture_output=True, text=True,
                     encoding="utf-8", errors="replace")
    except OSError as error:
        raise GitError("git-missing", str(error)) from error
    if result.returncode not in ok:
        lines = (line.strip() for line in (result.stderr or result.stdout).splitlines())
        raise GitError("failed", next((line for line in lines if line), "git failed"))
    return result.stdout


def _branch_name(name: str) -> str:
    if not _BRANCH.fullmatch(name or "") or ".." in name or name.endswith(("/", ".", ".lock")) or "//" in name:
        raise GitError("invalid", "branch name")
    return name


def _relative(project_dir: Path, path: str) -> str:
    """A path inside the project, as git writes it; anything that leaves the project is refused."""
    clean = (path or "").replace("\\", "/")
    parts = clean.split("/")
    if not clean or clean.startswith(("/", "-")) or ".." in parts or re.match(r"[A-Za-z]:", clean):
        raise GitError("invalid", "path")
    return clean


_KIND = {"M": "modified", "A": "added", "D": "deleted", "R": "renamed", "C": "added", "T": "modified"}


def status(project_dir: Path, run=subprocess.run) -> GitStatus:
    """The current branch, how far it is from its upstream, and every changed file."""
    lines = _git(project_dir, ["status", "--porcelain=v1", "-b", "--untracked-files=all"], run).splitlines()
    head = lines[0][3:] if lines else ""
    ahead = behind = 0
    counts = re.search(r"\[(.*?)\]$", head)
    if counts:
        ahead = int(next(iter(re.findall(r"ahead (\d+)", counts.group(1))), 0))
        behind = int(next(iter(re.findall(r"behind (\d+)", counts.group(1))), 0))
        head = head[: counts.start()].strip()
    branch, _, upstream = head.partition("...")
    if branch.startswith("No commits yet on "):
        branch = branch.removeprefix("No commits yet on ")
    elif branch.startswith("HEAD (no branch)"):
        branch = "(detached)"
    files: list[FileChange] = []
    for line in lines[1:]:
        code, path = line[:2], line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip('"')
        if code == "??":
            files.append(FileChange(path, "untracked", False))
        elif "U" in code or code in ("AA", "DD"):
            files.append(FileChange(path, "conflict", False))
        else:
            letter = code[1] if code[1] != " " else code[0]
            files.append(FileChange(path, _KIND.get(letter, "modified"), code[0] not in (" ", "?")))
    return GitStatus(branch.strip(), upstream.strip() or None, ahead, behind, files)


def branches(project_dir: Path, run=subprocess.run) -> list[str]:
    """Local branches, newest commit first."""
    out = _git(project_dir, ["for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads"], run)
    return [line.strip() for line in out.splitlines() if line.strip()]


def new_branch(project_dir: Path, name: str, run=subprocess.run) -> str:
    """Create a branch from the current commit, switch to it and return its name. Spaces become dashes."""
    clean = _branch_name(re.sub(r"\s+", "-", (name or "").strip()))
    _git(project_dir, ["switch", "-c", clean], run)
    return clean


def checkout(project_dir: Path, name: str, run=subprocess.run) -> None:
    """Switch to a local branch; git refuses when uncommitted changes would be lost."""
    _git(project_dir, ["switch", _branch_name(name)], run)


def commit(project_dir: Path, paths: list[str], summary: str, description: str = "", run=subprocess.run) -> str:
    """Commit exactly the given files (new ones included) and return the short id of the commit."""
    if not summary.strip():
        raise GitError("invalid", "summary")
    if not paths:
        raise GitError("nothing-to-commit")
    clean = [_relative(project_dir, path) for path in paths]
    _git(project_dir, ["add", "--", *clean], run)
    message = ["-m", summary.strip(), *(["-m", description.strip()] if description.strip() else [])]
    _git(project_dir, ["commit", *message, "--only", "--", *clean], run)
    return _git(project_dir, ["rev-parse", "--short", "HEAD"], run).strip()


def pull(project_dir: Path, run=subprocess.run) -> str:
    """Fast-forward only: it never creates a merge commit on its own."""
    try:
        return _git(project_dir, ["pull", "--ff-only"], run).strip()
    except GitError as error:
        state = status(project_dir, run)
        if state.ahead and state.behind:
            mine = set(_git(project_dir, ["diff", "--name-only", "@{u}...HEAD"], run, ok=(0, 1, 128)).split())
            theirs = set(_git(project_dir, ["diff", "--name-only", "HEAD...@{u}"], run, ok=(0, 1, 128)).split())
            both = ", ".join(sorted(mine & theirs)) or "no common files"
            raise GitError("failed", f"diverged: {state.ahead} local and {state.behind} remote commits; "
                                     f"both sides touched: {both}. Merge or revert by hand.") from error
        raise


def push(project_dir: Path, run=subprocess.run) -> str:
    """Push the current branch; a branch without an upstream gets one on origin. Never forced."""
    current = status(project_dir, run)
    args = ["push"] if current.upstream else ["push", "-u", "origin", current.branch]
    return (_git(project_dir, args, run) or "pushed").strip()


def diff(project_dir: Path, path: str, sha: str | None = None, run=subprocess.run) -> str:
    """The change of one file against the last commit (or inside commit `sha`); a new file is shown whole."""
    clean = _relative(project_dir, path)
    if sha is not None:
        if not _SHA.fullmatch(sha):
            raise GitError("invalid", "commit id")
        return _git(project_dir, ["show", "--format=", "--patch", "-M", "-m", "--first-parent", sha, "--", clean], run)[:MAX_DIFF_CHARS]
    tracked = _git(project_dir, ["ls-files", "--error-unmatch", "--", clean], run, ok=(0, 1)) != ""
    if tracked:
        text = _git(project_dir, ["diff", "HEAD", "--", clean], run)
    else:
        target = (project_dir / clean).resolve()
        if not target.is_relative_to(project_dir.resolve()) or not target.is_file():
            raise GitError("invalid", "path")
        body = target.read_text(encoding="utf-8", errors="replace")
        text = f"new file {clean}\n" + "".join(f"+{line}\n" for line in body.splitlines())
    return text[:MAX_DIFF_CHARS]


def commit_files(project_dir: Path, sha: str, run=subprocess.run) -> list[FileChange]:
    """The files one commit touched."""
    if not _SHA.fullmatch(sha or ""):
        raise GitError("invalid", "commit id")
    out = _git(project_dir, ["show", "--name-status", "--format=", "-M", "-m", "--first-parent", sha], run)
    files = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            files.append(FileChange(parts[-1], _KIND.get(parts[0][:1], "modified"), False))
    return files


def _commits(out: str) -> list[Commit]:
    """Parse `%h<US>%s<US>%an<US>%cr` lines, marking the queue task of a "Job NNN" subject."""
    commits = []
    for line in out.splitlines():
        if line.count("\x1f") == 3:
            entry = Commit(*line.split("\x1f"))
            found = _JOB.match(entry.subject)
            entry.task = found.group(1) if found else None
            commits.append(entry)
    return commits


def log(project_dir: Path, limit: int = 30, query: str = "", author: str = "", path: str = "",
        agent_only: bool = False, run=subprocess.run) -> list[Commit]:
    """The latest commits of the current branch, optionally narrowed by text, author, file or "agent only"."""
    count = max(1, min(limit, 200))
    args = ["log", f"-n{200 if agent_only else count}", _LOG_FORMAT]
    if query.strip():
        args += ["--fixed-strings", "--regexp-ignore-case", f"--grep={query.strip()}"]
    if author.strip():
        args += ["--regexp-ignore-case", f"--author={author.strip()}"]
    if path.strip():
        args += ["--", _relative(project_dir, path.strip())]
    commits = _commits(_git(project_dir, args, run, ok=(0, 128)))
    if agent_only:
        commits = [entry for entry in commits if entry.task is not None]
    return commits[:count]


def revert(project_dir: Path, sha: str, run=subprocess.run) -> str:
    """Undo a commit with a new commit; history is kept."""
    if not _SHA.fullmatch(sha or ""):
        raise GitError("invalid", "commit id")
    parents = _git(project_dir, ["rev-list", "--parents", "-n1", sha], run).split()
    flag = ["-m", "1"] if len(parents) > 2 else []  # a merge is undone against its first parent (the branch merged into)
    _git(project_dir, ["revert", "--no-edit", *flag, sha], run)
    return _git(project_dir, ["rev-parse", "--short", "HEAD"], run).strip()


def task_commits(project_dir: Path, number: str, run=subprocess.run) -> list[Commit]:
    """Every commit (on any branch) the agent made for one queue task, newest first."""
    if not re.fullmatch(r"\d{1,6}", number or ""):
        raise GitError("invalid", "task number")
    out = _git(project_dir, ["log", "--all", "--extended-regexp", f"--grep=^Job {number}([^0-9]|$)", _LOG_FORMAT],
               run, ok=(0, 128))
    return _commits(out)


@dataclass
class MergePreview:
    branch: str
    commits: list[Commit] = field(default_factory=list)
    files: list[FileChange] = field(default_factory=list)
    can_merge: bool = True
    conflicts: list[str] = field(default_factory=list)


def _other_branch(project_dir: Path, name: str, run) -> str:
    """The branch to merge in: a real local branch that is not the current one."""
    clean = (name or "").strip()
    if not _BRANCH.fullmatch(clean) or ".." in clean:
        raise GitError("invalid", "branch name")
    if clean not in branches(project_dir, run):
        raise GitError("invalid", f"no branch {clean}")
    if clean == status(project_dir, run).branch:
        raise GitError("invalid", "that is the current branch")
    return clean


def _name_status(out: str) -> list[FileChange]:
    files = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            files.append(FileChange(parts[-1], _KIND.get(parts[0][:1], "modified"), False))
    return files


def merge_preview(project_dir: Path, name: str, run=subprocess.run) -> MergePreview:
    """What merging `name` into the current branch would bring in, and whether it would conflict."""
    branch = _other_branch(project_dir, name, run)
    commits = _commits(_git(project_dir, ["log", "-n200", _LOG_FORMAT, f"HEAD..{branch}"], run))
    files = _name_status(_git(project_dir, ["diff", "--name-status", "-M", f"HEAD...{branch}"], run))
    preview = MergePreview(branch, commits, files)
    out = _git(project_dir, ["merge-tree", "--write-tree", "--name-only", "HEAD", branch], run, ok=(0, 1))
    lines = out.splitlines()[1:]
    if "" in lines:
        lines = lines[: lines.index("")]
    preview.conflicts = [line for line in lines if line.strip()] if _conflicted(out) else []
    preview.can_merge = not preview.conflicts
    return preview


def _conflicted(out: str) -> bool:
    return "CONFLICT" in out


def merge(project_dir: Path, name: str, run=subprocess.run) -> str:
    """Merge a branch into the current one with a merge commit (history kept). A conflict is aborted at once."""
    branch = _other_branch(project_dir, name, run)
    if any(change.status != "untracked" for change in status(project_dir, run).files):
        raise GitError("invalid", "commit or discard your changes first")
    if not _git(project_dir, ["log", "-n1", "--format=%h", f"HEAD..{branch}"], run).strip():
        raise GitError("nothing-to-commit", f"{branch} has nothing new for this branch")
    try:
        _git(project_dir, ["merge", "--no-ff", "--no-edit", branch], run)
    except GitError as error:
        broken = _git(project_dir, ["diff", "--name-only", "--diff-filter=U"], run, ok=(0, 1, 128)).split()
        _git(project_dir, ["merge", "--abort"], run, ok=(0, 1, 128))
        detail = f"conflict in: {chr(44).join(broken)}" if broken else error.detail
        raise GitError("failed", detail) from error
    return _git(project_dir, ["rev-parse", "--short", "HEAD"], run).strip()



def discard(project_dir: Path, path: str, run=subprocess.run) -> None:
    """Throw away the changes of one file: a tracked file returns to the last commit, a new file is deleted."""
    clean = _relative(project_dir, path)
    if _git(project_dir, ["ls-files", "--error-unmatch", "--", clean], run, ok=(0, 1)) != "":
        _git(project_dir, ["checkout", "HEAD", "--", clean], run)
        return
    target = (project_dir / clean).resolve()
    if not target.is_relative_to(project_dir.resolve()) or not target.is_file():
        raise GitError("invalid", "path")
    target.unlink()


@dataclass
class StashEntry:
    ref: str
    message: str


def stashes(project_dir: Path, run=subprocess.run) -> list[StashEntry]:
    """The stashed sets of changes, newest first."""
    out = _git(project_dir, ["stash", "list", "--format=%gd%x1f%gs"], run)
    return [StashEntry(*line.split("\x1f", 1)) for line in out.splitlines() if "\x1f" in line]


def stash(project_dir: Path, message: str = "", run=subprocess.run) -> None:
    """Put every change (new files included) aside and leave a clean tree."""
    if not status(project_dir, run).files:
        raise GitError("nothing-to-commit", "there is nothing to stash")
    _git(project_dir, ["stash", "push", "--include-untracked", "-m", message.strip() or "specdesk stash"], run)


def stash_pop(project_dir: Path, run=subprocess.run) -> None:
    """Bring the newest stash back; on a conflict git keeps the stash."""
    if not stashes(project_dir, run):
        raise GitError("nothing-to-commit", "there is no stash")
    _git(project_dir, ["stash", "pop"], run)


def file_content(project_dir: Path, path: str, sha: str | None = None, run=subprocess.run) -> str:
    """A whole file: as it is on disk, or as it was inside commit `sha`."""
    clean = _relative(project_dir, path)
    if sha is not None:
        if not _SHA.fullmatch(sha):
            raise GitError("invalid", "commit id")
        return _git(project_dir, ["show", f"{sha}:{clean}"], run)[:MAX_DIFF_CHARS]
    target = (project_dir / clean).resolve()
    if not target.is_relative_to(project_dir.resolve()) or not target.is_file():
        raise GitError("invalid", "path")
    return target.read_text(encoding="utf-8", errors="replace")[:MAX_DIFF_CHARS]
