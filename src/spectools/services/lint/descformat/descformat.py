from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    is_sentence,
)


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
        if item.text and not is_sentence(item.text)
    ]
