from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypeGuard

import yaml

_CONFIG: Final = "spectools.yaml"
_SPEC_KEYS: Final = frozenset(("path", "stainless"))
_BAD_CONFIG: Final = (
    "Must hold only specs: a list of entries, each with a relative path "
    "and an optional relative stainless config."
)


@dataclass(frozen=True)
class Spec:
    path: Path
    stainless: Path | None


class InvalidInputError(Exception):
    def __init__(self, path: Path, message: str) -> None:
        super().__init__(message)
        self.path = path
        self.message = message


def read_specs(root: Path) -> list[Spec]:
    config = root / _CONFIG
    document = load_yaml(config)
    specs = _read_specs(document)
    if specs is None:
        raise InvalidInputError(config, _BAD_CONFIG)
    return [_new_spec(config.parent, spec) for spec in specs]


def load_yaml(file: Path) -> object:
    try:
        document = yaml.safe_load(file.read_text(encoding="utf-8"))
    except FileNotFoundError as err:
        raise InvalidInputError(file, "File does not exist.") from err
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        raise InvalidInputError(file, f"Failed to parse YAML: {err}") from err
    return {} if document is None else document


def _read_specs(document: object) -> list[dict[str, str]] | None:
    if not isinstance(document, dict) or set(document) != {"specs"}:
        return None
    specs = document["specs"]
    return specs if _is_spec_list(specs) else None


def _is_spec_list(value: object) -> TypeGuard[list[dict[str, str]]]:
    return (
        isinstance(value, list)
        and bool(value)
        and all(_is_spec_entry(entry) for entry in value)
    )


def _is_spec_entry(value: object) -> bool:
    return (
        isinstance(value, dict)
        and "path" in value
        and set(value) <= _SPEC_KEYS
        and all(_is_relative_path(path) for path in value.values())
    )


def _is_relative_path(value: object) -> bool:
    return isinstance(value, str) and bool(value) and not Path(value).is_absolute()


def _new_spec(base: Path, entry: dict[str, str]) -> Spec:
    stainless = entry.get("stainless")
    return Spec(base / entry["path"], None if stainless is None else base / stainless)
