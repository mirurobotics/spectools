from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Operation,
    Rule,
    as_mapping,
    component_ref,
)

_SUFFIXES: Final = ("Request", "Event")


def check(spec: CheckInput) -> list[Finding]:
    """Report JSON request body schemas whose names lack an approved suffix."""
    named = [(item, _body_schema(spec, item)) for item in spec.path_operations()]
    return [
        Finding(
            Rule.REQUESTSUFFIX,
            spec.path,
            f"{operation.label()} references requestBody schema '{name}' which does "
            f"not end with an approved suffix ({', '.join(_SUFFIXES)}).",
        )
        for operation, name in named
        if name is not None and not name.endswith(_SUFFIXES)
    ]


def _body_schema(spec: CheckInput, operation: Operation) -> str | None:
    body = as_mapping(spec.resolve(operation.fields.get("requestBody")))
    media = as_mapping(as_mapping(body.get("content")).get("application/json"))
    target = component_ref(media.get("schema"))
    return target[1] if target is not None and target[0] == "schemas" else None
