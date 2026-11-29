import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.orderbydefault import orderbydefault


def test_check_accepts_string_enum_with_default() -> None:
    schema = {"type": "string", "enum": ["name:asc"], "default": "name:asc"}
    assert _messages({"SortOrderBy": schema}) == []


@pytest.mark.parametrize(
    ("schema", "expected"),
    [
        ("bad", ["SortOrderBy must be an object schema."]),
        ({"type": "string"}, ["SortOrderBy must define a non-empty enum."]),
        ({"type": "string", "enum": []}, ["SortOrderBy must define a non-empty enum."]),
        ({"type": "string", "enum": ["a:asc"]}, ["SortOrderBy is missing default."]),
        (
            {"type": "string", "enum": ["a:asc"], "default": "b:asc"},
            ["SortOrderBy default 'b:asc' must be in enum."],
        ),
        (
            {"type": "string", "enum": "name:asc", "default": "name"},
            ["SortOrderBy must define a non-empty enum."],
        ),
        (
            {"enum": ["a:asc"], "default": "a:asc"},
            ["SortOrderBy must set type: string."],
        ),
        (
            {"type": "integer", "enum": ["a:asc"]},
            ["SortOrderBy must set type: string.", "SortOrderBy is missing default."],
        ),
        (
            {"type": "integer", "enum": ["a:asc"], "default": "b:asc"},
            [
                "SortOrderBy must set type: string.",
                "SortOrderBy default 'b:asc' must be in enum.",
            ],
        ),
        (
            {"type": "integer"},
            [
                "SortOrderBy must set type: string.",
                "SortOrderBy must define a non-empty enum.",
            ],
        ),
    ],
)
def test_check_reports_each_problem(schema: object, expected: list[str]) -> None:
    assert _messages({"SortOrderBy": schema}) == expected


def test_check_ignores_other_schemas() -> None:
    assert _messages({"Device": "bad"}) == []


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = orderbydefault.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
