Review: PASS

All five acceptance criteria are met by the code and each has a test. The wider goal, "make sure it can never change them", is **not** guaranteed by the lists the spec prescribes (finding 1). The report and DECISIONS entry 15 both say so, and the owner should settle it with a follow-up task.

I reviewed the diff and source only. I ran no tests or `claude`, so the reported "145 passed" and the fail-before run are unverified.

## Criteria

| N | Result | Evidence |
|---|---|---|
| 1 | Met | `specdesk/runner.py:28-35` adds both flags after the system prompt and before `--resume`, and omits them for empty lists. The test compares the exact argv. The prompt goes through stdin (`runner.py:74`), so the multi-value flags cannot swallow it. |
| 2 | Met | `specdesk/__main__.py:49-58` always passes both lists. `test_main_defaults` checks the literal values passed to `run_turn`. Repair turns use the same runner (`api.py:96`, `api.py:122`). |
| 3 | Met | `specdesk/intake.py:27-30` covers all four instructions, and the key-word test checks each. |
| 4 | Met | `specdesk/__main__.py:39`. The parametrized test covers the default, `--project` only, both options, `--cwd` only, and an explicit `--cwd .` alongside `--project`. |
| 5 | Met | `test_no_tool_is_both_read_only_and_blocked`. |

## Scope and project rules
- None of the "Do not touch" files changed.
- Leaving `specdesk/api.py` unchanged is right: it receives a ready-made runner. The report explains this.
- DECISIONS entry 15 has context, decision and consequence, and no existing entry was edited.
- The new tests use a fake script or an injected runner, so no real model is called.

## Findings (none blocks this task)

1. **Read-only is not enforced (spec-level gap, important for the owner).** `specdesk/intake.py:7` is a block list, and `--allowedTools` pre-approves tools without removing any others.
   - `PowerShell`, MCP tools and subagents are not blocked. On this Windows machine, a user or project setting that allows `PowerShell`, or a permissive default permission mode, could let an intake turn change files.
   - Because `claude` now runs in the target project by default, that project's `.claude/settings.json`, including any permissions and hooks, may also apply to intake turns. Hooks are commands that these tool lists do not govern. DECISIONS entry 15 mentions only the user's permission settings.
   - Suggested follow-up: restrict the available tools to the three read tools (for example with `--tools`), shut out MCP servers (`--strict-mcp-config`), and decide how to treat project settings. Check the flags against the installed `claude`, then try by hand to make it create a file.
   - The builder could not add `PowerShell` without departing from the exact lists in criterion 1.

2. **A missing `--project` folder now breaks chat (minor).** With `--project` pointing to a folder that does not exist yet and no `--cwd`, `Popen` fails and every turn returns "cannot start claude: …". Before this change chat ran in the current directory, and approval created the folder (`api.py:140`). A startup check with a clear message would fix it.

3. **Relative arguments in `--claude-cmd` resolve differently (nit).** In something like `python tools/wrapper.py`, the script path is now looked up from the project folder unless `--cwd` is given.

4. **README may be incomplete (nit).** `README.md:19` lists `--cwd`, and the matched line does not say it now defaults to `--project`. The spec ruled out other changes to existing docs, so this belongs in a later task.

5. **Report format (soft, from the audit).** The report has no `Stats:` line. It also states that most new tests were not seen failing one by one, because collection stopped at the import error.

## For the owner
The report's by-hand check is still open: no real `claude` has been run with these flags. The read tools are also not confined to the project folder by specdesk, and whatever the model reads goes into the conversation, as DECISIONS entry 15 records.
