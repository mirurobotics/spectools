import os
from collections import Counter

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    as_mapping,
)


def check(spec: CheckInput) -> list[Finding]:
    """Report schemas whose x-enum-varnames stray from their shared prefix."""
    schemas = spec.components("schemas")
    messages = [_check_schema(str(name), schema) for name, schema in schemas.items()]
    return [
        Finding(Rule.VARNAMEPREFIX, spec.path, message)
        for message in messages
        if message is not None
    ]


def _check_schema(name: str, schema: object) -> str | None:
    names = _varnames(schema)
    if len(names) < 2 or "_" in os.path.commonprefix(names):
        return None
    counts = Counter(_prefix(item) for item in names if "_" in item)
    if not counts or counts.most_common(1)[0][1] < 2:
        return None
    dominant = counts.most_common(1)[0][0]
    outliers = sorted(item for item in names if not item.startswith(dominant))
    return (
        f"{name} x-enum-varnames should all start with {dominant!r} "
        f"but found outliers: {outliers}"
    )


def _varnames(schema: object) -> list[str]:
    varnames = as_mapping(schema).get("x-enum-varnames")
    if not isinstance(varnames, list):
        return []
    return [item for item in varnames if isinstance(item, str) and item]


def _prefix(name: str) -> str:
    return name[: name.rfind("_") + 1]
