from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Operation,
    Rule,
    description_text,
    is_sentence,
)

_REQUIRED_KEYS: Final = frozenset(("slug", "required"))
_ALLOWED_KEYS: Final = frozenset(("slug", "required", "condition"))


def check(spec: CheckInput) -> list[Finding]:
    """Report path operation x-scopes entries that break the entry format."""
    return [
        Finding(Rule.SCOPESFORMAT, spec.path, message)
        for operation in spec.path_operations()
        for message in _operation_messages(operation)
    ]


def _operation_messages(operation: Operation) -> list[str]:
    scopes = operation.fields.get("x-scopes")
    if not isinstance(scopes, list):
        return []
    return [
        f"{operation.label()} x-scopes[{index}]{message}"
        for index, entry in enumerate(scopes)
        for message in _entry_messages(entry)
    ]


def _entry_messages(entry: object) -> list[str]:
    if not isinstance(entry, dict):
        kind = type(entry).__name__
        return [f" must be a struct with 'slug' and 'required', got {kind}."]
    keys = {str(key) for key in entry}
    problems = [
        f"{label} keys: {sorted(names)}"
        for label, names in (
            ("missing", _REQUIRED_KEYS - keys),
            ("extra", keys - _ALLOWED_KEYS),
        )
        if names
    ]
    if problems:
        return [f" {', '.join(problems)}."]
    slug = [] if isinstance(entry["slug"], str) else [".slug must be a string."]
    return [*slug, *_required_messages(entry)]


def _required_messages(entry: dict[object, object]) -> list[str]:
    required = entry["required"]
    if not isinstance(required, bool):
        return [".required must be a boolean."]
    if required and "condition" in entry:
        return [" must not have 'condition' when required is true."]
    if required:
        return []
    condition = description_text(entry.get("condition"))
    if not condition:
        return [" requires a non-empty 'condition' when required is false."]
    if is_sentence(condition):
        return []
    return [".condition must start with a capital letter and end with a period."]
