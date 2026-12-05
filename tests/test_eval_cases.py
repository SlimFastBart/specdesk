"""The case file that evalkit runs against the intake prompt must stay valid."""

import json
import re
from collections import Counter
from pathlib import Path

CASES = Path(__file__).resolve().parent.parent / "evals" / "intake.jsonl"
TYPES = {"contains", "not_contains", "regex", "max_chars", "min_chars", "json_valid", "json_field", "judge"}
SPEC_CHECKS = (
    ("contains", "<spec>"),
    ("contains", "[spec_check: 0 problems]"),
    ("contains", "## Acceptance criteria"),
    ("regex", "Status: todo"),
)


def read_cases() -> list:
    return [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines()]


def test_there_are_ten_cases_with_unique_ids_and_prompts():
    cases = read_cases()

    assert len(cases) == 10
    assert all(isinstance(case, dict) for case in cases)
    for case in cases:
        for field in ("id", "prompt"):
            assert isinstance(case[field], str) and case[field], case
    assert len({case["id"] for case in cases}) == len(cases)


def test_every_check_is_well_formed():
    for case in read_cases():
        assert case["checks"], case["id"]
        for check in case["checks"]:
            assert check["type"] in TYPES, case["id"]
            if check["type"] in ("contains", "not_contains", "regex"):
                assert isinstance(check["value"], str), case["id"]
            if check["type"] == "regex":
                re.compile(check["value"])
            if check["type"] == "judge":
                assert isinstance(check["rubric"], str), case["id"]


def test_the_tags_have_the_listed_counts():
    cases = read_cases()

    assert all(len(case["tags"]) == 1 for case in cases)
    assert Counter(case["tags"][0] for case in cases) == {"spec": 4, "questions": 3, "chat": 2, "judge": 1}


def test_every_spec_case_has_the_four_spec_checks():
    for case in read_cases():
        if "spec" in case["tags"]:
            checks = {(check["type"], check.get("value")) for check in case["checks"]}
            assert checks >= set(SPEC_CHECKS), case["id"]
