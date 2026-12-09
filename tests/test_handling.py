import pytest

from specdesk.handling import handle_reply
from specdesk.spec_check import check_spec
from specdesk.store import Store

GOOD = """# Task 001: greet

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Greet the user.

## Scope
- `greet.py`

## Do not touch
- nothing else

## Acceptance criteria
1. `greet()` returns `hello`.
2. `greet("Ann")` returns `hello Ann`.

## Tests
One test per criterion."""

BAD = GOOD.replace("# Task 001: greet", "# Greet").replace("Turns: 60", "Turns: 5")
STILL_BAD = GOOD.replace("Turns: 60", "Turns: 5")


def spec(markdown):
    return f"<spec>\n{markdown}\n</spec>"


def no_repair(problem_text):
    raise AssertionError("repair must not be called")


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


@pytest.fixture
def conversation(store):
    return store.create_conversation()


def handle(text, store, conversation, repair=no_repair):
    return handle_reply(text, conversation_id=conversation, store=store, repair=repair)


def test_questions_are_returned_and_nothing_is_saved(store, conversation):
    outcome = handle("<questions>\n1. Which language?\n2. Which folder?\n</questions>", store, conversation)
    assert (outcome.kind, outcome.items) == ("questions", ("Which language?", "Which folder?"))
    assert (outcome.markdown, outcome.problems) == ("", ())
    assert store.draft(conversation) is None


def test_a_clean_spec_is_saved_as_a_draft(store, conversation):
    outcome = handle(spec(GOOD), store, conversation)
    assert (outcome.kind, outcome.markdown, outcome.problems) == ("spec", GOOD, ())
    draft = store.draft(conversation)
    assert (draft.markdown, draft.problems, draft.status) == (GOOD, (), "draft")


@pytest.mark.parametrize("repaired", [GOOD, STILL_BAD])
def test_a_flawed_spec_is_repaired_once(store, conversation, repaired):
    asked = []

    def repair(problem_text):
        asked.append(problem_text)
        return spec(repaired)

    outcome = handle(spec(BAD), store, conversation, repair)

    assert len(asked) == 1
    messages = [problem.message for problem in check_spec(BAD)]
    assert len(messages) == 2
    assert all(message in asked[0] for message in messages)
    remaining = tuple(problem.message for problem in check_spec(repaired))
    assert (outcome.kind, outcome.markdown, outcome.problems) == ("spec", repaired, remaining)
    draft = store.draft(conversation)
    assert (draft.markdown, draft.problems, draft.status) == (repaired, remaining, "draft")


def test_a_failing_repair_keeps_the_original_draft(store, conversation):
    def repair(problem_text):
        raise RuntimeError("model gone")

    outcome = handle(spec(BAD), store, conversation, repair)

    problems = tuple(problem.message for problem in check_spec(BAD))
    assert (outcome.kind, outcome.markdown, outcome.problems) == ("spec", BAD, problems)
    draft = store.draft(conversation)
    assert (draft.markdown, draft.problems) == (BAD, problems)


@pytest.mark.parametrize("answer", ["I cannot do that.", "<questions>\n1. Why?\n</questions>"])
def test_a_repair_without_a_spec_keeps_the_original_draft(store, conversation, answer):
    outcome = handle(spec(BAD), store, conversation, lambda problem_text: answer)
    assert (outcome.kind, outcome.markdown) == ("spec", BAD)
    assert store.draft(conversation).markdown == BAD
    assert outcome.problems == store.draft(conversation).problems != ()


def test_the_repair_is_told_the_missing_paths(store, conversation, tmp_path):
    asked = []

    def repair(problem_text):
        asked.append(problem_text)
        return spec(GOOD)

    missing = GOOD.replace("- `greet.py`", "- `greet.py` and `lib/names.py`")
    outcome = handle_reply(
        spec(missing), conversation_id=conversation, store=store, repair=repair, project_dir=tmp_path
    )

    assert len(asked) == 1
    assert "'greet.py'" in asked[0] and "'lib/names.py'" in asked[0]
    # the repaired spec is checked against the project too
    assert len(outcome.problems) == 1 and "'greet.py'" in outcome.problems[0]
    assert store.draft(conversation).problems == outcome.problems


def test_chat_is_returned_and_nothing_is_saved(store, conversation):
    outcome = handle("Hello there.", store, conversation)
    assert (outcome.kind, outcome.items, outcome.markdown, outcome.problems) == ("chat", (), "", ())
    assert store.draft(conversation) is None


def test_a_new_spec_keeps_the_approved_draft(store, conversation):
    handle(spec(GOOD), store, conversation)
    approved = store.draft(conversation)
    store.set_draft_status(approved.id, "approved", "Docs/Tasks/001-greet.md")

    handle(spec(GOOD), store, conversation)

    newest = store.draft(conversation)
    assert newest.id > approved.id
    assert newest.status == "draft"
    # the store only reads the newest draft, so the older row is read directly
    rows = store._select("SELECT status, path FROM drafts WHERE id = ?", (approved.id,))
    assert rows == [("approved", "Docs/Tasks/001-greet.md")]
