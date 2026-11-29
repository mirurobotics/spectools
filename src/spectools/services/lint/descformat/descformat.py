from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report descriptions that aren't a capitalized sentence ending in a period."""
    return [
        Finding(
            Rule.DESCFORMAT,
            spec.path,
            f"{item.label} description must start with a capital letter "
            "and end with a period.",
        )
        for item in spec.documentable()
        if _is_misformatted(item.description)
    ]


def _is_misformatted(description: object) -> bool:
    if not isinstance(description, str) or not description.strip():
        return False
    text = description.strip()
    return not text[0].isupper() or not text.endswith(".")
