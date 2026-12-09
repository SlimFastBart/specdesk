import sqlite3
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta

import pytest

from specdesk.store import Store


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


def test_drafts_are_created_in_old_files_and_the_newest_is_returned(tmp_path):
    path = tmp_path / "chat.db"
    old = Store(path)
    conversation = old.create_conversation("kept")
    old.close()
    # a file from before this task
    db = sqlite3.connect(path)
    db.execute("DROP TABLE IF EXISTS drafts")
    db.close()

    store = Store(path)
    other = store.create_conversation()
    assert store.draft(conversation) is None
    first = store.save_draft(conversation, "one", ["bad title", "no tests"])
    assert store.draft(conversation).problems == ("bad title", "no tests")
    second = store.save_draft(conversation, "two", [])
    assert second > first
    store.save_draft(other, "elsewhere", [])

    newest = store.draft(conversation)
    assert (newest.id, newest.markdown, newest.problems, newest.status, newest.path) == (second, "two", (), "draft", None)
    assert datetime.fromisoformat(newest.created).utcoffset() == timedelta(0)
    with pytest.raises(FrozenInstanceError):
        newest.status = "approved"
    with pytest.raises(KeyError):
        store.save_draft(99, "lost", [])
    store.close()


def test_set_draft_status_checks_the_status_and_the_id(store):
    conversation = store.create_conversation()
    draft = store.save_draft(conversation, "spec", [])
    for status, path in (("approved", "Docs/Tasks/001-a.md"), ("rejected", None), ("draft", None)):
        store.set_draft_status(draft, status, path)
        assert (store.draft(conversation).status, store.draft(conversation).path) == (status, path)

    with pytest.raises(ValueError):
        store.set_draft_status(draft, "done")
    assert store.draft(conversation).status == "draft"
    with pytest.raises(KeyError):
        store.set_draft_status(99, "approved")
