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
