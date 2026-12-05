Review: PASS

I found no defect that fails an acceptance criterion. This was a read-only review, so I did not run the tests or the build. The report's "363 Python tests passed, 27 panel tests passed" is unverified here. I did not try the page in a browser, and neither did the builder.

## Criteria

| N | Result | Basis |
|---|---|---|
| 1 | met | `specdesk/api.py:326-333` returns number, title, url and labels without the body. `GithubError` becomes 502 `<reason>: <detail>`, and `project()` gives 404. |
| 2 | met | `specdesk/api.py:335-346` fetches the issue before creating the conversation, so a failed lookup leaves nothing behind. It sends nothing to the model. Zero, non-digit and overlong numbers are 404. |
| 3 | met | `specdesk/api.py:315-324` maps the listed reasons to 404, 409 and 502. The arguments passed to `pr_opener` match the signature of `open_pull_request`. |
| 4 | met | `specdesk/github.py:39-42`. An empty or whitespace-only body is left out. |
| 5 | met | `specdesk/static/index.html:209-216` returns unless both parts are present, sets `input.value`, and sends nothing. The test checks the page text, as the spec asks. |
| 6 | met | The new API tests use fakes, `Popen` is patched to fail, and the model runner raises if called. |

The diff stat shows no "Do not touch" file changed. `docs/DECISIONS.md` has entry 34 and the README lists the routes.

## Minor notes (none blocking)

- **JSON body protection depends on the FastAPI version.** The locked and installed version, 0.165.1, checks content type strictly by default. `pyproject.toml` still allows `fastapi>=0.115`, and I understand older releases parse a body sent without a `Content-Type` as JSON (not checked here). On such a version, the guarantee that the PR route cannot be triggered by a simple cross-site request would be weaker. `test_a_pull_request_needs_a_json_body` covers no body and `text/plain`, but not a body without a content type.
- **The PR body is loosely validated.** `NewPullRequest` (`specdesk/api.py:43-44`) ignores unknown keys, so `{"isue": 12}` opens a pull request that closes no issue. It also accepts `0` or negative numbers, which end up as `Closes #-1` in the PR text.
- **The conversation route takes no body.** Another web page open in the owner's browser could therefore POST to it, which runs `gh issue view` and creates a conversation. It sends nothing to the model. The spec defines the route this way, and the existing `/run` route also takes no body.
- **Changing only the hash does nothing.** `openFromHash` runs once on page load. A link that changes only the `#` part of an already open chat page will not fill the box. A full navigation, such as from `/panel/`, works.
- **The report has no `Stats:` line**, as the scripted audit noted.
