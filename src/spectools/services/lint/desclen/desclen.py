from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Rule,
    as_mapping,
)

type _Pointer = tuple[str, ...]
type _Frame = tuple[object, _Pointer, bool]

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
    found = _long_descriptions(spec.document)
    operations: set[_Pointer] = {
        ("paths", item.route, item.method)
        for item in spec.operations()
        if not item.is_webhook
    }
    return [
        Finding(
            Rule.DESCLEN,
            spec.path,
            f"{_label(pointer, operations)} description is {length} characters"
            f" (max {_MAX_CHARS}).",
        )
        for pointer, length in found
    ]


def _long_descriptions(document: object) -> list[tuple[_Pointer, int]]:
    found: list[tuple[_Pointer, int]] = []
    seen: set[int] = set()
    stack: list[_Frame] = [(document, (), False)]
    while stack:
        node, pointer, is_named_map = stack.pop()
        if not isinstance(node, dict | list) or id(node) in seen:
            continue
        seen.add(id(node))
        found.extend(_check_description(node, pointer))
        stack.extend(reversed(_children(node, pointer, is_named_map=is_named_map)))
    return found


def _check_description(node: object, pointer: _Pointer) -> list[tuple[_Pointer, int]]:
    description = as_mapping(node).get("description")
    if not isinstance(description, str):
        return []
    length = len(description.strip())
    return [(pointer, length)] if length > _MAX_CHARS else []


def _children(node: object, pointer: _Pointer, *, is_named_map: bool) -> list[_Frame]:
    if isinstance(node, list):
        return [
            (item, (*pointer, _segment(index, item)), False)
            for index, item in enumerate(node)
        ]
    return [
        (value, (*pointer, str(key)), not is_named_map and key in _NAMED_MAPS)
        for key, value in as_mapping(node).items()
        if is_named_map or key not in _DATA_KEYS
    ]


def _segment(index: int, item: object) -> str:
    name = as_mapping(item).get("name")
    return name if isinstance(name, str) else str(index)


def _label(pointer: _Pointer, operations: set[_Pointer]) -> str:
    if pointer in operations:
        return f"Operation {pointer[2].upper()} {pointer[1]}"
    return "#/" + "/".join(pointer)
