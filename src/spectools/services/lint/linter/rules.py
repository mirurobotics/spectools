from collections.abc import Callable

from spectools.services.lint.linter.analysis.analysis import Finding, Rule
from spectools.services.lint.linter.varnameparity import varnameparity

type Check = Callable[[object, str], list[Finding]]


def run_checks(document: object, path: str) -> list[Finding]:
    """Run every rule's check on one parsed spec."""
    return [
        finding for check in _checks().values() for finding in check(document, path)
    ]


def _checks() -> dict[Rule, Check]:
    return {
        Rule.ENUM_VARNAME_PARITY: varnameparity.check,
    }


def describe_rules() -> str:
    """Return the rule catalog, one rule per line."""
    lines = [f"- {rule}: {text}" for rule, text in _descriptions().items()]
    return "\n".join(["Rules:", *lines])


def _descriptions() -> dict[Rule, str]:
    return {
        Rule.INVALID_INPUT: "Input file is missing or cannot be parsed as YAML.",
        Rule.ENUM_VARNAME_PARITY: (
            "enum and x-enum-varnames must both be arrays, the same length, "
            "with unique non-empty varnames."
        ),
    }
