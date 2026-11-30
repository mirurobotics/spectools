import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.objectexample import objectexample


def test_check_reads_successful_responses_only() -> None:
    responses = {
        "200": {"$ref": "#/components/schemas/Device"},
        "404": {"$ref": "#/components/schemas/Error"},
    }
    schemas = {
        "Device": {"type": "object", "example": {}},
        "Error": {"type": "object"},
        "Orphan": {"type": "object"},
    }
    document = {
        "paths": {"/devices": {"get": {"responses": responses}}},
        "components": {"schemas": schemas},
    }
    assert objectexample.check(CheckInput("spec.yaml", document)) == []


@pytest.mark.parametrize(
    "schemas",
    [
        {"Device": {"type": "object"}},
        {"Device": {"properties": {}}},
        {"Device": {"allOf": [{"$ref": "#/components/schemas/Base"}]}},
        {"Device": {"allOf": [{"properties": {}}]}},
        {"Device": {"$ref": "#/components/schemas/Base"}},
        {"Device": {"type": "object", "x-miru-example-exempt": "true"}},
    ],
)
def test_check_reports_object_without_example(schemas: dict[str, object]) -> None:
    assert _messages("Device", schemas) == [
        "Device resolves to an object schema but does not define a top-level "
        "example; add example or set x-miru-example-exempt: true."
    ]


@pytest.mark.parametrize(
    ("name", "schemas"),
    [
        ("Device", {"Device": {"type": "object", "example": {}}}),
        ("Device", {"Device": {"type": "object", "x-miru-example-exempt": True}}),
        ("BaseDevice", {"BaseDevice": {"type": "object"}}),
        ("DeviceRequest", {"DeviceRequest": {"type": "object"}}),
        ("DeviceList", {"DeviceList": {"type": "object"}}),
        ("Device", {"Device": {"type": "string"}}),
        ("Device", {"Device": {"allOf": [{"$ref": "#/components/schemas/Device"}]}}),
        ("Device", {}),
    ],
)
def test_check_accepts_examples_exemptions_and_others(
    name: str, schemas: dict[str, object]
) -> None:
    assert _messages(name, schemas) == []


def _messages(name: str, schemas: dict[str, object]) -> list[str]:
    responses = {"200": {"$ref": f"#/components/schemas/{name}"}}
    document = {
        "paths": {"/devices": {"get": {"responses": responses}}},
        "components": {"schemas": {"Base": {"type": "object"}, **schemas}},
    }
    findings = objectexample.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
