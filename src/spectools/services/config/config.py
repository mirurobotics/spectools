import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Required, TypedDict, TypeGuard

import yaml

_CONFIG: Final = "spectools.yaml"
_TOP_KEYS: Final = frozenset(("specs", "repository", "audiences"))
_SPEC_KEYS: Final = frozenset(("path", "stainless", "release"))
_RELEASE_KEYS: Final = frozenset(("name", "audience"))
_VERSIONINGS: Final = frozenset(("date-train", "semver"))
_NAME_PATTERN: Final = r"[A-Za-z0-9][A-Za-z0-9._-]*"
_BAD_CONFIG: Final = (
    "Must hold specs: a list of entries, each with a relative path, an optional "
    "relative stainless config and an optional release (a name and an audience "
    "listed in audiences, the name by default); optional audiences mapping each "
    "to date-train or semver; and an optional repository owner/name. Release "
    "names must be unique, and names and audiences may hold only letters, digits, "
    "'.', '_' and '-'."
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


class _ReleaseEntry(TypedDict, total=False):
    name: Required[str]
    audience: str


class _SpecEntry(TypedDict, total=False):
    path: Required[str]
    stainless: str
    release: _ReleaseEntry


class _Document(TypedDict, total=False):
    specs: Required[list[_SpecEntry]]
    repository: str
    audiences: dict[str, str]


def _is_document(value: object) -> TypeGuard[_Document]:
    if not (isinstance(value, dict) and "specs" in value and set(value) <= _TOP_KEYS):
        return False
    audiences = value.get("audiences", {})
    return (
        _is_audiences(audiences)
        and _is_spec_list(value["specs"], audiences)
        and _has_unique_releases(value["specs"])
        and ("repository" not in value or _is_repository(value["repository"]))
    )


def _is_audiences(value: object) -> TypeGuard[dict[str, str]]:
    return isinstance(value, dict) and all(
        _is_name(audience) and versioning in _VERSIONINGS
        for audience, versioning in value.items()
    )


def _is_name(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(_NAME_PATTERN, value) is not None


def _is_spec_list(value: object, audiences: dict[str, str]) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(_is_spec_entry(entry, audiences) for entry in value)
    )


def _is_spec_entry(value: object, audiences: dict[str, str]) -> bool:
    return (
        isinstance(value, dict)
        and "path" in value
        and set(value) <= _SPEC_KEYS
        and _is_relative_path(value["path"])
        and ("stainless" not in value or _is_relative_path(value["stainless"]))
        and ("release" not in value or _is_release(value["release"], audiences))
    )


def _is_relative_path(value: object) -> bool:
    return isinstance(value, str) and bool(value) and not Path(value).is_absolute()


def _is_release(value: object, audiences: dict[str, str]) -> bool:
    return (
        isinstance(value, dict)
        and "name" in value
        and set(value) <= _RELEASE_KEYS
        and all(_is_name(field) for field in value.values())
        and value.get("audience", value["name"]) in audiences
    )


def _has_unique_releases(specs: list[_SpecEntry]) -> bool:
    names = [spec["release"]["name"] for spec in specs if "release" in spec]
    return len(names) == len(set(names))


def _is_repository(value: object) -> bool:
    if not isinstance(value, str):
        return False
    owner, _, name = value.partition("/")
    return bool(owner and name) and "/" not in name


def _new_config(base: Path, document: _Document) -> Config:
    audiences = document.get("audiences", {})
    specs = [_new_spec(base, entry, audiences) for entry in document["specs"]]
    return Config(document.get("repository"), specs)


def _new_spec(base: Path, entry: _SpecEntry, audiences: dict[str, str]) -> Spec:
    stainless = entry.get("stainless")
    release = entry.get("release")
    return Spec(
        base / entry["path"],
        None if stainless is None else base / stainless,
        None if release is None else _new_release(release, audiences),
    )


def _new_release(entry: _ReleaseEntry, audiences: dict[str, str]) -> Release:
    audience = entry.get("audience", entry["name"])
    return Release(entry["name"], audience, audiences[audience] == "semver")
