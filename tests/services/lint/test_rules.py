from spectools.services.lint.analysis.analysis import CheckInput, Rule
from spectools.services.lint.rules import describe_rules, run_checks


def test_run_checks_runs_registered_rules() -> None:
    document = {"enum": ["a"], "x-enum-varnames": "A"}
    findings = run_checks(CheckInput("spec.yaml", document))
    assert [finding.rule for finding in findings] == [Rule.VARNAMEPARITY]


def test_describe_rules_lists_every_rule() -> None:
    lines = describe_rules().split("\n")
    assert lines[0] == "Rules:"
    assert [line.split(":")[0] for line in lines[1:]] == [f"- {rule}" for rule in Rule]
