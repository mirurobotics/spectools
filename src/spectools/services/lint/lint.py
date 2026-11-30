from pathlib import Path
from typing import TypeGuard

import yaml

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks


def run_lint_config(config: Path) -> list[Finding]:
    """Lint the APIs a spectools config's Redocly config lists, with Stainless pairs."""
    specs, stainless, problems = _read_config(config)
    if problems:
        return problems
    return run_lint(specs, stainless)


def _read_config(
    config: Path,
) -> tuple[list[Path], list[tuple[Path, Path]], list[Finding]]:
    document, problems = _load(config)
    if problems:
        return [], [], problems
    fields: dict[object, object] = document if isinstance(document, dict) else {}
    redocly, pairs = fields.get("redocly"), fields.get("stainless", {})
    if not _is_relative_path(redocly):
        message = "redocly must be the relative path of a Redocly config."
        return [], [], [_config_problem(config, message)]
    if not _is_path_map(pairs):
        message = "stainless must map each spec to its Stainless config."
        return [], [], [_config_problem(config, message)]
    base = config.parent
    specs, problems = _read_api_roots(base / redocly)
    stainless = [(base / spec, base / path) for spec, path in pairs.items()]
    return specs, stainless, problems


def _is_path_map(value: object) -> TypeGuard[dict[str, str]]:
    return isinstance(value, dict) and all(
        isinstance(spec, str) and isinstance(path, str) for spec, path in value.items()
    )


def _read_api_roots(redocly: Path) -> tuple[list[Path], list[Finding]]:
    document, problems = _load(redocly)
    if problems:
        return [], problems
    roots = _api_roots(document)
    if not _is_path_list(roots):
        message = "apis must give each API a relative root spec."
        return [], [_config_problem(redocly, message)]
    return [redocly.parent / root for root in roots], []


def _api_roots(document: object) -> list[object]:
    apis = document.get("apis") if isinstance(document, dict) else None
    if not isinstance(apis, dict):
        return []
    return [api.get("root") if isinstance(api, dict) else None for api in apis.values()]


def _is_path_list(values: list[object]) -> TypeGuard[list[str]]:
    return bool(values) and all(_is_relative_path(value) for value in values)


def _is_relative_path(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and bool(value) and not Path(value).is_absolute()


def _config_problem(config: Path, message: str) -> Finding:
    return Finding(Rule.INVALIDINPUT, _display_path(config), message)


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
