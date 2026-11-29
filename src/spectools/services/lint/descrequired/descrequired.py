from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report documentable elements without a non-empty description."""
    return [
        Finding(Rule.DESCREQUIRED, spec.path, f"{item.label} is missing a description.")
        for item in spec.documentable()
        if not _has_text(item.description)
    ]


def _has_text(description: object) -> bool:
    return isinstance(description, str) and bool(description.strip())
