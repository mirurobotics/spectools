import re

from spectools.services.lint.analysis.analysis import (
    ORDER_BY_DIRECTIONS,
    CheckInput,
    Finding,
    Rule,
    enum_strings,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report OrderBy enum values not shaped like field:asc or field:desc."""
    schemas = spec.schemas_with_suffix("OrderBy").items()
    findings = [(name, _invalid(schema)) for name, schema in schemas]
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
    pattern = rf"[a-z_]+:({'|'.join(sorted(ORDER_BY_DIRECTIONS))})"
    values = enum_strings(schema)
    return [value for value in values if not re.fullmatch(pattern, value)]
