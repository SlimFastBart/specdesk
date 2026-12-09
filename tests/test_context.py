import os
from pathlib import Path

import pytest

from specdesk.context import detect_test_command, next_task_number, project_summary


def make(root: Path, *names: str) -> Path:
    """Create empty files; a name ending in '/' is a folder."""
    for name in names:
        path = root / name
        if name.endswith("/"):
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
    return root


def section(text: str, name: str) -> list[str]:
    body = text.split(f"## {name}\n", 1)[1]
    return body.split("\n\n## ", 1)[0].split("\n")


def test_summary_has_the_project_line_and_the_sections_in_order(tmp_path):
    project = make(tmp_path / "demo", "./")

    text = project_summary(project)

    assert text.splitlines()[0] == "Project: demo"
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    assert headings == ["## Layout", "## Test command", "## Specs", "## Rules"]
    assert section(text, "Layout") == ["none"]
    assert section(text, "Test command") == ["none"]
    assert section(text, "Specs") == ["none", "Next number: 001"]
    assert section(text, "Rules") == ["none"]


def test_layout_is_a_sorted_tree_with_skips_and_limits(tmp_path):
    skipped = ".git .venv venv node_modules __pycache__ .pytest_cache .mypy_cache dist build .spec-forge".split()
    make(tmp_path, "b.txt", "a.txt", "src/z.py", "src/pkg/deep/too_deep.py", "empty/")
    make(tmp_path, *(f"{name}/x" for name in skipped), "src/__pycache__/x", "src/build")
    make(tmp_path, *(f"many/f{number:02d}" for number in range(23)), "many/node_modules/x")

    layout = section(project_summary(tmp_path), "Layout")

    assert layout == [
        "empty/",
        "many/",
        *(f"  f{number:02d}" for number in range(20)),
        "  ... 3 more",
        "src/",
        "  pkg/",
        "    deep/",
        "  z.py",
        "a.txt",
        "b.txt",
    ]


def test_the_test_command_is_detected_in_order_of_preference(tmp_path):
    assert detect_test_command(tmp_path) is None

    (tmp_path / "Makefile").write_text("test-all:\n\techo\ntest := 1\n")
    assert detect_test_command(tmp_path) is None
    (tmp_path / "Makefile").write_text("build:\n\techo\ntest: build\n\techo\n")
    assert detect_test_command(tmp_path) == "make test"

    (tmp_path / "package.json").write_text('{"scripts": {"build": "x"}}')
    assert detect_test_command(tmp_path) == "make test"
    (tmp_path / "package.json").write_text('﻿{"scripts": {"test": "jest"}}', encoding="utf-8")
    assert detect_test_command(tmp_path) == "npm test"

    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    assert detect_test_command(tmp_path) == "npm test"
    (tmp_path / "pyproject.toml").write_text("[dependency-groups]\ndev = ['pytest']\n")
    assert detect_test_command(tmp_path) == "uv run pytest"
    assert section(project_summary(tmp_path), "Test command") == ["uv run pytest"]


@pytest.mark.parametrize("content", ["not json", "[]", '{"scripts": []}', '{"scripts": "test"}'])
def test_an_odd_package_json_gives_no_test_command(tmp_path, content):
    (tmp_path / "package.json").write_text(content)

    assert detect_test_command(tmp_path) is None


def test_specs_are_listed_with_the_next_number(tmp_path):
    make(tmp_path, "Docs/Tasks/notes.md", "Docs/Tasks/archive/")
    assert section(project_summary(tmp_path), "Specs") == ["notes.md", "Next number: 001"]

    make(tmp_path, *(f"Docs/Tasks/{number:03d}-task.md" for number in range(1, 33)), "Docs/Tasks/041-last.md")

    assert section(project_summary(tmp_path), "Specs") == [
        *(f"{number:03d}-task.md" for number in range(1, 31)),
        "... 4 more",
        "Next number: 042",
    ]


def test_the_next_task_number_follows_the_highest_spec_file(tmp_path):
    assert next_task_number(tmp_path) == "001"
    make(tmp_path, "Docs/Tasks/")
    assert next_task_number(tmp_path) == "001"

    make(tmp_path, "Docs/Tasks/002-b.md", "Docs/Tasks/015-a.md", "Docs/Tasks/020-folder.md/")

    assert next_task_number(tmp_path) == "016"
    assert section(project_summary(tmp_path), "Specs")[-1] == "Next number: 016"


def test_rules_are_the_first_40_lines_of_claude_md(tmp_path):
    assert section(project_summary(tmp_path), "Rules") == ["none"]

    (tmp_path / "CLAUDE.md").write_text("".join(f"rule {number}\n" for number in range(50)))

    assert section(project_summary(tmp_path), "Rules") == [f"rule {number}" for number in range(40)]


def test_the_limit_cuts_layout_first_and_then_rules(tmp_path):
    make(tmp_path, *(f"file{number:02d}.txt" for number in range(15)), "Docs/Tasks/001-a.md")
    (tmp_path / "CLAUDE.md").write_text("".join(f"rule number {number}\n" for number in range(20)))
    full = project_summary(tmp_path)
    assert project_summary(tmp_path, max_chars=len(full)) == full

    shorter = project_summary(tmp_path, max_chars=len(full) - 50)
    assert len(shorter) <= len(full) - 50
    layout = section(shorter, "Layout")
    assert layout[-1] == "... truncated"
    assert layout[:-1] == section(full, "Layout")[: len(layout) - 1]
    for name in ("Test command", "Specs", "Rules"):
        assert section(shorter, name) == section(full, name)

    for limit in range(len(full) - 1, 150, -1):
        text = project_summary(tmp_path, max_chars=limit)
        assert len(text) <= limit
        assert section(text, "Test command") == section(full, "Test command")
        assert section(text, "Specs") == section(full, "Specs")
        if section(text, "Rules") != section(full, "Rules"):
            assert section(text, "Layout") == ["... truncated"]
            assert section(text, "Rules")[-1] == "... truncated"

    with pytest.raises(ValueError):
        project_summary(tmp_path, max_chars=50)


def test_the_default_limit_is_6000_characters(tmp_path):
    make(tmp_path, *(f"d{folder:02d}/{'x' * 30}{number:02d}" for folder in range(20) for number in range(20)))

    text = project_summary(tmp_path)

    assert 5900 < len(text) <= 6000
    assert section(text, "Layout")[-1] == "... truncated"


def test_missing_folders_fail_unreadable_files_do_not_and_output_is_stable(tmp_path, monkeypatch):
    with pytest.raises(FileNotFoundError):
        project_summary(tmp_path / "missing")

    make(tmp_path, "pyproject.toml", "package.json", "b", "a", "locked/inside")
    (tmp_path / "Makefile").write_text("test:\n")
    (tmp_path / "CLAUDE.md").write_text("secret\n")
    read_text, scandir = Path.read_text, os.scandir

    def locked_read(path, *args, **kwargs):
        if path.name in ("pyproject.toml", "package.json", "CLAUDE.md"):
            raise PermissionError(path)
        return read_text(path, *args, **kwargs)

    def locked_scandir(path):
        if Path(path).name == "locked":
            raise PermissionError(path)
        return scandir(path)

    monkeypatch.setattr(Path, "read_text", locked_read)
    monkeypatch.setattr(os, "scandir", locked_scandir)

    text = project_summary(tmp_path)

    assert section(text, "Test command") == ["make test"]
    assert section(text, "Rules") == ["none"]
    assert "locked/" in section(text, "Layout")
    assert "  inside" not in section(text, "Layout")
    assert project_summary(tmp_path) == text
