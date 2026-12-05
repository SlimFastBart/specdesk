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
