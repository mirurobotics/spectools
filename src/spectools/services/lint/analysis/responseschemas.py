from spectools.services.lint.analysis.analysis import (
    CheckInput,
    as_mapping,
    named_component,
)


def response_schemas(spec: CheckInput) -> list[str]:
    """Return the component schemas that successful path responses reach, sorted."""
    pending: list[object] = [
        response
        for operation in spec.path_operations()
        for status, response in as_mapping(operation.fields.get("responses")).items()
        if str(status).startswith("2")
    ]
    found: set[str] = set()
    seen: set[int] = set()
    while pending:
        node = pending.pop()
        if not isinstance(node, dict | list) or id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, list):
            pending.extend(node)
            continue
        pending.extend([*node.values(), spec.resolve(node)])
        name = named_component(node, "schemas")
        if name is not None:
            found.add(name)
    return sorted(found)
