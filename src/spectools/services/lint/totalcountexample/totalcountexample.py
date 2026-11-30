from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Finding,
    Rule,
    as_mapping,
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
            f"List expansion query parameter {parameter.name} used by "
            f"{parameter.usage} uses total_count in its example; use a relationship "
            "field example instead, or set x-miru-example-exempt: true if total_count "
            "is the only supported list expansion value.",
        )
        for parameter in query_parameters(spec)
        if _is_list_expansion(parameter) and _has_total_count(_example(parameter))
    ]


def _is_list_expansion(parameter: QueryParameter) -> bool:
    schema = as_mapping(parameter.fields.get("schema"))
    refs = [schema.get("$ref"), as_mapping(schema.get("items")).get("$ref")]
    return parameter.name.endswith("_list_expansions") or any(
        isinstance(ref, str) and ref.endswith("ListExpansion") for ref in refs
    )


def _has_total_count(example: object) -> bool:
    if isinstance(example, list):
        return any(_has_total_count(item) for item in example)
    if isinstance(example, dict):
        return any(_has_total_count(value) for value in example.values())
    return example == TOTAL_COUNT


def _example(parameter: QueryParameter) -> object:
    if "example" in parameter.fields:
        return parameter.fields["example"]
    return as_mapping(parameter.fields.get("schema")).get("example")
