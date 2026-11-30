from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.expansionprops import expansionprops


def test_check_accepts_known_values() -> None:
    schemas: dict[str, object] = {
        "BaseDevice": {
            "properties": {"id": {}, "config_schema_id": {}},
            "allOf": [{"$ref": "#/components/schemas/Device"}],
        },
        "Device": {
            "allOf": [
                {"$ref": "#/components/schemas/BaseDevice"},
                {"$ref": "other.yaml#/Device"},
                {"properties": {"created_by": {}}},
                "bad",
            ]
        },
        "Release": {},
        "ReleaseNote": {},
        "DeviceExpansion": {
            "enum": ["created_by", "config_schema", "current_release", "release_note"]
        },
        "DeviceListExpansion": {"enum": ["total_count", "created_by"]},
    }
    assert _messages(schemas) == []


def test_check_reports_unknown_values() -> None:
    schemas: dict[str, object] = {
        "Item": {"properties": {"name": {}, "configuration": {}}},
        "Release": {},
        "ItemExpansion": {"enum": ["name", "tags", "owner", "config", "release_foo"]},
        "ItemListExpansion": {"enum": ["total_count", "owner"]},
    }
    assert _messages(schemas) == [
        "ItemExpansion has values that are not properties of Item: "
        "['config', 'owner', 'release_foo', 'tags']",
        "ItemListExpansion has values that are not properties of Item: ['owner']",
    ]


def test_check_skips_resources_without_properties() -> None:
    schemas: dict[str, object] = {"ItemExpansion": {"enum": ["owner"]}}
    assert _messages(schemas) == []


def test_check_follows_alias_schemas() -> None:
    schemas: dict[str, object] = {
        "Item": {"$ref": "#/components/schemas/BaseItem"},
        "BaseItem": {"properties": {"owner": {}}},
        "ItemExpansion": {"enum": ["owner", "tags"]},
    }
    assert _messages(schemas) == [
        "ItemExpansion has values that are not properties of Item: ['tags']"
    ]


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = expansionprops.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
