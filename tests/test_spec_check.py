from pathlib import Path

import pytest

from specdesk.spec_check import check_spec

SPEC = """\
# Task 042: add a button

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
Add a button.

## Scope
- `app.py`

## Do not touch
- everything else

## Acceptance criteria
1. The page shows the button.
2. A click saves the form.

## Tests
Each criterion has its own test.
"""


def broken(old: str, new: str) -> str:
    assert old in SPEC
    return SPEC.replace(old, new)


def codes(markdown: str) -> list[str]:
    return [problem.code for problem in check_spec(markdown)]


def test_the_repository_specs_have_no_problems():
    specs = sorted((Path(__file__).parents[1] / "Docs" / "Tasks").glob("*.md"))
    assert specs
    found = {path.name: check_spec(path.read_text(encoding="utf-8")) for path in specs}
    assert found == {path.name: [] for path in specs}
    assert codes(SPEC) == []


@pytest.mark.parametrize(
    ("code", "old", "new"),
    [
        ("title", "# Task 042:", "# Task 42:"),
        ("header", "Status: todo", "Status: done"),
        ("turns", "Turns: 60", "Turns: 19"),
        ("turns", "Turns: 60", "Turns: 151"),
        ("turns", "Turns: 60", "Turns: many"),
        ("turns", "   Turns: 60", ""),
        ("model", "Model: sonnet", "Model: gpt"),
        ("model", "   Model: sonnet", ""),
        ("section", "## Goal\nAdd a button.\n", ""),
        ("section", "Add a button.\n", ""),
        ("section", "## Acceptance criteria\n1. The page shows the button.\n2. A click saves the form.\n", ""),
        ("criteria", "2. A click saves the form.\n", ""),
        ("criteria", "2. A click", "3. A click"),
        ("vague", "saves the form.", "saves the form properly, as needed."),
        ("vague", "saves the form.", "saves the form and so\n   on."),
        ("placeholder", "Add a button.", "Add a TODO."),
        ("placeholder", "Add a button.", "Add TBD and <name>."),
        ("placeholder", "Add a button.", "Add <...> here."),
    ],
)
def test_one_broken_rule_gives_exactly_its_code(code, old, new):
    assert codes(broken(old, new)) == [code]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Turns: 60", "Turns: 20"),
        ("Turns: 60", "Turns: 150"),
        ("Model: sonnet", "Model: opus"),
        ("Model: sonnet", "Model: haiku"),
        ("## Do not touch", "## DO NOT TOUCH"),
        ("Add a button.", "Add `<name>`, `TODO` and a < b > c, see <https://example.com>."),
        ("Add a button.", "```\n## Scope\nTBD <name>\n```"),
        ("saves the form.", "saves the `properly` field, fetched once."),
    ],
)
def test_allowed_variants_give_no_problems(old, new):
    assert codes(broken(old, new)) == []


@pytest.mark.parametrize(
    "header",
    [
        "Status: todo Depends on: none Model: sonnet Turns: 60",
        "Status:todo      Depends  on: none  Model:sonnet\t\tTurns:   60   ",
    ],
)
def test_header_spacing_does_not_matter(header):
    assert codes(broken("Status: todo   Depends on: none   Model: sonnet   Turns: 60", header)) == []


def test_empty_text_and_rule_order():
    assert codes("") == ["title", "header", "turns", "model"] + ["section"] * 5
    markdown = (
        broken("# Task 042:", "# Task:")
        .replace("Status: todo", "Status: done")
        .replace("Turns: 60", "Turns: 5")
        .replace("Model: sonnet", "Model: x")
        .replace("Add a button.", "TBD")
        .replace("## Tests", "## Other")
        .replace("2. A click saves the form.", "3. It should work.")
    )
    assert codes(markdown) == ["title", "header", "turns", "model", "section", "criteria", "vague", "placeholder"]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("# Task 042:", "# Task 42:", "The first line must be '# Task NNN: <title>' with a three-digit number, found '# Task 42: add a button'"),
        ("Status: todo", "Status: done", "Status must be todo, found 'done'"),
        ("Status: todo", "State: todo", "Add a header line starting with 'Status: todo' within the first 8 lines"),
        ("Turns: 60", "Turns: 500", "Turns must be between 20 and 150, found 500"),
        ("   Turns: 60", "", "Add 'Turns: N' to the header, with N between 20 and 150"),
        ("Model: sonnet", "Model: gpt", "Model must be sonnet, opus or haiku, found 'gpt'"),
        ("## Tests", "## Other", "Add the section '## Tests'"),
        ("Add a button.\n", "", "The section '## Goal' is empty"),
        ("2. A click", "3. A click", "Acceptance criteria need at least two items numbered 1, 2, ... without gaps, found 1, 3"),
        ("saves the form.", "saves the form properly.", "Criterion 2 is vague ('properly'): say what can be checked"),
        ("Add a button.", "Add TBD <name>.", "Replace the placeholders with real text: TBD, <name>"),
    ],
)
def test_messages_say_what_to_fix(old, new, message):
    assert message in [problem.message for problem in check_spec(broken(old, new))]
