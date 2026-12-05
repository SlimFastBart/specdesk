"""Check a spec draft against what spec-forge reads from its header and what its reviewer expects."""

import os
import posixpath
import re
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

SECTIONS = ("Goal", "Scope", "Do not touch", "Acceptance criteria", "Tests")
MODELS = ("sonnet", "opus", "haiku")

_TITLE = re.compile(r"# Task [0-9]{3}: \S")
_FIELD = re.compile(r"(Status|Depends\s+on|Model|Turns):")
_HEADING = re.compile(r"(#{1,2})\s+(.*)")
_ITEM = re.compile(r"([0-9]+)\.(?:\s+|$)(.*)")
_FENCE = re.compile(r"\s*(`{3,}(?=[^`]*$)|~{3,})")
_INLINE_CODE = re.compile(r"(`+).+?\1")
_PATH = re.compile(r"(?=\S*/|\S*\.[A-Za-z0-9]{1,5}$)\S+")
_VAGUE = re.compile(r"\b(etc|and\s+so\s+on|appropriate|properly|as\s+needed|should\s+work)\b", re.IGNORECASE)
_PLACEHOLDER = re.compile(r"\bTODO\b|\bTBD\b|<(?:[A-Za-z_][\w .-]*|\.\.\.)>")


@dataclass(frozen=True)
class Problem:
    code: str
    message: str


def _outside_fences(lines: list[str]) -> list[str]:
    """Blank the lines of fenced code, so that what they quote is not checked."""
    visible = []
    fence = ""
    for line in lines:
        mark = _FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not line[mark.end() :].strip():
                fence = ""
            visible.append("")
        elif mark:
            fence = mark[1]
            visible.append("")
        else:
            visible.append(line)
    return visible


def _check_title(lines: list[str]) -> list[Problem]:
    first = next((line.strip() for line in lines if line.strip()), "")
    if _TITLE.match(first):
        return []
    found = f"'{first}'" if first else "nothing"
    return [Problem("title", f"The first line must be '# Task NNN: <title>' with a three-digit number, found {found}")]


def _check_header(lines: list[str]) -> list[Problem]:
    header = next((line for line in lines[:8] if line.startswith("Status:")), "")
    parts = _FIELD.split(header)
    fields = {" ".join(name.split()): value.strip() for name, value in zip(parts[1::2], parts[2::2])}
    problems = []

    if not header:
        problems.append(Problem("header", "Add a header line starting with 'Status: todo' within the first 8 lines"))
    elif fields["Status"] != "todo":
        problems.append(Problem("header", f"Status must be todo, found '{fields['Status']}'"))

    turns = fields.get("Turns", "")
    if not turns:
        problems.append(Problem("turns", "Add 'Turns: N' to the header, with N between 20 and 150"))
    elif not (re.fullmatch(r"[0-9]{1,6}", turns) and 20 <= int(turns) <= 150):
        problems.append(Problem("turns", f"Turns must be between 20 and 150, found {turns}"))

    model = fields.get("Model", "")
    if not model:
        problems.append(Problem("model", "Add 'Model: sonnet', 'opus' or 'haiku' to the header"))
    elif model not in MODELS:
        problems.append(Problem("model", f"Model must be sonnet, opus or haiku, found '{model}'"))

    return problems


def _sections(lines: list[str], visible: list[str]) -> dict[str, list[int]]:
    """Map each '## ' heading, in lower case, to the numbers of the lines under it."""
    sections: dict[str, list[int]] = {}
    body = None
    for number, line in enumerate(visible):
        heading = _HEADING.match(line)
        if heading:
            body = sections.setdefault(heading[2].strip().lower(), []) if heading[1] == "##" else None
        elif body is not None and lines[number].strip():
            body.append(number)
    return sections


def _items(lines: list[str]) -> list[tuple[int, str]]:
    """Read the numbered items; indented and directly following lines belong to the item above them."""
    items: list[tuple[int, str]] = []
    current = False
    for line in lines:
        item = _ITEM.match(line)
        if item:
            items.append((int(item[1][:6]), item[2]))
            current = True
        elif not line.strip():
            current = False
        elif items and (current or line[0].isspace()):
            items[-1] = (items[-1][0], f"{items[-1][1]} {line.strip()}")
            current = True
    return items


def _check_criteria(items: list[tuple[int, str]]) -> list[Problem]:
    numbers = [number for number, _ in items]
    if len(numbers) >= 2 and numbers == list(range(1, len(numbers) + 1)):
        return []
    found = ", ".join(map(str, numbers)) or "none"
    message = f"Acceptance criteria need at least two items numbered 1, 2, ... without gaps, found {found}"
    return [Problem("criteria", message)]


def _check_vague(items: list[tuple[int, str]]) -> list[Problem]:
    problems = []
    for number, text in items:
        words = [" ".join(word.split()) for word in _VAGUE.findall(_INLINE_CODE.sub(" ", text))]
        if words:
            found = ", ".join(f"'{word}'" for word in words)
            problems.append(Problem("vague", f"Criterion {number} is vague ({found}): say what can be checked"))
    return problems


def _check_placeholders(visible: list[str]) -> list[Problem]:
    found = [match for line in visible for match in _PLACEHOLDER.findall(_INLINE_CODE.sub(" ", line))]
    if not found:
        return []
    return [Problem("placeholder", f"Replace the placeholders with real text: {', '.join(dict.fromkeys(found))}")]


def _check_paths(lines: list[str], project_dir: Path) -> list[Problem]:
    """Report each path named in these lines that is not in the project and not marked '(new)'."""
    problems: dict[str, Problem] = {}  # by normalised path, so that each is reported once
    for line in lines:
        for span in _INLINE_CODE.finditer(line):
            path = span[0][1:-1]
            if span[1] != "`" or not _PATH.fullmatch(path) or "*" in path:
                continue
            if line[span.end() :].lstrip().startswith("(new)"):
                continue
            normal = posixpath.normpath(path.replace("\\", "/"))
            # a Windows path has an anchor for '/x', '\x' and 'C:x', whatever system this runs on
            if PureWindowsPath(path).anchor or normal.split("/")[0] == "..":
                message = f"The path '{path}' is outside the project: name files relative to the project folder"
            elif not os.path.exists(project_dir / normal):
                message = f"The path '{path}' does not exist in the project: correct it, or write (new) right after it"
            else:
                continue
            problems.setdefault(normal, Problem("missing-path", message))
    return list(problems.values())


def check_spec(markdown: str, project_dir: Path | None = None) -> list[Problem]:
    """Return what is wrong with a spec, in rule order; an empty list means it can be queued.

    The paths a spec names are only checked when the project folder is given.
    """
    lines = markdown.splitlines()
    visible = _outside_fences(lines)
    problems = _check_title(lines) + _check_header(visible)

    sections = _sections(lines, visible)
    for name in SECTIONS:
        body = sections.get(name.lower())
        if body is None:
            problems.append(Problem("section", f"Add the section '## {name}'"))
        elif not body:
            problems.append(Problem("section", f"The section '## {name}' is empty"))

    # a missing or empty section is already reported as such
    criteria = sections.get("acceptance criteria")
    items = _items([visible[number] for number in criteria or []])
    if criteria:
        problems += _check_criteria(items)

    problems += _check_vague(items) + _check_placeholders(visible)
    if project_dir is not None:
        numbers = sections.get("scope", []) + sections.get("do not touch", [])
        problems += _check_paths([visible[number] for number in numbers], project_dir)
    return problems
