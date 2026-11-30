from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Finding,
    Rule,
    as_mapping,
    enum_strings,
)
from spectools.services.lint.analysis.responseschemas import response_schemas


def check(spec: CheckInput) -> list[Finding]:
    """Report expanded array properties of response schemas without an example."""
    return [
        Finding(
            Rule.ARRAYEXAMPLE,
            spec.path,
            f"{name}.{prop} is an expanded array property reachable from a "
            "successful response but does not define a property-level example; "
            "add example to the property node.",
        )
        for name in response_schemas(spec)
        for prop, node in _expanded_arrays(spec, name)
        if "example" not in node
    ]


def _expanded_arrays(
    spec: CheckInput, name: str
) -> list[tuple[str, dict[object, object]]]:
    schemas = spec.components("schemas")
    properties = _properties(spec, schemas.get(name))
    values = [
        *enum_strings(schemas.get(f"{name}Expansion")),
        *enum_strings(schemas.get(f"{name}ListExpansion")),
    ]
    expanded = dict.fromkeys(value for value in values if value != TOTAL_COUNT)
    return [
        (value, properties[value])
        for value in expanded
        if value in properties and _is_array(spec, properties[value])
    ]


def _properties(spec: CheckInput, schema: object) -> dict[str, dict[object, object]]:
    return {
        str(prop): node
        for part in spec.schema_parts(schema)
        for prop, node in as_mapping(part.get("properties")).items()
        if isinstance(node, dict)
    }


def _is_array(spec: CheckInput, schema: object) -> bool:
    return any(
        part.get("type") == "array" or isinstance(part.get("items"), dict)
        for part in spec.schema_parts(schema)
    )
