from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule


def check(spec: CheckInput) -> list[Finding]:
    """Report OrderBy schemas without a string type, an enum, and a default in it."""
    return [
        Finding(Rule.ORDERBYDEFAULT, spec.path, message)
        for name, schema in spec.schemas_with_suffix("OrderBy").items()
        for message in _problems(name, schema)
    ]


def _problems(name: str, schema: object) -> list[str]:
    if not isinstance(schema, dict):
        return [f"{name} must be an object schema."]
    problems: list[str] = []
    if schema.get("type") != "string":
        problems.append(f"{name} must set type: string.")
    values = schema.get("enum")
    if not isinstance(values, list) or not values:
        return [*problems, f"{name} must define a non-empty enum."]
    if "default" not in schema:
        return [*problems, f"{name} is missing default."]
    default = schema["default"]
    if default not in values:
        problems.append(f"{name} default {default!r} must be in enum.")
    return problems
