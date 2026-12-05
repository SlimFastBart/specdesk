# Task 029: read GitHub issues through the gh command line tool

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Phase 4 turns a GitHub issue into a task. The first step is a reader for the open issues of the repository that the project folder belongs to. The `gh` command line tool is already installed and signed in on the owner's computer; specdesk never uses a token or the GitHub web API itself. Tasks 001 to 028 exist and are merged.

## Scope
- `specdesk/github.py` (new): `@dataclass(frozen=True) Issue` with `number: int`, `title: str`, `body: str`, `url: str`, `labels: tuple[str, ...]`; `class GithubError(Exception)` with `reason: str` and `detail: str`; `list_issues(project_dir: Path, limit: int = 30, run=subprocess.run, which=shutil.which) -> list[Issue]`; `get_issue(project_dir: Path, number: int, run=subprocess.run, which=shutil.which) -> Issue`
- `tests/test_github.py` (new): tests with a fake `run` and `which`
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- everything else

## Acceptance criteria
1. `list_issues` runs `[<gh path>, "issue", "list", "--state", "open", "--limit", "<limit>", "--json", "number,title,body,url,labels"]` with `cwd=project_dir`, `capture_output=True`, `text=True`, `encoding="utf-8"`, no shell, and returns the issues in the order gh gives them; each label is the `name` of the label object.
2. `get_issue` runs `[<gh path>, "issue", "view", "<number>", "--json", "number,title,body,url,labels"]` the same way and returns one `Issue`.
3. `<gh path>` is what `which("gh")` returns; when it is `None`, both raise `GithubError` with reason `gh-missing`.
4. A non-zero exit code raises `GithubError` with reason `gh-failed` and the first non-empty line of stderr as `detail`; output that is not valid JSON, or items without `number` or `title`, raises `GithubError` with reason `bad-output`; `OSError` from `run` gives `gh-failed`.
5. A missing `body` or `labels` gives `""` and `()`.
6. The module never reads the environment, a token or a file.

## Tests
Each criterion has its own test; no real `gh` runs.
