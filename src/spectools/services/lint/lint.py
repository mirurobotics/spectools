from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypeGuard

import yaml

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks

_CONFIG: Final = "spectools.yaml"
_SPEC_KEYS: Final = frozenset(("path", "stainless"))
_BAD_CONFIG: Final = (
    "Must hold only specs: a list of entries, each with a relative path "
    "and an optional relative stainless config."
)


@dataclass(frozen=True)
class _Spec:
    path: Path
    stainless: Path | None


class InvalidConfigError(Exception):
    def __init__(self, finding: Finding) -> None:
        super().__init__(str(finding))
        self.finding = finding


def list_specs(root: Path) -> list[Path]:
    return [spec.path for spec in _read_config(root)]


def run_lint_repo(root: Path) -> list[Finding]:
    try:
        specs = _read_config(root)
    except InvalidConfigError as error:
        return [error.finding]
    files = [spec.path for spec in specs]
    stainless = [
        (spec.path, spec.stainless) for spec in specs if spec.stainless is not None
    ]
    return run_lint(files, stainless)


def _read_config(root: Path) -> list[_Spec]:
    config = root / _CONFIG
    document, problems = _load(config)
    if problems:
        raise InvalidConfigError(problems[0])
    specs = _read_specs(document)
    if specs is None:
        raise InvalidConfigError(_invalid_input(config, _BAD_CONFIG))
    return [_new_spec(config.parent, spec) for spec in specs]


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


def _new_spec(base: Path, entry: dict[str, str]) -> _Spec:
    stainless = entry.get("stainless")
    return _Spec(base / entry["path"], None if stainless is None else base / stainless)


def run_lint(
    files: list[Path], stainless: list[tuple[Path, Path]] | None = None
) -> list[Finding]:
    """Lint each spec file, with its Stainless config if given, and sort findings."""
    configs, problems = _pair_configs(files, stainless or [])
    findings = {
        *problems,
        *(
            finding
            for file in files
            for finding in _lint_file(file, configs.get(file.resolve()))
        ),
    }
    return sorted(findings, key=Finding.sort_key)


def _pair_configs(
    files: list[Path], stainless: list[tuple[Path, Path]]
) -> tuple[dict[Path, Path], list[Finding]]:
    linted = {file.resolve() for file in files}
    configs: dict[Path, Path] = {}
    problems: list[Finding] = []
    for spec, config in stainless:
        key = spec.resolve()
        if key not in linted:
            message = "Has a Stainless config but isn't linted."
        elif key in configs:
            message = "Has more than one Stainless config."
        else:
            configs[key] = config
            continue
        problems.append(_invalid_input(spec, message))
    return configs, problems


def _lint_file(file: Path, config: Path | None) -> list[Finding]:
    document, problems = _load(file)
    if problems:
        return problems
    stainless: dict[object, object] | None = None
    if config is not None:
        stainless, problems = _load_config(config)
    spec = CheckInput(_display_path(file), document, stainless)
    return [*problems, *run_checks(spec)]


def _load_config(config: Path) -> tuple[dict[object, object] | None, list[Finding]]:
    stainless, problems = _load(config)
    if problems:
        return None, problems
    if isinstance(stainless, dict):
        return stainless, []
    message = "Stainless config must be a mapping."
    return None, [_invalid_input(config, message)]


def _load(file: Path) -> tuple[object, list[Finding]]:
    try:
        document = yaml.safe_load(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, [_invalid_input(file, "File does not exist.")]
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        message = f"Failed to parse YAML: {err}"
        return None, [_invalid_input(file, message)]
    return ({} if document is None else document), []


def _invalid_input(file: Path, message: str) -> Finding:
    return Finding(Rule.INVALIDINPUT, _display_path(file), message)


def _display_path(file: Path) -> str:
    try:
        return file.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return file.as_posix()
