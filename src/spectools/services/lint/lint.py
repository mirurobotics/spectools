from dataclasses import dataclass
from pathlib import Path

from spectools.services.config.config import InvalidInputError, load_yaml, read_config
from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.rules import run_checks


@dataclass(frozen=True)
class StainlessPair:
    spec: Path
    config: Path


def run_lint_repo(root: Path) -> list[Finding]:
    try:
        specs = read_config(root).specs
    except InvalidInputError as error:
        return [invalid_input(error.path, error.message)]
    files = [spec.path for spec in specs]
    stainless = [
        StainlessPair(spec.path, spec.stainless)
        for spec in specs
        if spec.stainless is not None
    ]
    return run_lint(files, stainless)


def run_lint(
    files: list[Path], stainless: list[StainlessPair] | None = None
) -> list[Finding]:
    """Lint each spec file, with its Stainless config if given, and sort findings."""
    pairing = _pair_configs(files, stainless or [])
    findings = {
        *pairing.problems,
        *(
            finding
            for file in files
            for finding in _lint_file(file, pairing.configs.get(file.resolve()))
        ),
    }
    return sorted(
        findings, key=lambda finding: (finding.path, finding.rule, finding.message)
    )


@dataclass(frozen=True)
class _Pairing:
    configs: dict[Path, Path]
    problems: list[Finding]


def _pair_configs(files: list[Path], stainless: list[StainlessPair]) -> _Pairing:
    linted = {file.resolve() for file in files}
    configs: dict[Path, Path] = {}
    problems: list[Finding] = []
    for pair in stainless:
        key = pair.spec.resolve()
        if key not in linted:
            message = "Has a Stainless config but isn't linted."
        elif key in configs:
            message = "Has more than one Stainless config."
        else:
            configs[key] = pair.config
            continue
        problems.append(invalid_input(pair.spec, message))
    return _Pairing(configs, problems)


def _lint_file(file: Path, config: Path | None) -> list[Finding]:
    try:
        document = load_yaml(file)
    except InvalidInputError as error:
        return [invalid_input(error.path, error.message)]
    stainless: dict[object, object] | None = None
    problems: list[Finding] = []
    if config is not None:
        try:
            stainless = _load_config(config)
        except InvalidInputError as error:
            problems.append(invalid_input(error.path, error.message))
    spec = CheckInput(_display_path(file), document, stainless)
    return [*problems, *run_checks(spec)]


def _load_config(config: Path) -> dict[object, object]:
    stainless = load_yaml(config)
    if isinstance(stainless, dict):
        return stainless
    raise InvalidInputError(config, "Stainless config must be a mapping.")


def invalid_input(file: Path, message: str) -> Finding:
    return Finding(Rule.INVALIDINPUT, _display_path(file), message)


def _display_path(file: Path) -> str:
    try:
        return file.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return file.as_posix()
