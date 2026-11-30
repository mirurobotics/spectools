from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.analysis.responseschemas import response_schemas


def test_response_schemas_skips_webhooks() -> None:
    ok = {"responses": {"200": {"$ref": "#/components/schemas/A"}}}
    document = {"webhooks": {"deployed": {"post": ok}}}
    assert response_schemas(CheckInput("spec.yaml", document)) == []


def test_response_schemas_follows_component_refs() -> None:
    content = {"application/json": {"schema": {"$ref": "#/components/schemas/A"}}}
    components = {
        "responses": {"Ok": {"content": content}},
        "schemas": {"A": {"properties": {"b": {"$ref": "#/components/schemas/B"}}}},
    }
    responses = {"200": {"$ref": "#/components/responses/Ok"}}
    assert _names(responses, components) == ["A", "B"]


def test_response_schemas_reads_success_codes_only() -> None:
    responses = {
        200: {"$ref": "#/components/schemas/A"},
        "201": {"$ref": "#/components/schemas/B"},
        "404": {"$ref": "#/components/schemas/C"},
    }
    assert _names(responses, {}) == ["A", "B"]


def test_response_schemas_stops_at_cycles() -> None:
    cycle: list[object] = []
    cycle.append(cycle)
    schema = {"properties": {"a": {"$ref": "#/components/schemas/A"}}}
    responses = {"200": {"$ref": "#/components/schemas/A", "x": cycle}}
    assert _names(responses, {"schemas": {"A": schema}}) == ["A"]


def _names(responses: object, components: object) -> list[str]:
    paths = {"/a": {"get": {"responses": responses}}}
    document = {"paths": paths, "components": components}
    return response_schemas(CheckInput("spec.yaml", document))
