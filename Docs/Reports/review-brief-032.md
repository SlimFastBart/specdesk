# Review brief for task 032
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: d402c127e79e84f1765f757d80560c56d5e751d5 (git diff d402c127e79e84f1765f757d80560c56d5e751d5...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-032.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/032.md          | 30 +++++++++++++++++++++++
 Docs/Reports/jobbase-032.txt |  1 +
 docs/DECISIONS.md            |  8 ++++++
 docs/ROADMAP.md              | 10 +++++---
 panel/src/App.test.tsx       | 55 ++++++++++++++++++++++++++++++++++++++++-
 panel/src/App.tsx            | 58 +++++++++++++++++++++++++++++++++++++++-----
 panel/src/IssueList.test.tsx | 32 ++++++++++++++++++++++++
 panel/src/IssueList.tsx      | 27 +++++++++++++++++++++
 panel/src/TaskTable.test.tsx | 26 ++++++++++++++++++--
 panel/src/TaskTable.tsx      | 11 ++++++++-
 panel/src/api.test.ts        | 27 +++++++++++++++++++++
 panel/src/api.ts             | 17 ++++++++++++-
 panel/src/types.ts           |  7 ++++++
 13 files changed, 294 insertions(+), 15 deletions(-)
```

## Spec
```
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

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | The three new api calls use their routes and map the answers | `the issue and pull request calls use their routes and map the answers` |
| 2 | `IssueList` rows, label chips, `Make a spec`, `No open issues` | `one row per issue with number, title, label chips and a Make a spec button`; `no issues shows No open issues` |
| 3 | `Pull request` only on `GREEN`, one call per click, disabled while the agent is busy | `only a GREEN row has a Pull request button, disabled while the agent is busy, that calls onPullRequest once` |
| 4 | `App` shows the issues and the pull request link; `Make a spec` navigates with the encoded draft | `shows the issues, links the opened pull request and navigates to the chat of an issue` |
| 5 | A failed issue load leaves the rest working, with the alert and `Issues not available` | `when the issues fail to load the rest still shows, with the error in the alert` |
| 6 | No test uses a real server | No test of its own: the new api test injects a fake `fetch`, the new `App` tests pass a fake api, and the `IssueList` and `TaskTable` tests only render props |

## Changed files
- `panel/src/types.ts`, `panel/src/api.ts`, `panel/src/TaskTable.tsx`, `panel/src/App.tsx`
- `panel/src/IssueList.tsx` (new), `panel/src/IssueList.test.tsx` (new)
- `panel/src/api.test.ts`, `panel/src/TaskTable.test.tsx`, `panel/src/App.test.tsx`
- `docs/DECISIONS.md` (entry 35), `docs/ROADMAP.md` (phase 4 items ticked)
- `Docs/Reports/032.md` (this report)

## Test result
`uv run --with pytest --with httpx python scripts/verify.py` passed: 363 Python tests, 33 panel tests, type check and panel build. The new tests were not run against the old code.

## Choices made
- `openPullRequest` without an issue sends the body `{}`. "No body field" is read as no `issue` field, because the route rejects a request without a JSON body (422, decision 34).
- The issues are loaded once at start, not with the 5 second poll. New issues, or a retry after a failure, need a reload.
- The default `navigate` (setting `window.location.href`) has no test.
- `styles.css` is not in the scope, so the issue list has no styling beyond the existing `chip` class.

## Left to do
- The phase 4 gate check by hand (real `gh`, a real issue to a real pull request). The panel was not tried in a browser.

```
