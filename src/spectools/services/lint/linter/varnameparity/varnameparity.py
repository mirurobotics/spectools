from spectools.services.lint.linter.analysis.analysis import (
    Finding,
    Rule,
    walk_mappings,
)


def check(document: object, path: str) -> list[Finding]:
    """Report enums whose x-enum-varnames don't line up with their values."""
    return [
        Finding(Rule.ENUM_VARNAME_PARITY, path, message)
        for node in walk_mappings(document)
        if "enum" in node and "x-enum-varnames" in node
        for message in _problems(node["enum"], node["x-enum-varnames"])
    ]


def _problems(values: object, varnames: object) -> list[str]:
    if not isinstance(values, list) or not isinstance(varnames, list):
        return ["enum and x-enum-varnames must both be arrays."]
    problems: list[str] = []
    if len(values) != len(varnames):
        problems.append("enum and x-enum-varnames must have equal length.")
    if len(varnames) != len(set(varnames)):
        problems.append("x-enum-varnames values must be unique.")
    if any(not isinstance(name, str) or not name.strip() for name in varnames):
        problems.append("x-enum-varnames must only contain non-empty strings.")
    return problems
