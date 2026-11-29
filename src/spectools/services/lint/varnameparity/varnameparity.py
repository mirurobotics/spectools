from collections.abc import Iterator

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report enums whose x-enum-varnames don't line up with their values."""
    return [
        Finding(Rule.VARNAMEPARITY, spec.path, message)
        for node in _walk_mappings(spec.document)
        if "enum" in node and "x-enum-varnames" in node
        for message in _problems(node["enum"], node["x-enum-varnames"])
    ]


def _walk_mappings(node: object) -> Iterator[dict[object, object]]:
    pending = [node]
    seen: set[int] = set()
    while pending:
        current = pending.pop()
        if not isinstance(current, dict | list) or id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, dict):
            yield current
            pending.extend(current.values())
        else:
            pending.extend(current)


def _problems(values: object, varnames: object) -> list[str]:
    if not isinstance(values, list) or not isinstance(varnames, list):
        return ["enum and x-enum-varnames must both be arrays."]
    problems: list[str] = []
    if len(values) != len(varnames):
        problems.append("enum and x-enum-varnames must have equal length.")
    names = [name for name in varnames if isinstance(name, str)]
    if len(names) != len(set(names)):
        problems.append("x-enum-varnames values must be unique.")
    if any(not isinstance(name, str) or not name.strip() for name in varnames):
        problems.append("x-enum-varnames must only contain non-empty strings.")
    return problems
