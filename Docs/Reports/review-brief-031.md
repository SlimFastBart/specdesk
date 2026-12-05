# Review brief for task 031
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: 0296712f7a39862c3d5509338ca653a08fc8eecc (git diff 0296712f7a39862c3d5509338ca653a08fc8eecc...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-031.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/031.md          |  38 ++++++++++
 Docs/Reports/jobbase-031.txt |   1 +
 README.md                    |  11 +++
 docs/DECISIONS.md            |   9 +++
 specdesk/api.py              |  47 ++++++++++++-
 specdesk/github.py           |   6 ++
 specdesk/static/index.html   |  12 +++-
 tests/test_api_github.py     | 162 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_github.py         |  15 +++-
 tests/test_page.py           |  14 ++++
 10 files changed, 312 insertions(+), 3 deletions(-)
```

## Spec
```
# Task 031: issues and pull requests over HTTP

Status: todo   Depends on: 030   Model: sonnet   Turns: 80

## Goal
The panel and the chat page need the issues and the pull request button as HTTP routes. An issue becomes a spec through the existing intake chat: a new conversation is created and the page offers the issue text as the first message, so the model asks its questions and writes the spec like for any sentence. Tasks 001 to 030 exist and are merged.

## Scope
- `specdesk/api.py`: `create_app(..., github_run=None)` is not needed; the routes use the module functions with an injectable `github` and `pullrequest` runner passed as new optional arguments `issue_source` and `pr_opener` of `create_app` (callables with the signatures of `list_issues`/`get_issue` and `open_pull_request`, defaulting to those functions)
- `specdesk/github.py`: add `issue_prompt(issue: Issue) -> str`, the first message text for the chat (Markdown: a line `GitHub issue #N: title`, a blank line, the body, a blank line, the issue url)
- `specdesk/static/index.html`: when the address has `#c=<id>&draft=<text>` (draft URL-encoded) the page opens that conversation and puts the draft into the message box without sending it; set with `textContent`/`value`, never `innerHTML`
- `tests/test_api_github.py` (new), `tests/test_github.py`, `tests/test_page.py`: new and updated tests
- `README.md`: add the routes
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/queue.py`, `specdesk/pullrequest.py`, `specdesk/context.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `panel/`, `scripts/`

## Acceptance criteria
1. `GET /api/issues` returns `{"issues": [...]}` with `number`, `title`, `url`, `labels` (no body); `GithubError` becomes 502 with `{"detail": "<reason>: <detail>"}`; 404 without a project folder.
2. `POST /api/issues/{number}/conversation` creates a conversation titled `Issue #N: title` and returns `{"conversation_id": <id>, "draft": <issue_prompt text>}` with 201; it sends no message to the model; an unknown issue (GithubError `gh-failed`) is 502, a number that is not a positive integer is 404.
3. `POST /api/tasks/{number}/pr` with the JSON body `{"issue": 12}` or `{}` calls `pr_opener(project_dir, number, issue)` and returns `{"url": ...}` with 201; `PullRequestError` reasons `unknown-task` and `no-branch` are 404, `not-green` is 409, `push-failed`, `pr-failed` and `gh-missing` are 502 with the detail; 404 without a project folder.
4. `issue_prompt` has exactly the three parts of the description above; an empty body leaves out the body paragraph.
5. The page opens a conversation and fills the message box from `#c=..&draft=..`, and does not send; a hash without both parts changes nothing (a test of the page text, as the existing page tests do).
6. No test calls a real `gh`, `git` or model.

## Tests
Each criterion has its own test with fake `issue_source` and `pr_opener`.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | `GET /api/issues` lists issues without body; `GithubError` is 502; 404 without a project folder | `test_issues_are_listed_without_their_body`, `test_a_github_error_on_the_list_is_502`, `test_without_a_project_folder_the_routes_are_404` |
| 2 | An issue becomes a conversation with a draft (201), nothing sent to the model; unknown issue 502, bad number 404 | `test_an_issue_becomes_a_conversation_with_a_draft_and_no_message`, `test_an_unknown_issue_is_502_and_creates_nothing`, `test_an_issue_number_that_is_not_a_positive_integer_is_404` |
| 3 | `POST /api/tasks/{number}/pr` returns the url (201); errors map to 404, 409, 502; 404 without a project folder | `test_a_pull_request_is_opened`, `test_pull_request_errors_have_their_status`, `test_a_pull_request_needs_a_json_body`, `test_without_a_project_folder_the_routes_are_404` |
| 4 | `issue_prompt` has three parts; an empty body is left out | `test_issue_prompt_is_title_line_body_and_url`, `test_issue_prompt_leaves_out_an_empty_body` |
| 5 | `#c=..&draft=..` opens the conversation and fills the box without sending; an incomplete hash changes nothing | `test_a_hash_with_conversation_and_draft_fills_the_box_without_sending` (page text; no browser run) |
| 6 | No test calls a real `gh`, `git` or model | `no_processes` fixture in `tests/test_api_github.py` fails any process start and `no_model` fails any model call; the new tests in the other two files call only `issue_prompt` and read the page |

## Changed files

- `specdesk/api.py`: three routes; `create_app` takes `issue_source` and `pr_opener`
- `specdesk/github.py`: `issue_prompt`
- `specdesk/static/index.html`: `openFromHash`
- `tests/test_api_github.py` (new), `tests/test_github.py`, `tests/test_page.py`
- `README.md`: the routes
- `docs/DECISIONS.md`: entry 34
- `Docs/Reports/031.md`: this report

## Test result

`uv run --with pytest --with httpx python scripts/verify.py`: 363 Python tests passed, 27 panel tests passed, panel build
succeeded.

## Choices made

- `issue_source` is one argument for two functions, so it is any object with `list_issues` and `get_issue`; the default is
  the `specdesk.github` module.
- 502 details read `<reason>: <detail>`. A pull request error without a detail gives the reason alone; an issue error
  without one ends in `: `. The 404 and 409 answers of the pull request route carry the reason only.
- Any `GithubError` on the conversation route is 502, not only `gh-failed`.

## Left to do

Nothing for this task. The page behaviour was not tried in a browser. Changes are not committed.

```
