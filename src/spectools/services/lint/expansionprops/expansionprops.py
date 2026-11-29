from typing import Final

from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Finding,
    Rule,
    as_mapping,
    enum_strings,
)

_SCHEMA_REF: Final = "#/components/schemas/"


def check(spec: CheckInput) -> list[Finding]:
    """Report Expansion enum values that name no property of their resource schema."""
    schemas = spec.components("schemas")
    expansions = spec.schemas_with_suffix("Expansion").items()
    return [
        Finding(Rule.EXPANSIONPROPS, spec.path, message)
        for name, schema in expansions
        for message in _unknown(name, schema, schemas)
    ]


def _unknown(name: str, schema: object, schemas: dict[object, object]) -> list[str]:
    suffix = "ListExpansion" if name.endswith("ListExpansion") else "Expansion"
    base = name.removesuffix(suffix)
    properties = _properties(base, schemas)
    invalid = sorted(
        value
        for value in enum_strings(schema)
        if value != TOTAL_COUNT and not _is_property(value, properties, schemas)
    )
    if not properties or not invalid:
        return []
    return [f"{name} has values that are not properties of {base}: {invalid}"]


def _properties(name: str, schemas: dict[object, object]) -> set[str]:
    found: set[str] = set()
    pending = [name]
    seen: set[str] = set()
    while pending:
        current = pending.pop()
        seen.add(current)
        schema = as_mapping(schemas.get(current))
        entries = _all_of(schema)
        found.update(_names(schema), *(_names(entry) for entry in entries))
        pending.extend(ref for ref in _refs(entries) if ref not in seen)
    return found


def _all_of(schema: dict[object, object]) -> list[dict[object, object]]:
    entries = schema.get("allOf")
    if not isinstance(entries, list):
        return []
    return [as_mapping(entry) for entry in entries]


def _names(schema: dict[object, object]) -> set[str]:
    return {str(prop) for prop in as_mapping(schema.get("properties"))}


def _refs(entries: list[dict[object, object]]) -> list[str]:
    refs = [entry.get("$ref") for entry in entries]
    return [
        ref.removeprefix(_SCHEMA_REF)
        for ref in refs
        if isinstance(ref, str) and ref.startswith(_SCHEMA_REF)
    ]


def _is_property(
    value: str, properties: set[str], schemas: dict[object, object]
) -> bool:
    """Accept a property, the start of an ID property, or a schema's name in snake_case.

    So "author" matches property author, "config_schema" matches config_schema_id,
    and "current_release" matches a Release schema.
    """
    if value in properties or any(prop.startswith(f"{value}_") for prop in properties):
        return True
    parts = value.split("_")
    names = (
        "".join(part.capitalize() for part in parts[start:])
        for start in range(len(parts))
    )
    return any(name in schemas for name in names)
