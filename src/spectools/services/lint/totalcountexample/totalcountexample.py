from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Finding,
    Rule,
    as_mapping,
    schema_ref_node,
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
    ref = as_mapping(schema_ref_node(parameter.fields)).get("$ref")
    return (isinstance(name, str) and name.endswith("_list_expansions")) or (
        isinstance(ref, str) and ref.endswith("ListExpansion")
    )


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

