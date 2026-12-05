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


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    (root / "pkg").mkdir(parents=True)
    (root / "pkg" / "app.py").write_text("", encoding="utf-8")
    (root / "app.py").write_text("", encoding="utf-8")
    return root


def path_problems(scope: str, project: Path) -> list[str]:
    """Check SPEC with another Scope line; return the messages, all of which must be `missing-path`."""
    problems = check_spec(broken("- `app.py`", f"- {scope}"), project)
    assert [problem.code for problem in problems] == ["missing-path"] * len(problems)
    return [problem.message for problem in problems]


def test_existing_paths_give_no_problem(project):
    assert path_problems("`app.py`, `pkg/app.py`, `pkg`, `pkg/` and `pkg/../app.py`", project) == []


def test_a_missing_path_is_reported_once(project):
    markdown = broken("- `app.py`", "- `pkg/gone.py` and `pkg/gone.py`").replace("everything else", "`pkg/gone.py`")
    problems = check_spec(markdown, project)
    assert [problem.code for problem in problems] == ["missing-path"]
    assert "'pkg/gone.py'" in problems[0].message


def test_each_missing_path_is_its_own_problem(project):
    paths = ["gone.py", "data.json", "docs/"]
    messages = path_problems(", ".join(f"`{path}`" for path in paths), project)
    assert len(messages) == len(paths)
    assert all(f"'{path}'" in message for path, message in zip(paths, messages))


@pytest.mark.parametrize(
    "line",
    ["`gone.py` (new)", "`gone/`(new): a folder", "`../gone.py` (new)", "`gone.py` (new) next to `app.py`"],
)
def test_a_new_path_is_never_a_problem(project, line):
    assert path_problems(line, project) == []
    assert check_spec(broken("everything else", line), project) == []


def test_new_marks_only_the_reference_before_it(project):
    messages = path_problems("`gone.py` next to `other.py` (new)", project)
    assert len(messages) == 1
    assert "'gone.py'" in messages[0]


@pytest.mark.parametrize(
    "line",
    ["`tests/test_*.py`", "`Status: todo`", "`check_spec`", "`greet()`", "`uv run pkg/gone.py`", "``gone.py``"],
)
def test_globs_and_other_code_spans_are_skipped(project, line):
    assert path_problems(line, project) == []


@pytest.mark.parametrize("path", ["../x", "pkg/../../x", "..\\x.py", "/etc/hosts", "C:/x.py", "C:\\x.py"])
def test_a_path_outside_the_project_is_a_problem(project, path):
    (project.parent / "x").write_text("", encoding="utf-8")  # existing does not make it part of the project
    messages = path_problems(f"`{path}`", project)
    assert len(messages) == 1
    assert f"'{path}'" in messages[0]
    assert "outside the project" in messages[0]


def test_other_sections_are_not_checked(project):
    markdown = (
        broken("Add a button.", "Add `goal.py`.")
        .replace("saves the form.", "saves `criteria.py`.")
        .replace("Each criterion has its own test.", "See `tests/gone.py`.")
        + "\n## Notes\n`notes.py`\n"
    )
    assert check_spec(markdown, project) == []


def test_without_a_folder_paths_are_not_checked():
    assert check_spec(broken("- `app.py`", "- `gone.py` and `../x`")) == []
