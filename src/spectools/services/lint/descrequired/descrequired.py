from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report documentable elements without a non-empty description."""
    return [
        Finding(Rule.DESCREQUIRED, spec.path, f"{item.label} is missing a description.")
        for item in spec.documentable()
        if not item.text
    ]

