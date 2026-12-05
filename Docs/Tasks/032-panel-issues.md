# Task 032: issues and pull request buttons in the panel

Status: todo   Depends on: 031   Model: sonnet   Turns: 80

## Goal
The panel lists the open issues with a button that starts the chat with the issue text, and a pull request button on every green task. Tasks 001 to 031 exist and are merged; the routes are in `specdesk/api.py` (read it for the JSON).

## Scope
- `panel/src/types.ts`: `Issue` (`number`, `title`, `url`, `labels`)
- `panel/src/api.ts`: `getIssues()`, `startIssueChat(number)` returning `{conversationId, draft}`, `openPullRequest(number, issue?)` returning the url; same error rules as the other calls
- `panel/src/IssueList.tsx` (new): `IssueList({ issues, onStart })`
- `panel/src/TaskTable.tsx`: an extra column with a `Pull request` button on tasks whose verdict is `GREEN`, calling a new prop `onPullRequest(number)`; the other cells stay as they are
- `panel/src/App.tsx`: load the issues, show the list, `onStart` opens `/#c=<id>&draft=<encoded draft>` in the same window, `onPullRequest` calls `api.openPullRequest` and shows the returned url as a link under the table; errors in the existing alert
- `panel/src/api.test.ts`, `panel/src/IssueList.test.tsx` (new), `panel/src/TaskTable.test.tsx`, `panel/src/App.test.tsx`: new and updated tests
- `docs/DECISIONS.md`, `docs/ROADMAP.md`: append an entry; tick the phase 4 items

## Do not touch
- `specdesk/`, `scripts/`, `panel/src/StatusBar.tsx`, `panel/src/format.ts`, `panel/package.json`

## Acceptance criteria
1. `getIssues` returns the `issues` array; `startIssueChat(12)` posts to `/api/issues/12/conversation` and maps `conversation_id` to `conversationId`; `openPullRequest("026", 12)` posts `{"issue": 12}` to `/api/tasks/026/pr` and returns the url, with no body field when the issue is omitted.
2. `IssueList` shows one row per issue with `#number`, title and label chips, and a `Make a spec` button that calls `onStart(number)`; no issues shows `No open issues`.
3. A row of `TaskTable` has the `Pull request` button only when the verdict is `GREEN`; clicking calls `onPullRequest(number)` once; the button is disabled while `agentBusy` is true.
4. `App` shows the issues and, after a pull request, a link with the returned url; clicking `Make a spec` navigates to `/#c=<conversationId>&draft=<URL-encoded draft>` (the test replaces `window.location` access through an injected `navigate` prop, defaulting to setting `window.location.href`).
5. When loading the issues fails (for example 502), the other parts of the panel still load and the error shows in the alert; the issues section shows `Issues not available`.
6. No test uses a real server.

## Tests
Each criterion has its own Vitest test with a fake api object.
