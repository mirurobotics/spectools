from pathlib import Path

import yaml

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks


def run_lint(files: list[Path]) -> list[Finding]:
    """Lint each spec file and return its distinct findings, sorted."""
    findings = {finding for file in files for finding in _lint_file(file)}
    return sorted(findings, key=Finding.sort_key)


def _lint_file(file: Path) -> list[Finding]:
    path = _display_path(file)
    try:
        document = yaml.safe_load(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [Finding(Rule.INVALIDINPUT, path, "File does not exist.")]
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as err:
        return [Finding(Rule.INVALIDINPUT, path, f"Failed to parse YAML: {err}")]
    return run_checks(CheckInput(path, {} if document is None else document))


def _display_path(file: Path) -> str:
    try:
        return file.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return file.as_posix()
