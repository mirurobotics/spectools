import pytest

from spectools.services.lint.analysis.analysis import CheckInput, Finding
from spectools.services.lint.arrayexample import arrayexample


@pytest.mark.parametrize("enum", ["DeviceExpansion", "DeviceListExpansion"])
def test_check_reads_either_expansion_enum(enum: str) -> None:
    schemas: dict[str, object] = {
        "Device": {"properties": {"groups": {"type": "array"}}},
        enum: {"enum": ["groups"]},
    }
    assert len(_check(schemas)) == 1


def test_check_pairs_list_expansions_with_resource() -> None:
    schemas: dict[str, object] = {
        "Device": {"properties": {"groups": {"type": "array"}}},
        "DeviceList": {"properties": {"groups": {"type": "array"}}},
        "DeviceListExpansion": {"enum": ["groups"]},
    }
    assert _check(schemas, "DeviceList") == []
    assert len(_check(schemas, "Device")) == 1


def test_check_skips_unreachable_schemas() -> None:
    schemas: dict[str, object] = {
        "Device": {"properties": {}},
        "Fleet": {"properties": {"groups": {"type": "array"}}},
        "FleetExpansion": {"enum": ["groups"]},
    }
    assert _check(schemas) == []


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


def test_check_lets_later_all_of_parts_win() -> None:
    groups = {"type": "array", "example": []}
    own = {"properties": {"groups": groups}}
    base = {"$ref": "#/components/schemas/Base"}
    assert len(_messages({"allOf": [own, base]})) == 1
    assert _messages({"allOf": [base, own]}) == []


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
    schemas: dict[str, object] = {
        "Device": device,
        "DeviceExpansion": {"enum": ["groups", "total_count"]},
        "DeviceListExpansion": {"enum": ["groups", "total_count"]},
        "Groups": {"type": "array"},
        "Base": {"properties": {"groups": {"type": "array"}}},
    }
    return [finding.message for finding in _check(schemas)]


def _check(schemas: dict[str, object], name: str = "Device") -> list[Finding]:
    responses = {"200": {"$ref": f"#/components/schemas/{name}"}}
    document = {
        "paths": {"/devices": {"get": {"responses": responses}}},
        "components": {"schemas": schemas},
    }
    return arrayexample.check(CheckInput("spec.yaml", document))
