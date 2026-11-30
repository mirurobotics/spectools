from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.analysis.responseschemas import response_schemas


def check(spec: CheckInput) -> list[Finding]:
    """Report object schemas that successful responses reach without an example."""
    schemas = spec.components("schemas")
    return [
        Finding(
            Rule.OBJECTEXAMPLE,
            spec.path,
            f"{name} resolves to an object schema but does not define a top-level "
            "example; add example or set x-miru-example-exempt: true.",
        )
        for name in response_schemas(spec)
        if _needs_example(spec, name, schemas.get(name))
    ]


def _needs_example(spec: CheckInput, name: str, schema: object) -> bool:
    return (
        isinstance(schema, dict)
        and "example" not in schema
        and not _is_exempt(name, schema)
        and _is_object(spec, schema)
    )


def _is_exempt(name: str, schema: dict[object, object]) -> bool:
    return (
        name.startswith("Base")
        or name.endswith(("Request", "List"))
        or schema.get("x-miru-example-exempt") is True
    )


def _is_object(spec: CheckInput, schema: object) -> bool:
    return any(
        part.get("type") == "object" or isinstance(part.get("properties"), dict)
        for part in spec.schema_parts(schema)
    )
