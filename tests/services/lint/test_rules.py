from typing import Final

from spectools.services.lint.analysis.analysis import CheckInput, Rule
from spectools.services.lint.rules import describe_rules, run_checks

_BREAKS_EVERY_RULE: Final = {
    "paths": {"/devices": {"post": {"summary": "Create a device", "requestBody": {}}}},
    "components": {
        "schemas": {
            "Kind": {"enum": ["a"], "x-enum-varnames": "KIND_A"},
            "Mode": {"x-enum-varnames": ["MODE_A", "MODE_B", "OTHER"]},
        }
    },
}


def test_run_checks_runs_every_rule() -> None:
    findings = run_checks(CheckInput("spec.yaml", _BREAKS_EVERY_RULE))
    assert {finding.rule for finding in findings} == set(Rule) - {Rule.INVALIDINPUT}


def test_describe_rules_lists_every_rule() -> None:
    lines = describe_rules().split("\n")
    assert lines[0] == "Rules:"
    assert [line.split(":")[0] for line in lines[1:]] == [f"- {rule}" for rule in Rule]
