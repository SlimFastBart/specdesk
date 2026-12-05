# Review brief for task 025
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: eb95a0bfd279d1ba2486ef44afca4e6b3eddde96 (git diff eb95a0bfd279d1ba2486ef44afca4e6b3eddde96...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-025.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| hard | criteria | criterion 1: required artifact missing: index.html |  |
| hard | criteria | criterion 2: required artifact missing: index.html |  |
| soft | claims | the report has no Stats: line |  |
## Diff stat
```
 Docs/Reports/025.md          | 30 ++++++++++++++++++++++++++++++
 Docs/Reports/jobbase-025.txt |  1 +
 README.md                    | 11 +++++++++++
 docs/DECISIONS.md            |  9 +++++++++
 docs/ROADMAP.md              |  2 +-
 specdesk/__main__.py         |  3 ++-
 specdesk/api.py              |  8 +++++++-
 specdesk/static/index.html   |  1 +
 tests/test_api_panel.py      | 42 ++++++++++++++++++++++++++++++++++++++++++
 tests/test_main.py           | 10 ++++++++++
 tests/test_page.py           |  6 ++++++
 11 files changed, 120 insertions(+), 3 deletions(-)
```

## Spec
```
# Task 025: the server serves the built panel

Status: todo   Depends on: 024   Model: sonnet   Turns: 70

## Goal
One address for everything: after `npm run build` in `panel/`, the specdesk server shows the panel at `/panel/`. Tasks 001 to 024 exist and are merged.

## Scope
- `specdesk/api.py`: `create_app(store, run_turn, project_dir=None, panel_dir: Path | None = None)`; when `panel_dir` is an existing folder with an `index.html`, it is mounted at `/panel` (static files, with `html=True`)
- `specdesk/__main__.py`: pass `<repository>/panel/dist` as `panel_dir`
- `specdesk/static/index.html`: a link `Panel` to `/panel/` next to the existing project line or heading; nothing else changes
- `tests/test_api_panel.py` (new), `tests/test_main.py`, `tests/test_page.py`: new and updated tests
- `README.md`: a short section "Panel" (build with `npm ci` and `npm run build` in `panel/`, open `/panel/`; development with `npm run dev`)
- `docs/DECISIONS.md`, `docs/ROADMAP.md`: append an entry; tick the serving item of phase 3

## Do not touch
- `panel/`, `scripts/`, `specdesk/queue.py`, `specdesk/context.py`, `specdesk/store.py`, `specdesk/stream.py`, `specdesk/spec_check.py`, `specdesk/handling.py`

## Acceptance criteria
1. With a `panel_dir` that has an `index.html`, `GET /panel/` returns it with status 200 and `GET /panel/assets/x.js` returns that file; the routes under `/api` are not shadowed.
2. Without `panel_dir`, or with a folder that has no `index.html`, `GET /panel/` is 404 and the app starts without error.
3. `python -m specdesk` passes `panel/dist` of the repository (a `__main__` test checks the value the same way it checks the others).
4. The chat page has a link with the text `Panel` and `href="/panel/"`, set without `innerHTML`.
5. Existing tests that assert on `create_app` arguments, the page text or the argument list still pass, updated where this task changes them.

## Tests
Each criterion has its own test with a temporary folder; no real model.

```

## Report
```
Status: GREEN
Verdict: GREEN

| N | criterion | test |
|---|---|---|
| 1 | A built `panel_dir` is served at `/panel/`, with its assets; `/api` is not shadowed | `tests/test_api_panel.py::test_a_built_panel_is_served_and_leaves_the_api_alone` |
| 2 | Without `panel_dir` or without `index.html`, `/panel/` is 404 and the app starts | `tests/test_api_panel.py::test_without_a_built_panel_the_address_is_not_found` (none, missing folder, empty folder) |
| 3 | `python -m specdesk` passes the repository's `panel/dist` | `tests/test_main.py::test_main_serves_the_panel_built_in_the_repository` |
| 4 | The chat page has a `Panel` link to `/panel/`, without `innerHTML` | `tests/test_page.py::test_page_links_to_the_panel` |
| 5 | Existing tests on `create_app` arguments, page text and argument list still pass | the whole suite (274 passed); no existing test needed a change |

## Changed files

- `specdesk/api.py`, `specdesk/__main__.py`, `specdesk/static/index.html`
- `tests/test_api_panel.py` (new), `tests/test_main.py`, `tests/test_page.py`
- `README.md`, `docs/DECISIONS.md` (entry 29), `docs/ROADMAP.md`
- `docs/Reports/025.md` (this report)

## Test result

`uv run --with pytest --with httpx python scripts/verify.py`: exit 0. Python 274 passed (2 deprecation warnings from
installed packages), panel 25 passed, panel build succeeded. Before the implementation the 6 new test cases failed.

## What is left

Nothing required by the specification. Not checked: the built panel and the new link in a real browser.

- The server looks for `panel/dist` only at start, so a first build needs a restart.
- Without a build, the `Panel` link answers 404.
- The roadmap item for task 020 (verify script) is still unticked; it was left as it is.

```
