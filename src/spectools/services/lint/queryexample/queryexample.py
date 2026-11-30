from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.analysis.queryparams import query_parameters


def check(spec: CheckInput) -> list[Finding]:
    """Report used query parameters without an example, unless they are exempt."""
    return [
        Finding(
            Rule.QUERYEXAMPLE,
            spec.path,
            f"Query parameter {parameter.label} used by {parameter.usage} does not "
            "define example or schema.example; add one or set "
            "x-miru-example-exempt: true.",
        )
        for parameter in query_parameters(spec)
        if not parameter.is_exempt() and not parameter.has_example()
    ]
