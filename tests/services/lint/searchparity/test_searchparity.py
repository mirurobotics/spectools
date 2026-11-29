import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.searchparity import searchparity


def test_check_accepts_matching_parameters() -> None:
    schemas: dict[str, object] = {
        "ItemOrderBy": {},
        "ItemSearch": {"enum": ["id", "name"]},
    }
    parameters = {
        "item_order_bys": _order_bys("Item"),
        "item_search_id": {},
        "item_search_name": {},
    }
    assert _messages(schemas, parameters) == []


def test_check_reports_values_without_parameters() -> None:
    schemas: dict[str, object] = {
        "ItemOrderBy": {},
        "ItemSearch": {"enum": ["id", "name"]},
    }
    parameters = {"item_order_bys": _order_bys("Item"), "item_search_id": {}}
    assert _messages(schemas, parameters) == [
        "Search enum values are missing matching *_search_ parameters: "
        "[\"name (schemas: ['ItemSearch'])\"]; parameter prefix: item"
    ]


def test_check_reports_context_without_parameters() -> None:
    schemas: dict[str, object] = {
        "ItemOrderBy": {},
        "ItemSearch": {"enum": ["id", "name"]},
    }
    assert _messages(schemas, {"item_order_bys": _order_bys("Item")}) == [
        "Search enum values are missing matching *_search_ parameters: "
        "[\"id (schemas: ['ItemSearch'])\", \"name (schemas: ['ItemSearch'])\"]; "
        "parameter prefix: item"
    ]


def test_check_prefers_family_context_to_overlap() -> None:
    parameters = {
        "dev_order_bys": _order_bys("Device"),
        "dev_search_id": {},
        "dev_search_name": {},
    }
    assert _messages(_device_schemas(), parameters) == [
        "Search parameters are missing matching *Search enum values: "
        "[\"name (parameters: ['dev_search_name']; used by: ['<unreferenced "
        "component parameter>'])\"]; checked *Search schemas: ['DeviceSearch']; "
        "parameter prefix: dev"
    ]


def test_check_prefers_operation_context_to_overlap() -> None:
    parameters = {
        "sort": _order_bys("Device"),
        "dev_search_id": {},
        "dev_search_name": {},
    }
    refs = [{"$ref": f"#/components/parameters/{name}"} for name in parameters]
    operation = {"operationId": "listDevices", "parameters": refs[1:]}
    paths = {"/devices/{device_id}": {"parameters": refs[:1], "get": operation}}
    webhooks = {"device": {"post": {"parameters": refs}}}
    extra: dict[str, object] = {"paths": paths, "webhooks": webhooks}
    assert _messages(_device_schemas(), parameters, extra) == [
        "Search parameters are missing matching *Search enum values: "
        "[\"name (parameters: ['dev_search_name']; used by: ['resource=devices "
        "endpoint=GET /devices/{device_id} operationId=listDevices'])\"]; checked "
        "*Search schemas: ['DeviceSearch']; parameter prefix: dev"
    ]


def _order_bys(resource: str) -> dict[str, object]:
    ref = f"#/components/schemas/{resource}OrderBy"
    return {"schema": {"items": {"$ref": ref}}}


def _device_schemas() -> dict[str, object]:
    return {
        "DeviceOrderBy": {},
        "DeviceSearch": {"enum": ["id"]},
        "OtherSearch": {"enum": ["id", "name"]},
    }


def test_check_reports_parameters_without_any_schema() -> None:
    assert _messages({}, {"thing_search_x": {}}) == [
        "Search parameters are missing matching *Search enum values: "
        "[\"x (parameters: ['thing_search_x']; used by: ['<unreferenced "
        "component parameter>'])\"]; checked *Search schemas: ['<none>']; "
        "parameter prefix: thing"
    ]


def test_check_ranks_overlap_above_name() -> None:
    schemas = {
        "DeviceSearch": {"enum": ["id"]},
        "ReleaseSearch": {"enum": ["id", "name", "version"]},
    }
    parameters: dict[str, object] = {"dev_search_id": {}, "dev_search_name": {}}
    assert _messages(schemas, parameters) == [
        "Search enum values are missing matching *_search_ parameters: "
        "[\"version (schemas: ['ReleaseSearch'])\"]; parameter prefix: dev"
    ]


def test_check_breaks_overlap_ties_by_name() -> None:
    schemas = {
        "DeviceSearch": {"enum": ["id", "name"]},
        "ReleaseSearch": {"enum": ["id"]},
    }
    assert _messages(schemas, {"dev_search_id": {}}) == [
        "Search enum values are missing matching *_search_ parameters: "
        "[\"name (schemas: ['DeviceSearch'])\"]; parameter prefix: dev"
    ]


def test_check_skips_schemas_that_tie() -> None:
    schemas = {"FooSearch": {"enum": ["id"]}, "BarSearch": {"enum": ["id"]}}
    assert _messages(schemas, {"dev_search_id": {}}) == [
        "Search parameters are missing matching *Search enum values: "
        "[\"id (parameters: ['dev_search_id']; used by: ['<unreferenced "
        "component parameter>'])\"]; checked *Search schemas: ['<none>']; "
        "parameter prefix: dev"
    ]


def test_check_skips_operations_mixing_resources() -> None:
    schemas = {
        "AOrderBy": {},
        "BOrderBy": {},
        "ASearch": {"enum": ["x"]},
        "BSearch": {"enum": ["y"]},
    }
    parameters = {
        "sort_a": {"schema": {"$ref": "#/components/schemas/AOrderBy"}},
        "sort_b": {"schema": {"$ref": "#/components/schemas/BOrderBy"}},
        "a_search_x": {},
        "b_search_y": {},
    }
    refs = [{"$ref": f"#/components/parameters/{name}"} for name in parameters]
    paths = {"/things": {"get": {"parameters": refs}}}
    assert _messages(schemas, parameters, {"paths": paths}) == []


@pytest.mark.parametrize(
    ("name", "ref"),
    [
        ("item_order_bys", {"items": {"$ref": "#/components/schemas/ItemOrderBy"}}),
        (
            "item_list_expansions",
            {"items": {"$ref": "#/components/schemas/ItemListExpansion"}},
        ),
        ("item_expansions", {"$ref": "#/components/schemas/ItemExpansion"}),
    ],
)
def test_check_reads_each_context_family(name: str, ref: object) -> None:
    schemas = {"ItemSearch": {"enum": ["id"]}}
    assert _messages(schemas, {name: {"schema": ref}}) == [
        "Search enum values are missing matching *_search_ parameters: "
        "[\"id (schemas: ['ItemSearch'])\"]; parameter prefix: item"
    ]


def _messages(
    schemas: object, parameters: object, extra: dict[str, object] | None = None
) -> list[str]:
    components = {"schemas": schemas, "parameters": parameters}
    document = {"components": components, **(extra or {})}
    findings = searchparity.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
