from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report path operation request bodies that don't set required: true."""
    return [
        Finding(
            Rule.BODYREQUIRED,
            spec.path,
            f"{operation.label()} has a requestBody without required: true.",
        )
        for operation in spec.path_operations()
        if _is_optional(spec.resolve(operation.fields.get("requestBody")))
    ]


def _is_optional(body: object) -> bool:
    if not isinstance(body, dict) or "$ref" in body:
        return False
    return body.get("required") is not True
