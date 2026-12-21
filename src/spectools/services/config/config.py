from dataclasses import dataclass
from pathlib import Path
from typing import Final, Required, TypedDict, TypeGuard

import yaml

_CONFIG: Final = "spectools.yaml"
_TOP_KEYS: Final = frozenset(("specs", "repository"))
_SPEC_KEYS: Final = frozenset(("path", "stainless", "release"))
_RELEASE_KEYS: Final = frozenset(("name", "audience", "versioning"))
_VERSIONINGS: Final = frozenset(("date-train", "semver"))
_BAD_CONFIG: Final = (
    "Must hold specs: a list of entries, each with a relative path, an optional "
    "relative stainless config and an optional release (name, audience and "
    "versioning date-train or semver), and an optional repository owner/name."
)


@dataclass(frozen=True)
class Release:
    name: str
    audience: str
    semver: bool


@dataclass(frozen=True)
class Spec:
    path: Path
    stainless: Path | None
    release: Release | None


@dataclass(frozen=True)
class Config:
    repository: str | None
    specs: list[Spec]


class InvalidInputError(Exception):
    def __init__(self, path: Path, message: str) -> None:
        super().__init__(message)
        self.path = path
        self.message = message


def read_config(root: Path) -> Config:
    config = root / _CONFIG
    document = load_yaml(config)
    if _is_document(document):
        return _new_config(config.parent, document)
    raise InvalidInputError(config, _BAD_CONFIG)


def load_yaml(file: Path) -> object:
    try:
        document = yaml.safe_load(file.read_text(encoding="utf-8"))
    except FileNotFoundError as err:
        raise InvalidInputError(file, "File does not exist.") from err
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        raise InvalidInputError(file, f"Failed to parse YAML: {err}") from err
    return {} if document is None else document


class _ReleaseEntry(TypedDict):
    name: str
    audience: str
    versioning: str


class _SpecEntry(TypedDict, total=False):
    path: Required[str]
    stainless: str
    release: _ReleaseEntry


class _Document(TypedDict, total=False):
    specs: Required[list[_SpecEntry]]
    repository: str


def _is_document(value: object) -> TypeGuard[_Document]:
    return (
        isinstance(value, dict)
        and "specs" in value
        and set(value) <= _TOP_KEYS
        and _is_spec_list(value["specs"])
        and ("repository" not in value or _is_repository(value["repository"]))
    )


def _is_spec_list(value: object) -> bool:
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
        and _is_relative_path(value["path"])
        and ("stainless" not in value or _is_relative_path(value["stainless"]))
        and ("release" not in value or _is_release(value["release"]))
    )


def _is_relative_path(value: object) -> bool:
    return isinstance(value, str) and bool(value) and not Path(value).is_absolute()


def _is_release(value: object) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == _RELEASE_KEYS
        and all(isinstance(field, str) and field for field in value.values())
        and value["versioning"] in _VERSIONINGS
    )


def _is_repository(value: object) -> bool:
    if not isinstance(value, str):
        return False
    owner, _, name = value.partition("/")
    return bool(owner and name) and "/" not in name


def _new_config(base: Path, document: _Document) -> Config:
    specs = [_new_spec(base, entry) for entry in document["specs"]]
    return Config(document.get("repository"), specs)


def _new_spec(base: Path, entry: _SpecEntry) -> Spec:
    stainless = entry.get("stainless")
    release = entry.get("release")
    return Spec(
        base / entry["path"],
        None if stainless is None else base / stainless,
        None if release is None else _new_release(release),
    )


def _new_release(entry: _ReleaseEntry) -> Release:
    return Release(entry["name"], entry["audience"], entry["versioning"] == "semver")
