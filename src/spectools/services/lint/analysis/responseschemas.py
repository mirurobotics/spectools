from spectools.services.lint.analysis.analysis import (
    CheckInput,
    as_mapping,
    component_ref,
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
        target = component_ref(node)
        if target is not None and target[0] == "schemas":
            found.add(target[1])
    return sorted(found)
