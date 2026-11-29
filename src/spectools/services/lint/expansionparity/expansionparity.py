from spectools.services.lint.analysis.analysis import (
    TOTAL_COUNT,
    CheckInput,
    Expansion,
    Finding,
    Rule,
    enum_strings,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report Expansion and ListExpansion enums that differ apart from total_count."""
    expansions = spec.expansions()
    singles = _values(expansions, is_list=False)
    lists = _values(expansions, is_list=True)
    return [
        Finding(Rule.EXPANSIONPARITY, spec.path, message)
        for base in sorted(singles.keys() | lists.keys())
        for message in _mismatches(base, singles.get(base), lists.get(base))
    ]


def _values(expansions: list[Expansion], *, is_list: bool) -> dict[str, set[str]]:
    return {
        item.resource: set(enum_strings(item.schema))
        for item in expansions
        if item.is_list == is_list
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
