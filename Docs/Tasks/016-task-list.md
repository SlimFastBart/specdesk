# Task 016: read the task list of the project

Status: todo   Depends on: none   Model: sonnet   Turns: 70

## Goal
Phase 3 shows the queue of the connected spec-forge project. First, a pure reader that turns the project's files into a list of tasks. Tasks 001 to 015 exist and are merged. The files are: specs in `Docs/Tasks/NNN-slug.md` (header line `Status: ...   Depends on: ...   Model: ...   Turns: ...`, title on the first line as `# Task NNN: title`), reports in `Docs/Reports/NNN.md` (a line `Verdict: GREEN`, `NEEDS-EYES` or `RED`), and the agent's files `.spec-forge/agent_status.txt` (lines like `2026-12-05T13:33:35 RUNNING 015` or `... DONE 015 green (exit 0)` or `... idle`) and `.spec-forge/events.jsonl` (one JSON object per line with `time`, `event`, `job`, and `outcome` and `exit` on `job_finished`).

## Scope
- `specdesk/queue.py` (new): `@dataclass(frozen=True) Task` with `number: str`, `slug: str`, `title: str`, `status: str`, `model: str`, `turns: int | None`, `depends_on: str`, `verdict: str | None`, `started: str | None`, `finished: str | None`; `list_tasks(project_dir: Path) -> list[Task]` sorted by number; `agent_state(project_dir: Path) -> AgentState` (`@dataclass(frozen=True)` with `state: str` one of `running`, `idle`, `unknown`; `job: str | None`; `time: str | None`; `outcome: str | None`)
- `specdesk/context.py`: make the number counting public as `next_task_number(project_dir: Path) -> str` (three digits, the number an approved draft gets) and use it inside `project_summary` and `specdesk/api.py` instead of the private `_specs`, so the number on the page and the number of an approval cannot differ
- `tests/test_queue.py` (new), `tests/test_context.py`, `tests/test_api_context.py`: new and updated tests
- `docs/DECISIONS.md`: append an entry (project rule)

## Do not touch
- `specdesk/stream.py`, `specdesk/store.py`, `specdesk/spec_check.py`, `specdesk/intake.py`, `specdesk/runner.py`, `specdesk/handling.py`, `specdesk/static/index.html`

## Acceptance criteria
1. `list_tasks` returns one `Task` per file named `NNN-slug.md` in `Docs/Tasks`, sorted by number; files and folders that do not match that name (and the `inbox` folder) are ignored; a missing `Docs/Tasks` folder gives an empty list.
2. Title, status, model, turns and depends_on come from the spec; a missing field gives `""` (turns: `None`); a spec without a title line gets the slug as title.
3. `verdict` is the upper-case word after `Verdict:` in `Docs/Reports/NNN.md`, or `None` without a report or without that line.
4. `started` and `finished` are the `time` of the last `job_started` and the last `job_finished` event of that job in `events.jsonl`; broken lines in the file are skipped; no file gives `None`.
5. `agent_state` reads the last non-empty line of `agent_status.txt`: `RUNNING 015` gives state `running`, job `015`; `DONE 015 green (exit 0)` gives state `idle`, job `015`, outcome `green`; anything else, an empty file or no file gives `unknown` with the other fields `None`; `time` is the first word of the line.
6. `next_task_number` returns the highest number plus one as three digits (`016`), `001` for an empty or missing folder, and ignores entries that are folders; `project_summary` shows the same number and an approval uses it (a test with a folder named like a spec checks that the page number and the approval number are equal).
7. None of the new functions raises on unreadable or non-UTF-8 files; they skip or return the empty value.

## Tests
Each criterion has its own test, using a temporary project folder; no real model and no real spec-forge run.
