from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Expansion,
    Finding,
    Rule,
    as_mapping,
    enum_strings,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report Expansion enum values that name no property of their resource schema."""
    return [
        Finding(Rule.EXPANSIONPROPS, spec.path, message)
        for expansion in spec.expansions()
        for message in _unknown(spec, expansion)
    ]


def _unknown(spec: CheckInput, expansion: Expansion) -> list[str]:
    name, base = expansion.name, expansion.resource
    properties = _properties(spec, base)
    invalid = sorted(
        value
        for value in enum_strings(expansion.schema)
        if value != TOTAL_COUNT and not _is_property(spec, value, properties)
    )
    if not properties or not invalid:
        return []
    return [f"{name} has values that are not properties of {base}: {invalid}"]


def _properties(spec: CheckInput, name: str) -> set[str]:
    found: set[str] = set()
    seen: set[str] = set()
    pending = [spec.components("schemas").get(name)]
    while pending:
        schema = as_mapping(pending.pop())
        entries = _all_of(schema)
        found.update(_names(schema), *(_names(entry) for entry in entries))
        linked = [
            entry
            for entry in entries
            if "$ref" in entry and str(entry["$ref"]) not in seen
        ]
        seen.update(str(entry["$ref"]) for entry in linked)
        pending.extend(spec.resolve(entry) for entry in linked)
    return found


def _all_of(schema: dict[object, object]) -> list[dict[object, object]]:
    entries = schema.get("allOf")
    if not isinstance(entries, list):
        return []
    return [as_mapping(entry) for entry in entries]


def _names(schema: dict[object, object]) -> set[str]:
    return {str(prop) for prop in as_mapping(schema.get("properties"))}


def _is_property(spec: CheckInput, value: str, properties: set[str]) -> bool:
    if value in properties or any(prop.startswith(f"{value}_") for prop in properties):
        return True
    parts = value.split("_")
    names = (
        "".join(part.capitalize() for part in parts[start:])
        for start in range(len(parts))
    )
    schemas = spec.components("schemas")
    return any(name in schemas for name in names)
