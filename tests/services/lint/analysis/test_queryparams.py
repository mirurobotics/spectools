from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.analysis.queryparams import query_parameters


def test_query_parameters_lists_component_once() -> None:
    ref = {"$ref": "#/components/parameters/Limit"}
    paths: dict[str, object] = {
        "/b": {"get": {"parameters": [ref]}},
        "/a": {"parameters": [ref], "get": {}},
    }
    parameters = {"Limit": {"name": "limit", "in": "query"}}
    assert _summary(paths, parameters) == [("Limit", "GET /a")]


def test_query_parameters_repeats_inline_parameters() -> None:
    inline = {"name": "q", "in": "query"}
    paths = {"/a": {"get": {"parameters": [inline]}, "post": {"parameters": [inline]}}}
    assert _summary(paths, {}) == [("q", "GET /a"), ("q", "POST /a")]


def test_query_parameters_lets_operation_override_path() -> None:
    shared = {"name": "q", "in": "query", "example": "shared"}
    own = {"name": "q", "in": "query", "example": "own"}
    paths = {"/a": {"parameters": [shared], "get": {"parameters": [own]}}}
    found = query_parameters(CheckInput("spec.yaml", {"paths": paths}))
    assert [item.fields.get("example") for item in found] == ["own"]


def test_query_parameters_skips_other_locations() -> None:
    nodes = [
        {"name": "id", "in": "path"},
        {"$ref": "#/components/parameters/Missing"},
        "not a mapping",
    ]
    assert _summary({"/a": {"get": {"parameters": nodes}}}, {}) == []


def test_query_parameters_names_unnamed_parameters() -> None:
    nodes = [{"in": "query"}, {"$ref": "#/components/parameters/Bare"}]
    parameters = {"Bare": {"in": "query"}}
    assert _summary({"/a": {"get": {"parameters": nodes}}}, parameters) == [
        ("<unnamed>", "GET /a"),
        ("Bare", "GET /a"),
    ]


def test_query_parameters_skips_webhooks() -> None:
    webhook = {"post": {"parameters": [{"name": "q", "in": "query"}]}}
    assert _summary({}, {}, {"webhooks": {"deployed": webhook}}) == []


def _summary(
    paths: object, parameters: object, extra: dict[str, object] | None = None
) -> list[tuple[str, str]]:
    components = {"parameters": parameters}
    document = {"paths": paths, "components": components, **(extra or {})}
    found = query_parameters(CheckInput("spec.yaml", document))
    return [(item.label, item.usage) for item in found]
