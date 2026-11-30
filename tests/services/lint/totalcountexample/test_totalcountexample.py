import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.totalcountexample import totalcountexample


@pytest.mark.parametrize(
    "parameter",
    [
        {"name": "device_list_expansions", "example": ["owner"]},
        {"name": "device_list_expansions", "schema": {"example": "owner"}},
        {"name": "device_expansions", "example": "total_count"},
        {"name": "device_list_expansions", "example": 3},
    ],
)
def test_check_accepts_parameter(parameter: dict[str, object]) -> None:
    assert _messages(parameter) == []


@pytest.mark.parametrize(
    "parameter",
    [
        {"name": "device_list_expansions", "example": "total_count"},
        {"name": "device_list_expansions", "example": ["owner", "total_count"]},
        {"name": "device_list_expansions", "example": {"a": ["total_count"]}},
        {
            "name": "device_list_expansions",
            "schema": {"example": ["total_count"]},
        },
        {
            "name": "expand",
            "schema": {"$ref": "#/components/schemas/DeviceListExpansion"},
            "example": "total_count",
        },
        {
            "name": "expand",
            "schema": {"items": {"$ref": "#/components/schemas/DeviceListExpansion"}},
            "example": ["total_count"],
        },
    ],
)
def test_check_reports_total_count_example(parameter: dict[str, object]) -> None:
    name = parameter["name"]
    assert _messages(parameter) == [
        f"List expansion query parameter {name} used by GET /devices uses "
        "total_count in its example; use a relationship field example instead, or "
        "set x-miru-example-exempt: true if total_count is the only supported list "
        "expansion value."
    ]


def test_check_prefers_parameter_example_to_schema() -> None:
    parameter: dict[str, object] = {
        "name": "device_list_expansions",
        "example": ["owner"],
        "schema": {"example": ["total_count"]},
    }
    assert _messages(parameter) == []


def _messages(parameter: dict[str, object]) -> list[str]:
    operation = {"parameters": [{**parameter, "in": "query"}]}
    document = {"paths": {"/devices": {"get": operation}}}
    findings = totalcountexample.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
