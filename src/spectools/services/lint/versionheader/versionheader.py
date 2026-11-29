from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Operation,
    Rule,
    as_mapping,
)

_HEADER: Final = "Miru-Version"


def check(spec: CheckInput) -> list[Finding]:
    """Report path operations without the Miru-Version header, if the spec has one."""
    if "MiruVersion" not in spec.components("parameters"):
        return []
    return [
        Finding(
            Rule.VERSIONHEADER,
            spec.path,
            f"{operation.label()} is missing the Miru-Version header parameter.",
        )
        for operation in spec.operations()
        if not operation.is_webhook and not _has_header(spec, operation)
    ]


def _has_header(spec: CheckInput, operation: Operation) -> bool:
    return any(
        as_mapping(spec.resolve(parameter)).get("name") == _HEADER
        for parameter in operation.parameters()
    )
