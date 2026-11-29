from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Operation,
    Rule,
)

_MAX_WORDS: Final = 2


def check(spec: CheckInput) -> list[Finding]:
    """Report operation summaries longer than two words."""
    messages = [_check_operation(operation) for operation in spec.operations()]
    return [
        Finding(Rule.SUMMARYLEN, spec.path, message)
        for message in messages
        if message is not None
    ]


def _check_operation(operation: Operation) -> str | None:
    summary = operation.fields.get("summary")
    if not isinstance(summary, str):
        return None
    words = len(summary.split())
    if words <= _MAX_WORDS:
        return None
    return (
        f"{operation.label()} summary is {words} words "
        f'(max {_MAX_WORDS}): "{summary}"'
    )
