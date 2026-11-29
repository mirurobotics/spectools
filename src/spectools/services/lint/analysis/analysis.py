from dataclasses import dataclass
from enum import StrEnum


class Rule(StrEnum):
    """A spec lint rule ID."""

    INVALIDINPUT = "MIRU000_INVALID_INPUT"
    VARNAMEPARITY = "MIRU006_ENUM_VARNAME_PARITY"


@dataclass(frozen=True)
class Finding:
    """A single lint violation in one spec file."""

    rule: Rule
    path: str
    message: str

    def __str__(self) -> str:
        return f"ERROR {self.rule} {self.path} :: {self.message}"

    def sort_key(self) -> tuple[str, str, str]:
        """Order findings by file, then rule, then message."""
        return (self.path, self.rule, self.message)


@dataclass(frozen=True)
class CheckInput:
    """One parsed spec for the rule checks."""

    path: str
    document: object
