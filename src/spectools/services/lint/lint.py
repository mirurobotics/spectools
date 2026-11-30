from pathlib import Path
from typing import Final, TypeGuard

import yaml

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks

_REDOCLY_CONFIG: Final = ".redocly.yaml"
_SPECTOOLS_CONFIG: Final = "spectools.yaml"


def run_lint_repo(root: Path) -> list[Finding]:
    """Lint the APIs the repo's Redocly config lists, with its Stainless pairs."""
    apis, problems = _read_apis(root / _REDOCLY_CONFIG)
    if problems:
        return problems
    stainless, problems = _read_stainless(root / _SPECTOOLS_CONFIG, apis)
    if problems:
        return problems
    return run_lint(list(apis.values()), stainless)


def _read_apis(redocly: Path) -> tuple[dict[str, Path], list[Finding]]:
    document, problems = _load(redocly)
    if problems:
        return {}, problems
    roots = _api_roots(document)
    if not roots or not _is_path_map(roots):
        message = "apis must give each API a relative root spec."
        return {}, [_config_problem(redocly, message)]
    return {name: redocly.parent / root for name, root in roots.items()}, []


def _api_roots(document: object) -> dict[object, object]:
    apis = document.get("apis") if isinstance(document, dict) else None
    if not isinstance(apis, dict):
        return {}
    return {
        name: api.get("root") if isinstance(api, dict) else None
        for name, api in apis.items()
    }


def _read_stainless(
    config: Path, apis: dict[str, Path]
) -> tuple[list[tuple[Path, Path]], list[Finding]]:
    if not config.exists():
        return [], []
    document, problems = _load(config)
    if problems:
        return [], problems
    if not isinstance(document, dict) or not set(document) <= {"stainless"}:
        return [], [_config_problem(config, "Only a stainless key is supported.")]
    pairs = document.get("stainless")
    if pairs is None:
        pairs = {}
    if not _is_path_map(pairs):
        message = "stainless must map each API to its Stainless config."
        return [], [_config_problem(config, message)]
    unknown = sorted(set(pairs) - set(apis))
    if unknown:
        names = ", ".join(repr(name) for name in unknown)
        message = f"stainless names APIs the Redocly config doesn't list: {names}."
        return [], [_config_problem(config, message)]
    base = config.parent
    return [(apis[name], base / path) for name, path in pairs.items()], []


def _config_problem(config: Path, message: str) -> Finding:
    return Finding(Rule.INVALIDINPUT, _display_path(config), message)


def _is_path_map(value: object) -> TypeGuard[dict[str, str]]:
    return isinstance(value, dict) and all(
        isinstance(name, str) and _is_relative_path(path)
        for name, path in value.items()
    )


def _is_relative_path(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and bool(value) and not Path(value).is_absolute()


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
        problems.append(Finding(Rule.INVALIDINPUT, _display_path(spec), message))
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
    return None, [Finding(Rule.INVALIDINPUT, _display_path(config), message)]


def _load(file: Path) -> tuple[object, list[Finding]]:
    path = _display_path(file)
    try:
        document = yaml.safe_load(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, [Finding(Rule.INVALIDINPUT, path, "File does not exist.")]
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        message = f"Failed to parse YAML: {err}"
        return None, [Finding(Rule.INVALIDINPUT, path, message)]
    return ({} if document is None else document), []


def _display_path(file: Path) -> str:
    try:
        return file.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return file.as_posix()
