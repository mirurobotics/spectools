from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.stainlessroutes import stainlessroutes


def test_check_skips_specs_without_config() -> None:
    assert stainlessroutes.check(CheckInput("spec.yaml", _spec())) == []


def test_check_reports_routes_on_one_side() -> None:
    config: dict[object, object] = {
        "resources": {
            "devices": {
                "methods": {
                    "list": "get /devices",
                    "remove": {"endpoint": "delete /devices/{id}"},
                },
            },
        },
    }
    assert _messages(config) == [
        "Route delete /devices/{id} is in Stainless config but not in OpenAPI spec",
        "Route post /devices is in OpenAPI spec but not in Stainless config",
    ]


def test_check_walks_subresources_and_skips() -> None:
    subresources: dict[str, object] = {
        "config": {"methods": {"create": "post /devices"}},
    }
    methods = {
        "list": {"endpoint": "get /devices", "skip": True},
        "purge": {"endpoint": "delete /devices", "skip": True},
    }
    devices = {"methods": methods, "subresources": subresources}
    subresources["self"] = devices
    assert _messages({"resources": {"devices": devices}}) == []


def test_check_ignores_non_route_methods() -> None:
    methods = {
        "list": "get /devices",
        "create": "post /devices",
        "unwrap": {"type": "webhook_unwrap", "endpoint": "post /hooks"},
        "bare": "get",
        "bad": 3,
    }
    assert _messages({"resources": {"devices": {"methods": methods}}}) == []


def _messages(config: dict[object, object]) -> list[str]:
    findings = stainlessroutes.check(CheckInput("spec.yaml", _spec(), config))
    return [finding.message for finding in findings]


def _spec() -> dict[str, object]:
    operations: dict[str, object] = {"get": {}, "post": {}, "head": {}}
    return {"paths": {"/devices": operations}}
