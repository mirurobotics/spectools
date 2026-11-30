import pytest

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Documentable,
    Expansion,
    Finding,
    Operation,
    Rule,
    as_mapping,
    component_ref,
    description_text,
    enum_strings,
    is_sentence,
    named_component,
    schema_component,
)


def test_finding_formats_as_error_line() -> None:
    finding = Finding(Rule.VARNAMEPARITY, "spec.yaml", "Bad.")
    assert str(finding) == "ERROR MIRU006_ENUM_VARNAME_PARITY spec.yaml :: Bad."


def test_finding_sort_key_orders_by_path_rule_message() -> None:
    finding = Finding(Rule.INVALIDINPUT, "spec.yaml", "Bad.")
    assert finding.sort_key() == ("spec.yaml", "MIRU000_INVALID_INPUT", "Bad.")


def test_operation_label_names_method_route_and_id() -> None:
    operation = Operation("/devices", "get", {"operationId": "listDevices"}, [])
    assert operation.label() == "Operation GET /devices (operationId=listDevices)"


def test_operation_label_names_webhook_without_method() -> None:
    operation = Operation("deploy", "post", {}, [], is_webhook=True)
    assert operation.label() == "Webhook deploy (operationId=<unnamed>)"


def test_response_label_names_status_and_operation() -> None:
    operation = Operation("/devices", "get", {"operationId": "listDevices"}, [])
    assert operation.response_label(200) == (
        "Response 200 on GET /devices (operationId=listDevices)"
    )


def test_response_label_names_webhook() -> None:
    operation = Operation(
        "deploy", "post", {"operationId": "deploy"}, [], is_webhook=True
    )
    assert operation.response_label("2XX") == (
        "Response 2XX on webhook deploy (operationId=deploy)"
    )


def test_operation_endpoint_names_method_and_route() -> None:
    assert Operation("/devices", "get", {}, []).endpoint() == "GET /devices"


def test_expansions_split_resource_and_list() -> None:
    schemas: dict[str, object] = {
        "DeviceExpansion": {},
        "DeviceListExpansion": {},
        "Device": {},
    }
    spec = CheckInput("spec.yaml", {"components": {"schemas": schemas}})
    assert spec.expansions() == [
        Expansion("Device", False, {}),
        Expansion("Device", True, {}),
    ]
    assert [item.name for item in spec.expansions()] == [
        "DeviceExpansion",
        "DeviceListExpansion",
    ]


def test_schemas_with_suffix_selects_by_name() -> None:
    schemas: dict[str, object] = {
        "DeviceOrderBy": {"enum": []},
        "Device": {},
        "OrderByName": {},
    }
    spec = CheckInput("spec.yaml", {"components": {"schemas": schemas}})
    assert spec.schemas_with_suffix("OrderBy") == {"DeviceOrderBy": {"enum": []}}


def test_components_returns_section_or_empty_map() -> None:
    spec = CheckInput("spec.yaml", {"components": {"schemas": {"Kind": {}}}})
    assert spec.components("schemas") == {"Kind": {}}
    assert spec.components("parameters") == {}
    assert CheckInput("spec.yaml", "not a mapping").components("schemas") == {}


def test_schema_parts_walks_refs_and_all_of_in_order() -> None:
    base: dict[str, object] = {"properties": {"id": {}}}
    entry = {"$ref": "#/components/schemas/Base"}
    inline: dict[str, object] = {"properties": {"name": {}}}
    device = {"allOf": [entry, inline, "bad"]}
    schemas = {"Base": base, "Device": device}
    spec = CheckInput("spec.yaml", {"components": {"schemas": schemas}})
    assert spec.schema_parts(device) == [device, entry, base, inline]


def test_schema_parts_stops_at_cycles() -> None:
    entry = {"$ref": "#/components/schemas/Loop"}
    loop = {"allOf": [entry]}
    spec = CheckInput("spec.yaml", {"components": {"schemas": {"Loop": loop}}})
    assert spec.schema_parts(loop) == [loop, entry]
    assert spec.schema_parts("bad") == []


@pytest.mark.parametrize(
    ("node", "expected"),
    [
        ({"$ref": "#/components/schemas/Kind"}, {"enum": ["a"]}),
        ({"$ref": "#/components/schemas/Missing"}, None),
        ({"$ref": "other.yaml#/Kind"}, {"$ref": "other.yaml#/Kind"}),
        ({"type": "string"}, {"type": "string"}),
        ("scalar", "scalar"),
    ],
)
def test_resolve_follows_local_component_refs(node: object, expected: object) -> None:
    document = {"components": {"schemas": {"Kind": {"enum": ["a"]}}}}
    spec = CheckInput("spec.yaml", document)
    assert spec.resolve(node) == expected


def test_operations_lists_paths_then_webhooks() -> None:
    document = {
        "paths": {
            "/b": {"get": {"operationId": "b"}},
            "/a": {"post": {}, "get": {}, "parameters": [], "put": "not a mapping"},
            "/c": "not a mapping",
        },
        "webhooks": {"deploy": {"post": {}}},
    }
    operations = CheckInput("spec.yaml", document).operations()
    summary = [(item.route, item.method, item.is_webhook) for item in operations]
    assert summary == [
        ("/a", "get", False),
        ("/a", "post", False),
        ("/b", "get", False),
        ("deploy", "post", True),
    ]


