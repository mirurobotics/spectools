from spectools.services.lint.analysis.analysis import (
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
    """Report used query parameters without an example, unless they are exempt."""
    return [
        Finding(
            Rule.QUERYEXAMPLE,
            spec.path,
            f"Query parameter {parameter.name} used by {parameter.usage} does not "
            "define example or schema.example; add one or set "
            "x-miru-example-exempt: true.",
        )
        for parameter in query_parameters(spec)
        if not _is_exempt(parameter) and not _has_example(parameter)
    ]


def _is_exempt(parameter: QueryParameter) -> bool:
    return parameter.fields.get("x-miru-example-exempt") is True


def _has_example(parameter: QueryParameter) -> bool:
    schema = as_mapping(parameter.fields.get("schema"))
    return "example" in parameter.fields or "example" in schema
