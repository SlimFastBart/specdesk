# specdesk: working rules

specdesk is a local web chat (FastAPI backend, browser front end) that turns a sentence into a spec and queues it for
spec-forge. Read `docs/ROADMAP.md` for the current phase and `docs/DECISIONS.md` before changing structure.

- Every decision that changes behaviour, structure or a default goes into `docs/DECISIONS.md` (context, decision, consequence).
- Behaviour changes need a test that fails before the change and passes after it.
- Keep one file-based source of truth: conversations and usage in SQLite, the queue in spec-forge's inbox files.
- Never call the Anthropic API. The model is reached only through the `claude` command line tool.
- Tests never call a real model; they use a fake `claude` script or an injected runner.
- Panel logic and components are tested with Vitest.
- Panel tests never call a real server; they inject `fetch`.
- Commit messages: short imperative subject, the reason in the body when it is not obvious.
- Planning lives in Claude Docs: "PROJECT ROADMAP specdesk" (id 98051e6a-b5f2-4739-9018-80a8192d39cd, https://claude.ai/artifact/KmnGWhJGQEvUntCKAX8E2g) and its index "PROJECT MASTER specdesk" (id 46288180-cfe2-43da-943c-7ba420614b07, https://claude.ai/artifact/9fUoVWhKFvJNXo7jfVgiPp). When a phase or its gate is finished, update the phase row in the status table and what the real run confirmed; a new document goes into the Master. Read the doc first; change only what happened.
