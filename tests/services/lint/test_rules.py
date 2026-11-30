from spectools.services.lint.analysis.analysis import CheckInput, Rule
from spectools.services.lint.rules import describe_rules, run_checks


def test_run_checks_runs_every_rule() -> None:
    stainless: dict[object, object] = {
        "resources": {
            "items": {"methods": {"list": "get /missing"}},
            "events": {"models": {"gone": "#/components/schemas/GoneEvent"}},
        },
    }
    findings = run_checks(CheckInput("spec.yaml", _breaks_every_rule(), stainless))
    assert {finding.rule for finding in findings} == set(Rule) - {Rule.INVALIDINPUT}


def _breaks_every_rule() -> dict[str, object]:
    return {
        "paths": {
            "/devices": {
                "post": {
                    "summary": "Create a device",
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Device"},
                            },
                        },
                    },
                },
            },
            "/items": {
                "get": {
                    "x-scopes": ["items:read"],
                    "parameters": [
                        {"name": "q", "in": "query"},
                        {
                            "name": "item_list_expansions",
                            "in": "query",
                            "example": "total_count",
                        },
                    ],
                    "responses": {"200": {"$ref": "#/components/schemas/Item"}},
                },
            },
        },
        "components": {
            "schemas": {
                "Kind": {"enum": ["a"], "x-enum-varnames": "KIND_A"},
                "Mode": {"x-enum-varnames": ["MODE_A", "MODE_B", "OTHER"]},
                "Device": {"description": "x" * 121},
                "SortOrderBy": {"type": "integer", "enum": ["name:asc", "Bad"]},
                "Item": {"properties": {"id": {}, "tags": {"type": "array"}}},
                "ItemListExpansion": {"enum": ["owner", "tags"]},
                "DeviceEvent": {},
            },
            "parameters": {
                "Limit": {"description": "lowercase."},
                "item_search_tag": {"description": "Tag."},
                "MiruVersion": {"description": "Version."},
            },
        },
    }


def test_describe_rules_lists_every_rule() -> None:
    lines = describe_rules().split("\n")
    assert lines[0] == "Rules:"
    assert [line.split(":")[0] for line in lines[1:]] == [f"- {rule}" for rule in Rule]
