Review: PASS

All seven acceptance criteria are met by the code, and each has a test in `tests/test_context.py`. This review is from reading the diff and `specdesk/api.py:100-189`. I ran no tests, as the brief requires, so "136 passed" and the fail-before-change run are the report's claims.

## Criteria

| N | Result | Note |
|---|---|---|
| 1 | met | The `Project:` line comes first, the four sections follow in order, and empty ones hold `none`. |
| 2 | met | The tree lists folders first, sorted by name, to depth 3, with the listed names skipped and a 20-entry cap with `... N more`. |
| 3 | met | The preference order is pytest, then npm, then make, otherwise `None`. |
| 4 | met, with a reading choice | Files are listed with a cap of 30. See nit 1 on how the next number is counted. |
| 5 | met | The first 40 lines of `CLAUDE.md` are shown, with trailing blank space stripped. |
| 6 | met | `_cut` stays within the room it is given, and Layout is cut before Rules. If the uncut sections alone exceed the limit, it raises `ValueError`. The spec does not cover that case, and decision 14 records the choice. |
| 7 | met | A missing folder raises `FileNotFoundError`, read and list errors are swallowed, and the order is stable. |

## Scope and project rules
- The changes are the two new files, an appended decision 14, and the report and job-base files. No existing code or tests were touched.
- Nothing in the new code calls a model or the Anthropic API.

## Findings (none blocking)

1. **Nit, `specdesk/context.py:77-84`: the next number can differ from the one approval assigns.** `_specs` counts files only, while `_next_number` (`specdesk/api.py:132-134`) counts every entry, folders included. With a folder `Docs/Tasks/050-archive/` and no higher-numbered file, the summary reports a number of 050 or lower and approval writes `051-...`. The code comment and decision 14 both say the two are counted the same way, which is not true for this case.
   - Separately, a name such as `007.md` or `007_x.md` is listed but not counted. The spec says "highest three-digit prefix", so this is a narrower reading. It matches approval, and the report discloses it.
2. **Nit, `specdesk/context.py:17`: some Makefile test targets are missed.** A rule with several targets, such as `check test:`, has a `test:` target for make but gives `None`.
3. **Nit, `specdesk/context.py:61`: an empty test script counts as absent.** `{"scripts": {"test": ""}}` gives no `npm test`, although the key exists.
4. **Note for the task that wires this in: links are followed.** A symlinked folder or `CLAUDE.md` pointing outside the project would have its names or text included in the summary. The spec does not ask for containment, and nothing in this diff sends the summary anywhere.

## Audit
The soft finding is correct: `Docs/Reports/011.md` has no `Stats:` line. It does not affect any acceptance criterion.
