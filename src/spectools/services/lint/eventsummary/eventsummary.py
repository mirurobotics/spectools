from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    description_text,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report *Event schemas without a non-empty x-summary."""
    return [
        Finding(
            Rule.EVENTSUMMARY,
            spec.path,
            f"Event data schema '{name}' is missing a non-empty x-summary.",
        )
        for name, schema in spec.schemas_with_suffix("Event").items()
        if name != "Event"
        and isinstance(schema, dict)
        and not description_text(schema.get("x-summary"))
    ]
