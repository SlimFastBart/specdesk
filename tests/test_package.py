from pathlib import Path

import specdesk


def test_package_imports() -> None:
    assert specdesk is not None


def test_readme_has_panel_queue_line_once() -> None:
    readme = Path(__file__).parents[1] / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines()
    assert lines.count("The panel shows the task queue.") == 1
