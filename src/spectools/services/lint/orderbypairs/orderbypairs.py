from spectools.services.lint.analysis.analysis import (
    ORDER_BY_DIRECTIONS,
    CheckInput,
    Finding,
    Rule,
    enum_strings,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report OrderBy fields that lack an :asc or a :desc value."""
    return [
        Finding(Rule.ORDERBYPAIRS, spec.path, message)
        for name, schema in spec.schemas_with_suffix("OrderBy").items()
        for message in _incomplete(name, schema)
    ]


def _incomplete(name: str, schema: object) -> list[str]:
    directions: dict[str, set[str]] = {}
    for value in enum_strings(schema):
        if ":" in value:
            field, _, direction = value.rpartition(":")
            directions.setdefault(field, set()).add(direction)
    return [
        f"{name} field {field!r} is missing direction(s): {missing}"
        for field, found in sorted(directions.items())
        if (missing := sorted(ORDER_BY_DIRECTIONS - found))
    ]
