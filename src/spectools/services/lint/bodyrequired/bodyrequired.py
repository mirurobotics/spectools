from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report request bodies that don't set required: true."""
    return [
        Finding(
            Rule.BODYREQUIRED,
            spec.path,
            f"{operation.label()} has a requestBody without required: true.",
        )
        for operation in spec.operations()
        if _is_optional(operation.fields.get("requestBody"))
    ]


def _is_optional(body: object) -> bool:
    return isinstance(body, dict) and body.get("required") is not True
