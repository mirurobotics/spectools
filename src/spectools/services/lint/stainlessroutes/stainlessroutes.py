from dataclasses import dataclass
from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    as_mapping,
)

_VERBS: Final = frozenset(("get", "post", "put", "patch", "delete"))


def check(spec: CheckInput) -> list[Finding]:
    """Report routes that only one of the spec and its Stainless config has."""
    if spec.stainless is None:
        return []
    config_routes = _config_routes(spec.stainless)
    routes = {
        f"{operation.method} {operation.route}"
        for operation in spec.path_operations()
        if operation.method in _VERBS
    }
    return [
        *(
            Finding(
                Rule.STAINLESSROUTES,
                spec.path,
                f"Route {route} is in Stainless config but not in OpenAPI spec",
            )
            for route in sorted(config_routes.active - routes)
        ),
        *(
            Finding(
                Rule.STAINLESSROUTES,
                spec.path,
                f"Route {route} is in OpenAPI spec but not in Stainless config",
            )
            for route in sorted(routes - config_routes.active - config_routes.skipped)
        ),
    ]


@dataclass(frozen=True)
class _ConfigRoutes:
    active: set[str]
    skipped: set[str]


def _config_routes(config: dict[object, object]) -> _ConfigRoutes:
    active: set[str] = set()
    skipped: set[str] = set()
    for method in _config_methods(config):
        route = _route(method)
        if route is None:
            continue
        is_skipped = as_mapping(method).get("skip") is True
        (skipped if is_skipped else active).add(route)
    return _ConfigRoutes(active, skipped)


def _config_methods(config: dict[object, object]) -> list[object]:
    methods: list[object] = []
    seen: set[int] = set()
    pending = [config.get("resources")]
    while pending:
        resources = pending.pop()
        if not isinstance(resources, dict) or id(resources) in seen:
            continue
        seen.add(id(resources))
        for resource in resources.values():
            fields = as_mapping(resource)
            methods.extend(as_mapping(fields.get("methods")).values())
            pending.append(fields.get("subresources"))
    return methods


def _route(method: object) -> str | None:
    fields = as_mapping(method)
    if "type" in fields:
        return None
    endpoint = method if isinstance(method, str) else fields.get("endpoint")
    return endpoint if isinstance(endpoint, str) and " " in endpoint else None
