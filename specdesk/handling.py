"""Handle one finished model answer: parse it, check a spec, ask for one repair and keep the draft."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from specdesk.intake import Questions, SpecDraft, parse_reply
from specdesk.spec_check import check_spec
from specdesk.store import Store


@dataclass(frozen=True)
class Outcome:
    kind: str  # "questions", "spec" or "chat"
    items: tuple[str, ...] = ()
    markdown: str = ""
    problems: tuple[str, ...] = ()


def _problems(markdown: str, project_dir: Path | None) -> tuple[str, ...]:
    return tuple(problem.message for problem in check_spec(markdown, project_dir))


def handle_reply(
    text: str,
    *,
    conversation_id: int,
    store: Store,
    repair: Callable[[str], str],
    project_dir: Path | None = None,
) -> Outcome:
    """Read an answer; a spec is saved as a draft, after at most one repair when it has problems."""
    reply = parse_reply(text)
    if isinstance(reply, Questions):
        return Outcome("questions", items=reply.items)
    if not isinstance(reply, SpecDraft):
        return Outcome("chat")

    markdown = reply.markdown
    problems = _problems(markdown, project_dir)
    if problems:
        listed = "\n".join(f"- {message}" for message in problems)
        try:
            answer = repair(f"The spec has these problems:\n{listed}\nFix them and answer with the whole spec.")
        except Exception:
            # a failed repair must not lose the draft we already have
            logging.getLogger(__name__).exception("spec repair failed")
        else:
            repaired = parse_reply(answer)
            if isinstance(repaired, SpecDraft):
                markdown = repaired.markdown
                problems = _problems(markdown, project_dir)

    store.save_draft(conversation_id, markdown, problems)
    return Outcome("spec", markdown=markdown, problems=problems)
