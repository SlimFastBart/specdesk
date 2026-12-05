"""Build a bounded text summary of a target project, so the intake model knows what it writes specs for."""

import json
import os
import re
from pathlib import Path

SKIPPED = frozenset(
    ".git .venv venv node_modules __pycache__ .pytest_cache .mypy_cache dist build .spec-forge".split()
)
DEPTH = 3
MAX_ENTRIES = 20
MAX_SPECS = 30
RULE_LINES = 40
TRUNCATED = "... truncated"

_MAKE_TEST = re.compile(r"^test[ \t]*:(?!:?=)", re.MULTILINE)
_SPEC_NUMBER = re.compile(r"([0-9]{3,})-")


def _read(path: Path) -> str | None:
    """Return the text of a file, or None when it is missing or cannot be read."""
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None


def _entries(folder: Path) -> list[tuple[str, bool]]:
    """List a folder as (name, is a folder), folders first; an unreadable folder or entry is left out."""
    entries = []
    try:
        with os.scandir(folder) as found:
            for entry in found:
                if entry.name in SKIPPED:
                    continue
                try:
                    entries.append((entry.name, entry.is_dir()))
                except OSError:
                    continue
    except OSError:
        return []
    return sorted(entries, key=lambda entry: (not entry[1], entry[0]))


def _tree(folder: Path, depth: int = 1) -> list[str]:
    entries = _entries(folder)
    indent = "  " * (depth - 1)
    lines = []
    for name, is_dir in entries[:MAX_ENTRIES]:
        lines.append(f"{indent}{name}{'/' if is_dir else ''}")
        if is_dir and depth < DEPTH:
            lines += _tree(folder / name, depth + 1)
    if len(entries) > MAX_ENTRIES:
        lines.append(f"{indent}... {len(entries) - MAX_ENTRIES} more")
    return lines


def _has_npm_test(text: str) -> bool:
    try:
        return bool(json.loads(text)["scripts"]["test"])
    except (ValueError, KeyError, TypeError):
        return False


def detect_test_command(project_dir: Path) -> str | None:
    """Guess how the project runs its tests; None when nothing says so."""
    if "pytest" in (_read(project_dir / "pyproject.toml") or ""):
        return "uv run pytest"
    if _has_npm_test(_read(project_dir / "package.json") or ""):
        return "npm test"
    if _MAKE_TEST.search(_read(project_dir / "Makefile") or ""):
        return "make test"
    return None


def next_task_number(project_dir: Path) -> str:
    """The number the next approved draft gets, as three digits; folders do not count."""
    entries = _entries(project_dir / "Docs" / "Tasks")
    matches = (_SPEC_NUMBER.match(name) for name, is_dir in entries if not is_dir)
    return f"{max((int(match[1]) for match in matches if match), default=0) + 1:03d}"


def _specs(project_dir: Path) -> list[str]:
    names = [name for name, is_dir in _entries(project_dir / "Docs" / "Tasks") if not is_dir]
    lines = names[:MAX_SPECS] or ["none"]
    if len(names) > MAX_SPECS:
        lines.append(f"... {len(names) - MAX_SPECS} more")
    return lines + [f"Next number: {next_task_number(project_dir)}"]


def _cut(body: str, room: int) -> str:
    """Keep the whole lines that fit into room together with the truncation mark."""
    if len(body) <= max(room, len(TRUNCATED)):
        return body
    end = body.rfind("\n", 0, max(room - len(TRUNCATED), 0))
    return body[: end + 1] + TRUNCATED


def project_summary(project_dir: Path, *, max_chars: int = 6000) -> str:
    """Describe the project's layout, test command, specs and rules in at most max_chars characters.

    Raises FileNotFoundError for a missing folder, and ValueError when max_chars is too small for the
    parts that are never cut.
    """
    if not project_dir.is_dir():
        raise FileNotFoundError(f"Project folder not found: {project_dir}")
    name = project_dir.resolve().name
    rules = (_read(project_dir / "CLAUDE.md") or "").splitlines()[:RULE_LINES]
    bodies = {
        "Layout": "\n".join(_tree(project_dir)),
        "Test command": detect_test_command(project_dir) or "",
        "Specs": "\n".join(_specs(project_dir)),
        "Rules": "\n".join(rules).rstrip(),
    }
    bodies = {heading: body or "none" for heading, body in bodies.items()}

    def render() -> str:
        return "\n\n".join([f"Project: {name}", *(f"## {heading}\n{body}" for heading, body in bodies.items())])

    for heading in ("Layout", "Rules"):
        excess = len(render()) - max_chars
        if excess > 0:
            bodies[heading] = _cut(bodies[heading], len(bodies[heading]) - excess)

    text = render()
    if len(text) > max_chars:
        raise ValueError(f"max_chars={max_chars} is too small, the summary needs at least {len(text)}")
    return text
