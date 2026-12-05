# Review brief for task 029
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 4a51105479466b2e1a6b8e4dd2e700655ff0d222 (git diff 4a51105479466b2e1a6b8e4dd2e700655ff0d222...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-029.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/029.md          |  29 ++++++++++
 Docs/Reports/jobbase-029.txt |   1 +
 docs/DECISIONS.md            |   8 +++
 specdesk/github.py           |  62 +++++++++++++++++++++
 tests/test_github.py         | 125 +++++++++++++++++++++++++++++++++++++++++++
 5 files changed, 225 insertions(+)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `list_issues` runs `gh issue list` with the given arguments, keeps the order, takes label names | `test_list_issues_runs_gh_and_keeps_order`, `test_list_issues_default_limit_is_30` |
| 2 | `get_issue` runs `gh issue view` the same way and returns one `Issue` | `test_get_issue_runs_gh_view` |
| 3 | `which("gh")` gives the path; `None` raises `gh-missing` | `test_missing_gh_is_gh_missing` (the path: the two tests for criteria 1 and 2) |
| 4 | Non-zero exit and `OSError` give `gh-failed`; unusable output gives `bad-output` | `test_non_zero_exit_is_gh_failed_with_first_stderr_line`, `test_non_zero_exit_without_stderr_has_empty_detail`, `test_os_error_is_gh_failed`, `test_unusable_output_is_bad_output`, `test_item_without_number_or_title_is_bad_output` |
| 5 | A missing `body` or `labels` gives `""` and `()` | `test_missing_body_and_labels_get_defaults` |
| 6 | The module never reads the environment, a token or a file | `test_module_reads_no_environment_token_or_file` (static check of imports and names) |

## Changed files
- `specdesk/github.py` (new)
- `tests/test_github.py` (new)
- `docs/DECISIONS.md` (entry 32)
- `Docs/Reports/029.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py`: 299 Python tests passed (2 deprecation warnings from
FastAPI and Starlette), 27 panel tests passed, panel build succeeded. Before `specdesk/github.py` existed, the same
command failed with an `ImportError` while collecting `tests/test_github.py`.

## Left to do
Nothing for this task. No real `gh` was run, as the specification requires.

Choices the specification did not cover (in entry 32):
- An item without `url` is `bad-output`; a `null` body or labels counts as missing.
- The `gh` call has no timeout, so a `gh` that hangs blocks its caller. Worth deciding before the routes of task 031.

```
