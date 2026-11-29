from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report path operations without x-scopes, once any path operation has it."""
    operations = [item for item in spec.operations() if not item.is_webhook]
    if not any("x-scopes" in operation.fields for operation in operations):
        return []
    return [
        Finding(
            Rule.SCOPESREQUIRED,
            spec.path,
            f"{operation.label()} is missing the x-scopes extension.",
        )
        for operation in operations
        if "x-scopes" not in operation.fields
    ]
