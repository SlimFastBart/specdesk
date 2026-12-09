"""Keep conversations, messages, spec drafts and usage snapshots in a SQLite file."""

import json
import sqlite3
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    created TEXT NOT NULL,
    session_id TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id),
    role TEXT NOT NULL,
    text TEXT NOT NULL,
    created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
    id INTEGER PRIMARY KEY,
    five_hour REAL,
    seven_day REAL,
    resets_at INTEGER,
    cost_usd REAL NOT NULL,
    recorded TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id),
    markdown TEXT NOT NULL,
    problems TEXT NOT NULL,
    status TEXT NOT NULL,
    path TEXT,
    created TEXT NOT NULL
);
"""

DRAFT_STATUSES = ("draft", "approved", "rejected")


@dataclass(frozen=True)
class Message:
    id: int
    role: str
    text: str
    created: str


@dataclass(frozen=True)
class ConversationInfo:
    id: int
    title: str
    created: str
    messages: int


@dataclass(frozen=True)
class UsageInfo:
    five_hour: float | None
    seven_day: float | None
    resets_at: int | None
    recorded: str


@dataclass(frozen=True)
class Draft:
    id: int
    markdown: str
    problems: tuple[str, ...]
    status: str
    path: str | None
    created: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path: str | Path):
        # one connection shared by all threads; the lock lets only one of them use it at a time
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        self._db.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def create_conversation(self, title: str = "") -> int:
        return self._insert("INSERT INTO conversations (title, created) VALUES (?, ?)", (title, _now()))

    def add_message(self, conversation_id: int, role: str, text: str) -> int:
        if role not in ("user", "assistant"):
            raise ValueError(f"unknown role: {role}")
        # inserts nothing when the conversation does not exist
        with self._lock, self._db:
            cursor = self._db.execute(
                "INSERT INTO messages (conversation_id, role, text, created) "
                "SELECT id, ?, ?, ? FROM conversations WHERE id = ?",
                (role, text, _now(), conversation_id),
            )
        if cursor.rowcount == 0:
            raise KeyError(conversation_id)
        return cursor.lastrowid

    def messages(self, conversation_id: int) -> list[Message]:
        rows = self._select(
            "SELECT id, role, text, created FROM messages WHERE conversation_id = ? ORDER BY id", (conversation_id,)
        )
        return [Message(*row) for row in rows]

    def rename_conversation(self, conversation_id: int, title: str) -> None:
        with self._lock, self._db:
            cursor = self._db.execute("UPDATE conversations SET title = ? WHERE id = ?", (title, conversation_id))
        if cursor.rowcount == 0:
            raise KeyError(conversation_id)

    def delete_conversation(self, conversation_id: int) -> None:
        # the messages and drafts of a conversation go with it
        with self._lock, self._db:
            self._db.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            self._db.execute("DELETE FROM drafts WHERE conversation_id = ?", (conversation_id,))
            cursor = self._db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        if cursor.rowcount == 0:
            raise KeyError(conversation_id)

    def set_session(self, conversation_id: int, session_id: str) -> None:
        with self._lock, self._db:
            cursor = self._db.execute(
                "UPDATE conversations SET session_id = ? WHERE id = ?", (session_id, conversation_id)
            )
        if cursor.rowcount == 0:
            raise KeyError(conversation_id)

    def session(self, conversation_id: int) -> str | None:
        rows = self._select("SELECT session_id FROM conversations WHERE id = ?", (conversation_id,))
        return rows[0][0] if rows else None

    def conversations(self) -> list[ConversationInfo]:
        rows = self._select(
            "SELECT c.id, c.title, c.created, COUNT(m.id) FROM conversations c "
            "LEFT JOIN messages m ON m.conversation_id = c.id GROUP BY c.id ORDER BY c.id DESC"
        )
        return [ConversationInfo(id, title or f"Conversation {id}", created, count) for id, title, created, count in rows]

    def save_draft(self, conversation_id: int, markdown: str, problems: Sequence[str]) -> int:
        # inserts nothing when the conversation does not exist
        with self._lock, self._db:
            cursor = self._db.execute(
                "INSERT INTO drafts (conversation_id, markdown, problems, status, created) "
                "SELECT id, ?, ?, 'draft', ? FROM conversations WHERE id = ?",
                (markdown, json.dumps(list(problems)), _now(), conversation_id),
            )
        if cursor.rowcount == 0:
            raise KeyError(conversation_id)
        return cursor.lastrowid

    def draft(self, conversation_id: int) -> Draft | None:
        rows = self._select(
            "SELECT id, markdown, problems, status, path, created FROM drafts "
            "WHERE conversation_id = ? ORDER BY id DESC LIMIT 1",
            (conversation_id,),
        )
        if not rows:
            return None
        id, markdown, problems, status, path, created = rows[0]
        return Draft(id, markdown, tuple(json.loads(problems)), status, path, created)

    def set_draft_status(self, draft_id: int, status: str, path: str | None = None) -> None:
        if status not in DRAFT_STATUSES:
            raise ValueError(f"unknown status: {status}")
        with self._lock, self._db:
            cursor = self._db.execute("UPDATE drafts SET status = ?, path = ? WHERE id = ?", (status, path, draft_id))
        if cursor.rowcount == 0:
            raise KeyError(draft_id)

    def record_usage(
        self, five_hour: float | None, seven_day: float | None, resets_at: int | None, cost_usd: float
    ) -> None:
        self._insert(
            "INSERT INTO usage (five_hour, seven_day, resets_at, cost_usd, recorded) VALUES (?, ?, ?, ?, ?)",
            (five_hour, seven_day, resets_at, cost_usd, _now()),
        )

    def latest_usage(self) -> UsageInfo | None:
        rows = self._select("SELECT five_hour, seven_day, resets_at, recorded FROM usage ORDER BY id DESC LIMIT 1")
        return UsageInfo(*rows[0]) if rows else None

    def total_cost(self) -> float:
        # TOTAL, unlike SUM, gives 0.0 for no rows
        return self._select("SELECT TOTAL(cost_usd) FROM usage")[0][0]

    def _insert(self, sql: str, values: tuple) -> int:
        with self._lock, self._db:
            return self._db.execute(sql, values).lastrowid

    def _select(self, sql: str, values: tuple = ()) -> list[tuple]:
        with self._lock:
            return self._db.execute(sql, values).fetchall()
