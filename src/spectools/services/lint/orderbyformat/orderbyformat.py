import re
from typing import Final

from spectools.services.lint.analysis.analysis import (
    ORDER_BY_DIRECTIONS,
    CheckInput,
    Finding,
    Rule,
    enum_strings,
)

_VALUE_PATTERN: Final = rf"[a-z_]+:({'|'.join(sorted(ORDER_BY_DIRECTIONS))})"


def check(spec: CheckInput) -> list[Finding]:
    """Report OrderBy enum values not shaped like field:asc or field:desc."""
    findings = [
        (name, _invalid(schema)) for name, schema in spec.order_by_schemas().items()
    ]
    return [
        Finding(
            Rule.ORDERBYFORMAT,
            spec.path,
            f"{name} has invalid enum values (expected field:asc|desc): {invalid}",
        )
        for name, invalid in findings
        if invalid
    ]


def _invalid(schema: object) -> list[str]:
    values = enum_strings(schema)
    return [value for value in values if not re.fullmatch(_VALUE_PATTERN, value)]
