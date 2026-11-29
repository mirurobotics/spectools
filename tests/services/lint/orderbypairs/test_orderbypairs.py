import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.orderbypairs import orderbypairs


@pytest.mark.parametrize(
    "values",
    [["name:asc", "name:desc", "plain", 3], "name:asc", []],
)
def test_check_accepts_complete_pairs(values: object) -> None:
    assert _messages({"SortOrderBy": {"enum": values}}) == []


def test_check_reports_missing_directions() -> None:
    values = ["size:up", "name:asc", "created_at:desc", "created_at:asc", "a:b:asc"]
    assert _messages({"SortOrderBy": {"enum": values}}) == [
        "SortOrderBy field 'a:b' is missing direction(s): ['desc']",
        "SortOrderBy field 'name' is missing direction(s): ['desc']",
        "SortOrderBy field 'size' is missing direction(s): ['asc', 'desc']",
    ]


def test_check_ignores_other_schemas() -> None:
    assert _messages({"Sort": {"enum": ["name:asc"]}}) == []


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = orderbypairs.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
