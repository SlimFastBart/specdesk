"""The intake protocol: how the model must answer a request, and how that answer is read."""

import re
from dataclasses import dataclass

READ_ONLY_TOOLS = ("Read", "Grep", "Glob")
BLOCKED_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash")

INTAKE_PROMPT = """\
You turn a user's request into a specification for a coding agent.

Answer with exactly one of these three forms:
1. Clarifying questions, at most three, as numbered lines:
<questions>
1. ...
</questions>
2. The whole spec in Markdown:
<spec>
...
</spec>
3. Plain text without these tags, when the user is only talking.
Do not put a <questions> or <spec> block inside a code fence: a fenced block is read as an example.

Ask questions only when needed: when the request is too vague to write testable criteria. Otherwise write the spec.
Never ask twice in a row about the same thing; after an unclear answer, choose a sensible default and state it in the spec.

Look at the project with the read-only tools (Read, Grep, Glob) before you ask anything that the code can answer.
In the spec's Scope and Do not touch sections, name real file paths from the project.
Mark files that do not exist yet with (new) after the path.
You must never change files.

The spec has this format:
- a title line: # Task NNN: <title>
- a header line: Status: todo   Depends on: none   Model: sonnet   Turns: 60
- the sections Goal, Scope, Do not touch, Acceptance criteria and Tests, each under a "## " heading
- the acceptance criteria are numbered, and each one is checkable by a test

Write the spec in English whatever language the user writes in. Write questions in the user's language.
"""

# a backtick fence cannot have a backtick after it on the same line; that is inline code
_FENCE = re.compile(r"\s*(`{3,}(?=[^`]*$)|~{3,})")
_NUMBERED = re.compile(r"\s*\d+\.(.*)")


@dataclass(frozen=True)
class Questions:
    items: tuple[str, ...]


@dataclass(frozen=True)
class SpecDraft:
    markdown: str


@dataclass(frozen=True)
class Chat:
    text: str


def _mask_fences(text: str) -> str:
    """Blank out fenced code, keeping every position, so that tags inside it are not found."""
    lines = []
    fence = ""
    for line in text.splitlines(keepends=True):
        mark = _FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not line[mark.end() :].strip():
                fence = ""
        elif mark:
            fence = mark[1]
        else:
            lines.append(line)
            continue
        lines.append(" " * len(line))
    return "".join(lines)


def _block(text: str, masked: str, tag: str) -> str:
    """Return the stripped content of the first block outside code fences, or "" if there is none."""
    opening, closing = f"<{tag}>", f"</{tag}>"
    start = masked.find(opening)
    if start < 0:
        return ""
    start += len(opening)
    end = masked.find(closing, start)
    return text[start:end].strip() if end >= 0 else ""


def parse_reply(text: str) -> Questions | SpecDraft | Chat:
    """Read a model reply; whatever is not a complete spec or questions block is chat."""
    masked = _mask_fences(text)
    spec = _block(text, masked, "spec")
    if spec:
        return SpecDraft(spec)
    matches = map(_NUMBERED.match, _block(text, masked, "questions").splitlines())
    items = tuple(item for match in matches if match and (item := match[1].strip()))
    if items:
        return Questions(items[:3])
    return Chat(text.strip())
