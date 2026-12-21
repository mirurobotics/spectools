from pathlib import Path

from spectools.services.config.config import InvalidInputError, load_yaml, read_config
from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks


def run_lint_repo(root: Path) -> list[Finding]:
    try:
        specs = read_config(root).specs
    except InvalidInputError as error:
        return [invalid_input(error.path, error.message)]
    files = [spec.path for spec in specs]
    stainless = [
        (spec.path, spec.stainless) for spec in specs if spec.stainless is not None
    ]
    return run_lint(files, stainless)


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
        problems.append(invalid_input(spec, message))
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
    return None, [invalid_input(config, message)]


def _load(file: Path) -> tuple[object, list[Finding]]:
    try:
        return load_yaml(file), []
    except InvalidInputError as error:
        return None, [invalid_input(file, error.message)]


def invalid_input(file: Path, message: str) -> Finding:
    return Finding(Rule.INVALIDINPUT, _display_path(file), message)


def _display_path(file: Path) -> str:
    try:
        return file.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return file.as_posix()
