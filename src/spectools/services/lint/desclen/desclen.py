from typing import Final

from spectools.services.lint.analysis.analysis import (
    METHODS,
    CheckInput,
    Finding,
    Rule,
)

_MAX_CHARS: Final = 120
_DATA_KEYS: Final = frozenset(("example", "examples", "default", "enum", "const"))
_NAMED_MAPS: Final = frozenset(
    (
        "paths",
        "properties",
        "patternProperties",
        "schemas",
        "parameters",
        "responses",
        "requestBodies",
        "headers",
        "securitySchemes",
        "links",
        "callbacks",
        "content",
        "variables",
        "webhooks",
    )
)


def check(spec: CheckInput) -> list[Finding]:
    """Report descriptions anywhere in the spec longer than 120 characters."""
    messages = _walk(spec.document, (), is_named_map=False, ancestors=frozenset())
    return [Finding(Rule.DESCLEN, spec.path, message) for message in messages]


def _walk(
    node: object,
    pointer: tuple[str, ...],
    *,
    is_named_map: bool,
    ancestors: frozenset[int],
) -> list[str]:
    if not isinstance(node, dict | list) or id(node) in ancestors:
        return []
    inside = ancestors | {id(node)}
    if isinstance(node, list):
        return _walk_list(node, pointer, inside)
    messages = _check_description(node, pointer)
    for key, value in node.items():
        if key in _DATA_KEYS and not is_named_map:
            continue
        messages.extend(
            _walk(
                value,
                (*pointer, str(key)),
                is_named_map=not is_named_map and key in _NAMED_MAPS,
                ancestors=inside,
            )
        )
    return messages


def _walk_list(
    items: list[object], pointer: tuple[str, ...], ancestors: frozenset[int]
) -> list[str]:
    return [
        message
        for index, item in enumerate(items)
        for message in _walk(
            item,
            (*pointer, _segment(index, item)),
            is_named_map=False,
            ancestors=ancestors,
        )
    ]


def _segment(index: int, item: object) -> str:
    name = item.get("name") if isinstance(item, dict) else None
    return name if isinstance(name, str) else str(index)


def _check_description(
    node: dict[object, object], pointer: tuple[str, ...]
) -> list[str]:
    description = node.get("description")
    if not isinstance(description, str):
        return []
    length = len(description.strip())
    if length <= _MAX_CHARS:
        return []
    return [f"{_label(pointer)} description is {length} characters (max {_MAX_CHARS})."]


def _label(pointer: tuple[str, ...]) -> str:
    if len(pointer) == 3 and pointer[0] == "paths" and pointer[2] in METHODS:
        return f"Operation {pointer[2].upper()} {pointer[1]}"
    return "#/" + "/".join(pointer)
