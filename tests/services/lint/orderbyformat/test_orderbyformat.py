from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.orderbyformat import orderbyformat


def test_check_accepts_field_direction_values() -> None:
    values = ["name:asc", "created_at:desc", 3]
    assert _messages({"SortOrderBy": {"enum": values}}) == []


def test_check_reports_invalid_values() -> None:
    values = ["name:asc", "Name:asc", "name", "name:up", "a:b:asc", "name:ascending"]
    assert _messages({"SortOrderBy": {"enum": values}}) == [
        "SortOrderBy has invalid enum values (expected field:asc|desc): "
        "['Name:asc', 'name', 'name:up', 'a:b:asc', 'name:ascending']"
    ]


def test_check_ignores_other_schemas() -> None:
    assert _messages({"Sort": {"enum": ["Bad"]}}) == []


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = orderbyformat.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
