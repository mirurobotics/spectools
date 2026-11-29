from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.searchparity import searchparity


def test_check_accepts_matching_parameters() -> None:
    schemas: dict[str, object] = {
        "ItemOrderBy": {},
        "ItemSearch": {"enum": ["id", "name"]},
    }
    parameters = {
        "item_order_bys": _order_bys(),
        "item_search_id": {},
        "item_search_name": {},
    }
    assert _messages(schemas, parameters) == []


def test_check_reports_values_without_parameters() -> None:
    schemas: dict[str, object] = {
        "ItemOrderBy": {},
        "ItemSearch": {"enum": ["id", "name"]},
    }
    parameters = {"item_order_bys": _order_bys(), "item_search_id": {}}
    assert _messages(schemas, parameters) == [
        "Search enum values are missing matching *_search_ parameters: "
        "[\"name (schemas: ['ItemSearch'])\"]; parameter prefix: item"
    ]


def test_check_reports_parameters_without_values() -> None:
    schemas: dict[str, object] = {"ItemOrderBy": {}, "ItemSearch": {"enum": ["id"]}}
    parameters = {"sort": _order_bys(), "item_search_id": {}, "item_search_tag": {}}
    refs = [{"$ref": f"#/components/parameters/{name}"} for name in parameters]
    operation = {"operationId": "listItems", "parameters": refs}
    paths = {"/items/{item_id}": {"get": operation}}
    assert _messages(schemas, parameters, paths) == [
        "Search parameters are missing matching *Search enum values: "
        "[\"tag (parameters: ['item_search_tag']; used by: ['resource=items "
        "endpoint=GET /items/{item_id} operationId=listItems'])\"]; checked "
        "*Search schemas: ['ItemSearch']; parameter prefix: item"
    ]


def _order_bys() -> dict[str, object]:
    return {"schema": {"items": {"$ref": "#/components/schemas/ItemOrderBy"}}}


def test_check_reports_parameters_without_any_schema() -> None:
    assert _messages({}, {"thing_search_x": {}}) == [
        "Search parameters are missing matching *Search enum values: "
        "[\"x (parameters: ['thing_search_x']; used by: ['<unreferenced "
        "component parameter>'])\"]; checked *Search schemas: ['<none>']; "
        "parameter prefix: thing"
    ]


def test_check_infers_schema_by_overlap_then_name() -> None:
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


def _messages(schemas: object, parameters: object, paths: object = None) -> list[str]:
    components = {"schemas": schemas, "parameters": parameters}
    document = {"components": components, "paths": paths}
    findings = searchparity.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]

