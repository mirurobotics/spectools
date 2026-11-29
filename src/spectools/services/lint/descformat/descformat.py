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
        if _is_misformatted(item.text)
    ]


def _is_misformatted(text: str) -> bool:
    return bool(text) and (not text[0].isupper() or not text.endswith("."))
