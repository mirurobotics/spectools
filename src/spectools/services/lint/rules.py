from collections.abc import Callable

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.varnameparity import varnameparity

type Check = Callable[[CheckInput], list[Finding]]


def run_checks(spec: CheckInput) -> list[Finding]:
    """Run every rule's check on one parsed spec."""
    return [finding for check in _checks().values() for finding in check(spec)]


def _checks() -> dict[Rule, Check]:
    return {
        Rule.VARNAMEPARITY: varnameparity.check,
    }


def describe_rules() -> str:
    """Return the rule catalog, one rule per line."""
    lines = [f"- {rule}: {text}" for rule, text in _descriptions().items()]
    return "\n".join(["Rules:", *lines])


def _descriptions() -> dict[Rule, str]:
    return {
        Rule.INVALIDINPUT: "Input file is missing or cannot be parsed as YAML.",
        Rule.VARNAMEPARITY: (
            "enum and x-enum-varnames must both be arrays, the same length, "
            "with unique non-empty varnames."
        ),
    }
