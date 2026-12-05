Review: PASS

# Review of task 025: the server serves the built panel

The diff (`eb95a0b...HEAD`) meets all five acceptance criteria, and I found no blocking defect. I reviewed by reading the diff and code. I did not run tests, a build or the server, so "274 passed, panel 25 passed" is the report's claim.

## Criteria
| N | Result | Evidence |
|---|---|---|
| 1 | Met | `specdesk/api.py:317-318` mounts `StaticFiles(html=True)` at `/panel` after all the `/api` routes. `test_a_built_panel_is_served_and_leaves_the_api_alone` checks the index, `assets/x.js` and `/api/conversations`. |
| 2 | Met | The mount requires `panel_dir` to be set and to hold an `index.html` file. The test covers no folder, a missing folder and an empty folder, and checks that `/` still answers 200. |
| 3 | Met | `specdesk/__main__.py:18` and `:64` pass `<repository>/panel/dist`, resolved from the package location. `test_main_serves_the_panel_built_in_the_repository` checks the value while running from another directory. |
| 4 | Met | The link is static markup at `specdesk/static/index.html:49`. `test_page_links_to_the_panel` checks that it appears once, before the script, and that the page has no `innerHTML`. |
| 5 | Met (by reading; suite not run) | No existing test was changed. The new `panel_dir` parameter is optional, and the argument list of `python -m specdesk` is unchanged. |

## Audit findings
- **"required artifact missing: index.html" (hard, criteria 1 and 2): false positive.** In those criteria, `index.html` is the file inside `panel_dir` that controls the mount, and the tests create it in a temporary folder. It is not a deliverable of this task. The audit probably picked up the file name from the criterion text.
- **No `Stats:` line (soft): confirmed.** `Docs/Reports/025.md` has none. This does not affect behaviour.

## Scope and documents
- Nothing on the "Do not touch" list appears in the diff.
- The README "Panel" section, DECISIONS entry 29 and the ROADMAP tick are present.
- Besides the files in scope, the diff adds only the report and `jobbase-025.txt`.

## Integration check
`panel/vite.config.ts` sets `base: "./"`, and the existing `panel/dist/index.html` refers to `./assets/...`, so the assets resolve under `/panel/`. The panel's API calls use absolute `/api/...` paths, so they reach the server's routes from there.

## Notes (not blocking)
- The built panel and the new link have not been checked in a real browser, as the report says. The tests use stand-in files and do not check the content type of the `.js` asset.
- Without a build, the `Panel` link answers 404, and a first build needs a server restart. The spec allows this, and the report and DECISIONS entry 29 both record it.
