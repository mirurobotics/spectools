from pathlib import Path

import yaml

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks


def run_lint(
    files: list[Path], stainless: dict[Path, Path] | None = None
) -> list[Finding]:
    """Lint each spec file, with its Stainless config if given, and sort findings."""
    configs = {spec.resolve(): config for spec, config in (stainless or {}).items()}
    findings = {
        finding
        for file in files
        for finding in _lint_file(file, configs.get(file.resolve()))
    }
    return sorted(findings, key=Finding.sort_key)


def _lint_file(file: Path, config: Path | None) -> list[Finding]:
    document, problems = _load(file)
    if problems:
        return problems
    stainless: object = None
    if config is not None:
        stainless, problems = _load(config)
    spec = CheckInput(_display_path(file), document, stainless)
    return [*problems, *run_checks(spec)]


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
