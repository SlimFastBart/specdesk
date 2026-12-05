"""Tests for scripts/verify.py. No real pytest or npm runs here."""

import importlib.util
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parent.parent
PYTEST = [sys.executable, "-m", "pytest", "-q"]
NPM = "/fake/bin/npm"
NPM_TEST = [NPM, "--prefix", "panel", "test"]
NPM_BUILD = [NPM, "--prefix", "panel", "run", "build"]


def load():
    spec = importlib.util.spec_from_file_location("verify_script", REPO / "scripts" / "verify.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeRun:
    def __init__(self, *codes):
        self.codes = list(codes)
        self.calls = []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        return SimpleNamespace(returncode=self.codes.pop(0))

    @property
    def commands(self):
        return [command for command, _ in self.calls]


def which(name):
    return NPM if name == "npm" else None


def make_panel(root, installed=True):
    (root / "panel").mkdir()
    (root / "panel" / "package.json").write_text("{}", encoding="utf-8")
    if installed:
        (root / "panel" / "node_modules").mkdir()


def test_pytest_failure_is_returned_at_once(tmp_path):
    make_panel(tmp_path)
    run = FakeRun(3)

    assert load().main(run=run, root=tmp_path, which=which) == 3
    assert run.calls == [(PYTEST, {"cwd": tmp_path})]


@pytest.mark.parametrize("code", [0, 5])
def test_without_panel_only_pytest_runs(tmp_path, code):
    run = FakeRun(code)

    assert load().main(run=run, root=tmp_path, which=which) == code
    assert run.commands == [PYTEST]


@pytest.mark.parametrize(
    "codes, expected, commands",
    [
        ((0, 0, 0), 0, [PYTEST, NPM_TEST, NPM_BUILD]),
        ((0, 2, 0), 2, [PYTEST, NPM_TEST]),
        ((0, 0, 4), 4, [PYTEST, NPM_TEST, NPM_BUILD]),
    ],
)
def test_panel_tests_and_build_run_in_order(tmp_path, codes, expected, commands):
    make_panel(tmp_path)
    run = FakeRun(*codes)

    assert load().main(run=run, root=tmp_path, which=which) == expected
    assert run.commands == commands
    assert all(kwargs == {"cwd": tmp_path} for _, kwargs in run.calls)


@pytest.mark.parametrize(
    "installed, npm, missing",
    [
        (False, NPM, ["node_modules"]),
        (True, None, ["npm"]),
        (False, None, ["node_modules", "npm"]),
    ],
)
def test_missing_requirement_is_named_and_fails(tmp_path, capsys, installed, npm, missing):
    make_panel(tmp_path, installed=installed)
    run = FakeRun(0)

    assert load().main(run=run, root=tmp_path, which=lambda name: npm) == 1
    assert run.commands == [PYTEST]
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("panel:")
    # "npm ci" in the advice must not count as naming npm as missing
    named = lines[0].split("(")[0]
    assert ("node_modules" in named) == ("node_modules" in missing)
    assert ("npm" in named) == ("npm" in missing)


def test_commands_are_string_lists_without_shell_or_environment(tmp_path, monkeypatch):
    make_panel(tmp_path)
    run = FakeRun(0, 0, 0)
    module = load()

    # Any read of the environment raises. Undone at once, because pytest reads it too.
    with monkeypatch.context() as patch:
        patch.setattr(os, "environ", None)
        code = module.main(run=run, root=tmp_path, which=which)

    assert code == 0
    for command, kwargs in run.calls:
        assert isinstance(command, list)
        assert all(isinstance(part, str) for part in command)
        assert "shell" not in kwargs and "env" not in kwargs


def test_spec_forge_config_uses_the_verify_script():
    config = json.loads((REPO / "spec-forge.json").read_text(encoding="utf-8"))

    assert config == {
        "name": "specdesk",
        "verify": "uv run --with pytest --with httpx python scripts/verify.py",
        "builder": "claude",
        "settings": "spec-forge-session.json",
        "git": True,
        "baseBranch": "main",
        "model": "sonnet",
        "permissionMode": "acceptEdits",
        "commitIgnore": ["uv.lock"],
    }
