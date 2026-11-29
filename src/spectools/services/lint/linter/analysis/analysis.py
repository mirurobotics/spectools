from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum


class Rule(StrEnum):
    """A spec lint rule ID."""

    INVALID_INPUT = "MIRU000_INVALID_INPUT"
    ENUM_VARNAME_PARITY = "MIRU006_ENUM_VARNAME_PARITY"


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


def walk_mappings(node: object) -> Iterator[dict[object, object]]:
    """Yield every mapping in a parsed YAML document."""
    pending = [node]
    while pending:
        current = pending.pop()
        if isinstance(current, dict):
            yield current
            pending.extend(current.values())
        elif isinstance(current, list):
            pending.extend(current)
