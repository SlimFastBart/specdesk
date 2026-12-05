from pathlib import Path

import specdesk


def test_package_imports() -> None:
    assert specdesk is not None


def test_readme_has_panel_queue_line_once() -> None:
    readme = Path(__file__).parents[1] / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines()
    assert lines.count("The panel shows the task queue.") == 1


def test_readme_panel_section_says_how_the_panel_is_built() -> None:
    readme = Path(__file__).parents[1] / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines()
    sentence = "The panel is built with `npm ci` and `npm run build` in the `panel/` folder."
    assert lines.count(sentence) == 1
    assert lines.index("## Panel") < lines.index(sentence) < lines.index("## Intake")
