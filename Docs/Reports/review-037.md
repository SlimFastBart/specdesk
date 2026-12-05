Review: PASS

I found no blocking problems. This was a read-only review: I read the brief, the diff and related files, and did not run the tests or the verify script. The "441 Python tests, 33 panel tests, build passed" result is therefore the builder's claim. The count of 53 new test cases that I get from reading the test file matches the reported rise from 388 to 441.

## Acceptance criteria

| N | Result | Evidence |
|---|---|---|
| 1 | met | `prompt_hash` is the SHA-256 of the UTF-8 prompt. The test computes it separately with `hashlib`. |
| 2 | met | `check` returns `[]` or exactly one message. The changed-prompt message matches the spec text. Tests cover a missing file, bad JSON, a missing or non-string field, a non-object and another hash. |
| 3 | met | With no previous run (no baseline, `run: null`, or a missing run file), `accept` writes the run copy and a baseline ending in a newline. |
| 4 | met | The argument list and keyword arguments match the spec, with no shell. A non-zero return code returns before any write, and the test compares the folder byte for byte. |
| 5 | met | Failed results, empty results and wrong shapes are refused, both with and without a previous run. A repeated case is listed once. |
| 6 | met | `main` returns 0 or 1 for both commands and prints the problems or the message. |
| 7 | met by reading | `evals/baseline.json` has the content the spec gives, and a test runs `check` on it. I did not recompute the hash; that rests on the reported test run. |
| 8 | met | An autouse fixture makes `subprocess.Popen` fail, and `compare` is faked where a previous run exists. |

## Scope and project rules
- The diff holds the four files in scope plus the report and the job-base file. None of the "Do not touch" paths changed.
- `docs/DECISIONS.md` has entry 39 with context, decision and consequence.
- Nothing calls the Anthropic API or a real model.

## Non-blocking notes
1. **Printing on Windows (`specdesk/evalgate.py:129`):** `main` prints the message without setting stdout to UTF-8, although `specdesk/evalmodel.py:74` does set it. If output is redirected under a legacy code page and the message has a character that page cannot encode (from `evalkit compare` output or a path), `print` would raise `UnicodeEncodeError`. After a refusal the exit code is still non-zero, but the reason is lost. After a successful accept, the files are already written but the command would exit with an error. I inferred this from the code and did not reproduce it.
2. **Limits of the gate:** an old passing run can be accepted for a new prompt, and an unreadable baseline or a missing previous run skips the comparison. Both follow the spec, and the report and decision entry state them.
3. **Not tried for real:** `evalkit compare` was only faked and no real run has been accepted, as the report says. Compatibility with evalkit's actual command and run format rests on the spec.
4. **Audit finding:** the report has no `Stats:` line. This is a soft finding and does not affect the verdict.
