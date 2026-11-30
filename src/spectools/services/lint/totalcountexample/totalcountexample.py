from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Finding,
    Rule,
    schema_component,
)
from spectools.services.lint.analysis.queryparams import (
    QueryParameter,
    query_parameters,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report list expansion query parameters whose example uses total_count."""
    return [
        Finding(
            Rule.TOTALCOUNTEXAMPLE,
            spec.path,
            f"List expansion query parameter {parameter.label} used by "
            f"{parameter.usage} uses total_count in its example; use a relationship "
            "field example instead, or set x-miru-example-exempt: true if total_count "
            "is the only supported list expansion value.",
        )
        for parameter in query_parameters(spec)
        if _is_list_expansion(parameter) and _has_total_count(parameter.example())
    ]


def _is_list_expansion(parameter: QueryParameter) -> bool:
    name = parameter.fields.get("name")
    if isinstance(name, str) and name.endswith("_list_expansions"):
        return True
    return (schema_component(parameter.fields) or "").endswith("ListExpansion")


def _has_total_count(example: object) -> bool:
    seen: set[int] = set()
    stack = [example]
    while stack:
        node = stack.pop()
        if node == TOTAL_COUNT:
            return True
        if not isinstance(node, dict | list) or id(node) in seen:
            continue
        seen.add(id(node))
        stack.extend(node.values() if isinstance(node, dict) else node)
    return False
