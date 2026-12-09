import sqlite3
import threading
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta

import pytest

from specdesk.store import Store


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


def test_reopening_a_file_keeps_its_data(tmp_path):
    path = tmp_path / "chat.db"
    first = Store(path)
    conversation = first.create_conversation("kept")
    first.add_message(conversation, "user", "hello")
    first.set_session(conversation, "abc")
    first.record_usage(0.1, 0.2, 123, 0.5)
    first.close()

    second = Store(str(path))
    assert [c.title for c in second.conversations()] == ["kept"]
    assert [m.text for m in second.messages(conversation)] == ["hello"]
    assert second.session(conversation) == "abc"
    assert second.latest_usage().resets_at == 123
    assert second.total_cost() == 0.5
    second.close()


def test_ids_increase_and_messages_keep_insertion_order(store):
    first = store.create_conversation()
    second = store.create_conversation()
    assert second > first

    ids = [store.add_message(first, "user", "one")]
    store.add_message(second, "user", "elsewhere")
    ids.append(store.add_message(first, "assistant", "two"))

    messages = store.messages(first)
    assert [(m.id, m.role, m.text) for m in messages] == [(ids[0], "user", "one"), (ids[1], "assistant", "two")]
    assert datetime.fromisoformat(messages[0].created).utcoffset() == timedelta(0)
    with pytest.raises(FrozenInstanceError):
        messages[0].text = "changed"
    with pytest.raises(ValueError):
        store.add_message(first, "system", "no")
    assert len(store.messages(first)) == 2


def test_add_message_to_missing_conversation_raises_key_error(store):
    with pytest.raises(KeyError):
        store.add_message(99, "user", "lost")
    assert store.messages(99) == []


def test_session_is_none_until_set_and_can_be_replaced(store):
    conversation = store.create_conversation()
    assert store.session(conversation) is None
    store.set_session(conversation, "first")
    assert store.session(conversation) == "first"
    store.set_session(conversation, "second")
    assert store.session(conversation) == "second"
    with pytest.raises(KeyError):
        store.set_session(99, "lost")


def test_conversations_newest_first_with_counts_and_default_title(store):
    assert store.conversations() == []
    first = store.create_conversation("named")
    second = store.create_conversation()
    store.add_message(first, "user", "one")
    store.add_message(first, "assistant", "two")

    listed = store.conversations()
    assert [(c.id, c.title, c.messages) for c in listed] == [
        (second, f"Conversation {second}", 0),
        (first, "named", 2),
    ]
    assert datetime.fromisoformat(listed[0].created).utcoffset() == timedelta(0)


def test_usage_rows_latest_and_total_cost(store):
    assert store.latest_usage() is None
    assert store.total_cost() == 0.0

    store.record_usage(0.1, 0.2, 100, 0.25)
    store.record_usage(None, None, None, 0.5)

    latest = store.latest_usage()
    assert (latest.five_hour, latest.seven_day, latest.resets_at) == (None, None, None)
    assert datetime.fromisoformat(latest.recorded).utcoffset() == timedelta(0)
    assert store.total_cost() == 0.75


def test_store_works_from_several_threads(store):
    conversation = store.create_conversation()
    errors = []

    def work():
        try:
            for _ in range(50):
                store.add_message(conversation, "user", "hi")
                store.messages(conversation)
        except Exception as error:
            errors.append(error)

    threads = [threading.Thread(target=work) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert len(store.messages(conversation)) == 100


def test_using_a_closed_store_raises():
    store = Store(":memory:")
    store.close()
    with pytest.raises(sqlite3.ProgrammingError):
        store.conversations()
    with pytest.raises(sqlite3.ProgrammingError):
        store.create_conversation()


def test_deleting_a_conversation_removes_its_messages_and_drafts(store):
    gone = store.create_conversation("gone")
    kept = store.create_conversation("kept")
    store.add_message(gone, "user", "hello")
    store.save_draft(gone, "# Task", [])
    store.add_message(kept, "user", "stay")

    store.delete_conversation(gone)

    assert [c.title for c in store.conversations()] == ["kept"]
    assert store.messages(gone) == []
    assert store.draft(gone) is None
    assert [m.text for m in store.messages(kept)] == ["stay"]
    with pytest.raises(KeyError):
        store.delete_conversation(gone)


def test_renaming_a_conversation(store):
    chat = store.create_conversation("old")
    store.rename_conversation(chat, "new")
    assert [c.title for c in store.conversations()] == ["new"]
    with pytest.raises(KeyError):
        store.rename_conversation(chat + 1, "x")
