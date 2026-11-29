from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    as_mapping,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report request bodies that don't set required: true."""
    bodies = spec.components("requestBodies")
    return [
        Finding(
            Rule.BODYREQUIRED,
            spec.path,
            f"{operation.label()} has a requestBody without required: true.",
        )
        for operation in spec.operations()
        if _is_optional(_resolve(operation.fields.get("requestBody"), bodies))
    ]


def _is_optional(body: object) -> bool:
    if not isinstance(body, dict) or "$ref" in body:
        return False
    return body.get("required") is not True


def _resolve(body: object, bodies: dict[object, object]) -> object:
    ref = as_mapping(body).get("$ref")
    if not isinstance(ref, str):
        return body
    return bodies.get(ref.removeprefix("#/components/requestBodies/"))
