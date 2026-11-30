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
        {
            "name": "expand",
            "schema": {
                "$ref": "#/components/schemas/Device",
                "items": {"$ref": "#/components/schemas/DeviceListExpansion"},
            },
            "example": "total_count",
        },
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


def test_check_matches_the_wire_name_of_a_component() -> None:
    parameters = {
        "DeviceListExpansions": {
            "name": "device_list_expansions",
            "in": "query",
            "example": "total_count",
        },
        "x_list_expansions": {
            "name": "expand",
            "in": "query",
            "example": "total_count",
        },
    }
    refs = [{"$ref": f"#/components/parameters/{key}"} for key in parameters]
    document = {
        "paths": {"/devices": {"get": {"parameters": refs}}},
        "components": {"parameters": parameters},
    }
    findings = totalcountexample.check(CheckInput("spec.yaml", document))
    assert [finding.message.split(" used by")[0] for finding in findings] == [
        "List expansion query parameter DeviceListExpansions"
    ]


def test_check_survives_cyclic_examples() -> None:
    example: list[object] = ["owner"]
    example.append(example)
    assert _messages({"name": "device_list_expansions", "example": example}) == []
    example.append("total_count")
    assert len(_messages({"name": "device_list_expansions", "example": example})) == 1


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
