"""Turn the lines of `claude -p --output-format stream-json` into small typed events."""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class StreamEvent:
    kind: str
    text: str = ""
    session_id: str = ""
    cost_usd: float = 0.0
    five_hour: float | None = None
    seven_day: float | None = None
    resets_at: int | None = None
    is_error: bool = False


def _dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _str(value: object) -> str:
    return value if isinstance(value, str) else ""


def _float(value: object) -> float | None:
    # bool is a subclass of int, but it is not a number here
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return float(value)
    except OverflowError:
        return None


def _int(value: object) -> int | None:
    return value if type(value) is int else None


def parse_line(line: str) -> StreamEvent | None:
    """Return the event on one output line, or None for noise and invalid input."""
    try:
        data = _dict(json.loads(line))
    except (ValueError, RecursionError):
        return None

    kind = data.get("type")
    if kind == "system" and data.get("subtype") == "init":
        return StreamEvent("session", session_id=_str(data.get("session_id")))
    if kind == "stream_event":
        event = _dict(data.get("event"))
        delta = _dict(event.get("delta"))
        if event.get("type") == "content_block_delta" and delta.get("type") == "text_delta":
            return StreamEvent("text", text=_str(delta.get("text")))
    if kind == "rate_limit_event":
        windows = _dict(_dict(data.get("rate_limit_info")).get("unifiedWindows"))
        five_hour = _dict(windows.get("five_hour"))
        return StreamEvent(
            "usage",
            five_hour=_float(five_hour.get("utilization")),
            seven_day=_float(_dict(windows.get("seven_day")).get("utilization")),
            resets_at=_int(five_hour.get("resetsAt")),
        )
    if kind == "result":
        return StreamEvent(
            "result",
            text=_str(data.get("result")),
            session_id=_str(data.get("session_id")),
            cost_usd=_float(data.get("total_cost_usd")) or 0.0,
            is_error=data.get("is_error") is True,
        )
    return None
