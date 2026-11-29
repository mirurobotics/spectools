from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    enum_strings,
)

_DIRECTIONS: Final = frozenset(("asc", "desc"))


def check(spec: CheckInput) -> list[Finding]:
    """Report OrderBy fields that lack an :asc or a :desc value."""
    return [
        Finding(Rule.ORDERBYPAIRS, spec.path, message)
        for name, schema in spec.order_by_schemas().items()
        for message in _incomplete(name, schema)
    ]


def _incomplete(name: str, schema: object) -> list[str]:
    directions: dict[str, set[str]] = {}
    for value in enum_strings(schema):
        if ":" in value:
            field, _, direction = value.rpartition(":")
            directions.setdefault(field, set()).add(direction)
    return [
        f"{name} field {field!r} is missing "
        f"direction(s): {sorted(_DIRECTIONS - found)}"
        for field, found in sorted(directions.items())
        if not _DIRECTIONS <= found
    ]
