from pathlib import Path

import yaml

from spectools.services.lint.linter.analysis.analysis import Finding, Rule
from spectools.services.lint.linter.rules import run_checks


def run_lint(files: list[Path]) -> list[Finding]:
    """Lint each spec file and return its distinct findings, sorted."""
    findings = {finding for file in files for finding in _lint_file(file)}
    return sorted(findings, key=Finding.sort_key)


def _lint_file(file: Path) -> list[Finding]:
    path = _display_path(file)
    try:
        document = yaml.safe_load(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [Finding(Rule.INVALID_INPUT, path, "File does not exist.")]
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        return [Finding(Rule.INVALID_INPUT, path, f"Failed to parse YAML: {err}")]
    return run_checks({} if document is None else document, path)


def _display_path(file: Path) -> str:
    try:
        return file.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return file.as_posix()
