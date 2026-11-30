from dataclasses import dataclass

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Operation,
    as_mapping,
    component_ref,
)


@dataclass(frozen=True)
class QueryParameter:
    """A query parameter and the path operation it is reported against."""

    name: str
    usage: str
    fields: dict[object, object]


def query_parameters(spec: CheckInput) -> list[QueryParameter]:
    """List each operation's query parameters, a component one only at first use."""
    uses = [
        (f"{operation.method.upper()} {operation.route}", item)
        for operation in spec.path_operations()
        for item in _effective(spec, operation)
    ]
    seen: set[str] = set()
    found: list[QueryParameter] = []
    for usage, item in uses:
        if item.component in seen:
            continue
        if item.component is not None:
            seen.add(item.component)
        found.append(QueryParameter(_name(item), usage, item.fields))
    return found


@dataclass(frozen=True)
class _Effective:
    component: str | None
    fields: dict[object, object]


def _effective(spec: CheckInput, operation: Operation) -> list[_Effective]:
    effective: dict[str, _Effective] = {}
    for node in operation.parameters():
        fields = as_mapping(spec.resolve(node))
        if fields.get("in") != "query":
            continue
        item = _Effective(_component(node), fields)
        effective[_key(item)] = item
    return list(effective.values())


def _component(node: object) -> str | None:
    target = component_ref(node)
    if target is None or target[0] != "parameters":
        return None
    return target[1]


def _key(item: _Effective) -> str:
    name = item.fields.get("name")
    if isinstance(name, str) and name:
        return name
    return "<unnamed>" if item.component is None else f"<unnamed:{item.component}>"


def _name(item: _Effective) -> str:
    if item.component is not None:
        return item.component
    name = item.fields.get("name")
    return name if isinstance(name, str) and name else "<unnamed>"
