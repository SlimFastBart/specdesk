from specdesk.intake import INTAKE_PROMPT, Chat, Questions, SpecDraft, parse_reply


def test_questions_are_the_numbered_lines_and_at_most_three():
    reply = "Sure.\n<questions>\n1.  Which page?  \n\n  2. Which user?\n3. Which format?\n4. When?\n</questions>"
    assert parse_reply(reply) == Questions(("Which page?", "Which user?", "Which format?"))


def test_spec_is_the_stripped_text_between_the_tags():
    reply = "Here it is:\n<spec>\n\n# Task 001: x\n\n```\ncode\n```\n\n</spec>\nAnything else?"
    assert parse_reply(reply) == SpecDraft("# Task 001: x\n\n```\ncode\n```")


def test_spec_wins_and_an_empty_or_unclosed_block_is_chat():
    both = "<questions>\n1. Why?\n</questions>\n<spec>body</spec>"
    assert parse_reply(both) == SpecDraft("body")
    for reply in (
        "<spec>  \n </spec>",
        "<spec>\n# Task 001: x",
        "<questions>\n\n</questions>",
        "<questions>\n1. Why?",
    ):
        assert parse_reply(reply) == Chat(reply)


def test_anything_else_is_stripped_chat():
    assert parse_reply("  Hello there.\n") == Chat("Hello there.")
    assert parse_reply("") == Chat("")


def test_a_block_inside_a_code_fence_is_chat():
    for reply in (
        "The format is:\n```\n<spec>\n# Task 001: x\n</spec>\n```",
        "~~~text\n<questions>\n1. Why?\n</questions>\n~~~",
        "````markdown\n```\n<spec>x</spec>\n```\n````",
        "```\n<spec>x</spec>",
    ):
        assert parse_reply(reply) == Chat(reply)
    # an example in a fence does not hide the real block after it
    reply = "```\n<spec>example</spec>\n```\n<spec>real</spec>"
    assert parse_reply(reply) == SpecDraft("real")
    # a closing tag shown in a fence inside the spec does not end the spec
    reply = "<spec>\na\n```\n</spec>\n```\nb\n</spec>"
    assert parse_reply(reply) == SpecDraft("a\n```\n</spec>\n```\nb")


def test_prompt_describes_the_protocol_and_the_spec_format():
    prompt = " ".join(INTAKE_PROMPT.split()).lower()
    for words in (
        # the three answer forms and the limit
        "<questions>", "</questions>", "1. ", "<spec>", "</spec>", "plain text", "at most three",
        # when to ask
        "only when", "too vague", "never ask twice in a row about the same thing",
        # spec format
        "# task nnn: <title>",
        "status: todo depends on: none model: sonnet turns: 60",
        "goal", "scope", "do not touch", "acceptance criteria", "numbered", "checkable by a test", "tests",
        # languages
        "spec in english", "questions in the user's language",
    ):
        assert words in prompt, words
    # the header line keeps its exact spacing
    assert "Status: todo   Depends on: none   Model: sonnet   Turns: 60" in INTAKE_PROMPT
