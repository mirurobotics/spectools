import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.varnameprefix import varnameprefix


@pytest.mark.parametrize(
    "varnames",
    [
        ["KIND_A", "KIND_B"],
        ["ONLY_ONE"],
        ["ONLY_ONE", 42],
        ["A_X", "B_Y"],
        ["ALPHA", "BETA"],
        ["STATUS_IN_PROGRESS", "STATUS_DONE"],
        "KIND_A",
    ],
)
def test_check_accepts_consistent_varnames(varnames: object) -> None:
    assert _messages({"Kind": {"x-enum-varnames": varnames}}) == []


def test_check_reports_outliers_from_dominant_prefix() -> None:
    schemas = {"Kind": {"x-enum-varnames": ["KIND_A", "KIND_B", "OTHER_C", "D"]}}
    assert _messages(schemas) == [
        "Kind x-enum-varnames should all start with 'KIND_' "
        "but found outliers: ['D', 'OTHER_C']"
    ]


def test_check_groups_multi_word_varnames_by_head() -> None:
    varnames = ["STATUS_IN_PROGRESS", "STATUS_IN_REVIEW", "STATUS_DONE", "OTHER"]
    assert _messages({"Status": {"x-enum-varnames": varnames}}) == [
        "Status x-enum-varnames should all start with 'STATUS_' "
        "but found outliers: ['OTHER']"
    ]


def test_check_breaks_prefix_ties_by_list_order() -> None:
    varnames = ["MODE_A", "MODE_B", "KIND_A", "KIND_B"]
    assert _messages({"Kind": {"x-enum-varnames": varnames}}) == [
        "Kind x-enum-varnames should all start with 'MODE_' "
        "but found outliers: ['KIND_A', 'KIND_B']"
    ]


def test_check_ignores_non_mapping_schemas() -> None:
    assert _messages({"Kind": "not a mapping"}) == []


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = varnameprefix.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
