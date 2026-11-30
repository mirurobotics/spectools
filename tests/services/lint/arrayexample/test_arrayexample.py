import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.arrayexample import arrayexample


@pytest.mark.parametrize(
    "groups",
    [
        {"type": "array"},
        {"items": {}},
        {"$ref": "#/components/schemas/Groups"},
        {"allOf": [{"$ref": "#/components/schemas/Groups"}]},
    ],
)
def test_check_reports_array_without_example(groups: object) -> None:
    assert _messages({"properties": {"groups": groups}}) == [
        "Device.groups is an expanded array property reachable from a successful "
        "response but does not define a property-level example; add example to "
        "the property node."
    ]


def test_check_reads_inherited_properties() -> None:
    base = {"$ref": "#/components/schemas/Base"}
    assert len(_messages({"allOf": [base]})) == 1


@pytest.mark.parametrize(
    "device",
    [
        {"properties": {"groups": {"type": "array", "example": []}}},
        {"properties": {"groups": {"type": "string"}}},
        {"properties": {"tags": {"type": "array"}}},
        {"properties": {"groups": "bad"}},
        {"properties": {"total_count": {"type": "array"}}},
    ],
)
def test_check_accepts_examples_and_other_properties(device: object) -> None:
    assert _messages(device) == []


def _messages(device: object) -> list[str]:
    schemas = {
        "Device": device,
        "DeviceExpansion": {"enum": ["groups", "total_count"]},
        "DeviceListExpansion": {"enum": ["groups", "total_count"]},
        "Groups": {"type": "array"},
        "Base": {"properties": {"groups": {"type": "array"}}},
    }
    responses = {"200": {"$ref": "#/components/schemas/Device"}}
    document = {
        "paths": {"/devices": {"get": {"responses": responses}}},
        "components": {"schemas": schemas},
    }
    findings = arrayexample.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
