from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    as_mapping,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report *Event schemas and Stainless event models that don't match."""
    if spec.stainless is None:
        return []
    events = as_mapping(spec.stainless.get("resources")).get("events")
    if not isinstance(events, dict):
        return []
    refs = as_mapping(events.get("models")).values()
    names = [ref.rsplit("/", 1)[-1] for ref in refs if isinstance(ref, str)]
    models = {name for name in names if _is_event(name)}
    schemas = {name for name in spec.schemas_with_suffix("Event") if _is_event(name)}
    return [
        *(
            Finding(
                Rule.STAINLESSEVENTS,
                spec.path,
                f"Event model '{name}' is in Stainless config but not in OpenAPI spec",
            )
            for name in sorted(models - schemas)
        ),
        *(
            Finding(
                Rule.STAINLESSEVENTS,
                spec.path,
                f"Event schema '{name}' is in OpenAPI spec but not in Stainless config",
            )
            for name in sorted(schemas - models)
        ),
    ]


def _is_event(name: str) -> bool:
    return name.endswith("Event") and name != "Event"
