from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Finding,
    Rule,
    enum_strings,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report Expansion and ListExpansion enums that differ apart from total_count."""
    lists = _values(spec, "ListExpansion")
    singles = {
        base: values
        for base, values in _values(spec, "Expansion").items()
        if not base.endswith("List")
    }
    return [
        Finding(Rule.EXPANSIONPARITY, spec.path, message)
        for base in sorted(singles.keys() | lists.keys())
        for message in _mismatches(base, singles.get(base), lists.get(base))
    ]


def _values(spec: CheckInput, suffix: str) -> dict[str, set[str]]:
    schemas = spec.schemas_with_suffix(suffix).items()
    return {
        name.removesuffix(suffix): set(enum_strings(schema)) for name, schema in schemas
    }


def _mismatches(
    base: str, single: set[str] | None, listed: set[str] | None
) -> list[str]:
    if listed is None:
        return []
    others = listed - {TOTAL_COUNT}
    if single is None:
        if not others:
            return []
        return [
            f"{base}ListExpansion has non-total_count values but "
            f"{base}Expansion is missing: {sorted(others)}"
        ]
    messages: list[str] = []
    if missing := sorted(single - others):
        messages.append(
            f"{base}ListExpansion is missing values from {base}Expansion: {missing}"
        )
    if extra := sorted(others - single):
        messages.append(
            f"{base}Expansion is missing values present in {base}ListExpansion "
            f"(excluding total_count): {extra}"
        )
    return messages