def test_operations_ignore_non_list_shared_parameters() -> None:
    document = {"paths": {"/a": {"parameters": "bad", "get": {}}}}
    [operation] = CheckInput("spec.yaml", document).operations()
    assert operation.shared_parameters == []


def test_operation_parameters_lists_shared_then_own() -> None:
    fields: dict[object, object] = {"parameters": [{"name": "own"}]}
    operation = Operation("/a", "get", fields, [{"name": "shared"}])
    assert operation.parameters() == [{"name": "shared"}, {"name": "own"}]
    assert Operation("/a", "get", {"parameters": "bad"}, []).parameters() == []


def test_operations_is_empty_for_scalar_document() -> None:
    assert CheckInput("spec.yaml", None).operations() == []


def test_path_operations_leaves_out_webhooks() -> None:
    document = {
        "paths": {"/a": {"get": {"operationId": "a"}}},
        "webhooks": {"deploy": {"post": {"operationId": "deploy"}}},
    }
    operations = CheckInput("spec.yaml", document).path_operations()
    assert [item.route for item in operations] == ["/a"]


def test_documentable_lists_operations_and_responses() -> None:
    responses = {
        "200": {"description": "OK."},
        "204": "bad",
        "404": {"$ref": "#/components/responses/NotFound"},
        "410": {"$ref": "./responses.yaml#/Gone"},
        "500": {"$ref": "#/components/responses/Missing"},
    }
    operation = {"operationId": "list", "description": "Lists.", "responses": responses}
    webhook = {"operationId": "built", "responses": {"200": {"description": "Ack."}}}
    document = {
        "paths": {"/devices": {"get": operation}},
        "webhooks": {"built": {"post": webhook}},
        "components": {"responses": {"NotFound": {"description": "Not found."}}},
    }
    assert CheckInput("spec.yaml", document).documentable() == [
        Documentable("Operation GET /devices (operationId=list)", "Lists."),
        Documentable("Webhook built (operationId=built)", ""),
        Documentable("Response 200 on GET /devices (operationId=list)", "OK."),
        Documentable("Response 404 on GET /devices (operationId=list)", "Not found."),
        Documentable("Response 200 on webhook built (operationId=built)", "Ack."),
    ]


def test_documentable_lists_properties_and_parameters() -> None:
    document = {
        "components": {
            "schemas": {
                "Device": {
                    "properties": {"name": {"description": "Name."}, "id": "bad"},
                    "allOf": [{"properties": {"kind": {}}}, "bad"],
                },
                "Ref": {"properties": {"owner": {"$ref": "#/components/schemas/X"}}},
            },
            "parameters": {
                "Limit": {"description": "Max."},
                "Bad": "bad",
                "Alias": {"$ref": "#/components/parameters/Limit"},
            },
        },
    }
    assert CheckInput("spec.yaml", document).documentable() == [
        Documentable("Property Device.name", "Name."),
        Documentable("Property Device.kind", ""),
        Documentable("Component parameter Limit", "Max."),
    ]


@pytest.mark.parametrize(
    ("description", "expected"),
    [(" Text. ", "Text."), ("", ""), (None, ""), (3, "")],
)
def test_description_text_strips_strings_only(
    description: object, expected: str
) -> None:
    assert description_text(description) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [("Text.", True), ("text.", False), ("Text", False), ("", False)],
)
def test_is_sentence_needs_capital_and_period(text: str, expected: bool) -> None:
    assert is_sentence(text) is expected


@pytest.mark.parametrize(
    ("node", "expected"),
    [
        ({"$ref": "#/components/parameters/limit"}, "limit"),
        ({"$ref": "#/components/parameters"}, None),
        ({"$ref": "#/components/schemas/Limit"}, None),
        ({"name": "limit"}, None),
    ],
)
def test_named_component_checks_section_and_name(
    node: object, expected: object
) -> None:
    assert named_component(node, "parameters") == expected


@pytest.mark.parametrize(
    ("schema", "expected"),
    [
        ({"$ref": "#/components/schemas/Kind"}, "Kind"),
        ({"items": {"$ref": "#/components/schemas/Kind"}}, "Kind"),
        ({"$ref": "x.yaml#/K", "items": {"$ref": "#/components/schemas/A"}}, None),
        ({"$ref": "#/components/parameters/Kind"}, None),
        ("bad", None),
    ],
)
def test_schema_component_reads_ref_or_items(schema: object, expected: object) -> None:
    assert schema_component({"schema": schema}) == expected


@pytest.mark.parametrize(
    ("node", "expected"),
    [
        ({"$ref": "#/components/parameters/limit"}, ("parameters", "limit")),
        ({"$ref": "#/components/schemas"}, ("schemas", "")),
        ({"$ref": "other.yaml#/Kind"}, None),
        ({"$ref": 42}, None),
        ("scalar", None),
    ],
)
def test_component_ref_splits_section_and_name(node: object, expected: object) -> None:
    assert component_ref(node) == expected


@pytest.mark.parametrize(
    ("schema", "expected"),
    [({"enum": ["a", 1, "b"]}, ["a", "b"]), ({"enum": "a"}, []), ("bad", [])],
)
def test_enum_strings_keeps_string_values(schema: object, expected: object) -> None:
    assert enum_strings(schema) == expected


def test_as_mapping_returns_mappings_only() -> None:
    assert as_mapping({"a": 1}) == {"a": 1}
    assert as_mapping(["a"]) == {}
