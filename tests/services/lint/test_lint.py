from pathlib import Path
from typing import Final

import pytest

from spectools.services.lint.analysis.analysis import Finding, Rule
from spectools.services.lint.lint import run_lint, run_lint_config

_SCALAR_VARNAMES: Final = (
    "components:\n  schemas:\n"
    "    Kind:\n      enum: [a]\n      x-enum-varnames: KIND_A\n"
    "    Mode:\n      enum: [b]\n      x-enum-varnames: MODE_B\n"
)
_BOTH_ARRAYS: Final = "enum and x-enum-varnames must both be arrays."
_GLOBS: Final = "specs must be a non-empty list of relative globs."
_PAIRS: Final = "stainless must map each spec to its Stainless config."
_LIST_DEVICES: Final = (
    "paths:\n  /devices:\n    get:\n      description: List devices.\n"
)


@pytest.fixture
def in_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run from a temporary directory, so findings show paths relative to it."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_run_lint_config_lints_listed_specs(in_tmp: Path) -> None:
    (in_tmp / "apis" / "cli").mkdir(parents=True)
    _write(in_tmp / "apis" / "cli" / "spec.yaml", _LIST_DEVICES)
    _write(in_tmp / "apis" / "kinds.yaml", _SCALAR_VARNAMES)
    _write(in_tmp / "cli.yml", "resources: {}\n")
    config = _write(
        in_tmp / "spectools.yaml",
        "specs: [apis/**/*.yaml]\nstainless:\n  apis/cli/spec.yaml: cli.yml\n",
    )
    findings = run_lint_config(config)
    assert [(finding.rule, finding.path) for finding in findings] == [
        (Rule.STAINLESSROUTES, "apis/cli/spec.yaml"),
        (Rule.VARNAMEPARITY, "apis/kinds.yaml"),
    ]


def test_run_lint_config_reports_unmatched_glob(in_tmp: Path) -> None:
    _write(in_tmp / "spec.yaml", _LIST_DEVICES)
    config = _write(in_tmp / "spectools.yaml", "specs: [spec.yaml, v2/*.yaml]\n")
    assert run_lint_config(config) == [
        Finding(Rule.INVALIDINPUT, "spectools.yaml", "No spec matches 'v2/*.yaml'.")
    ]


def test_run_lint_config_reports_invalid_glob(
    in_tmp: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def reject(_base: Path, _pattern: str) -> list[Path]:
        raise ValueError("bad pattern")

    monkeypatch.setattr(Path, "glob", reject)
    config = _write(in_tmp / "spectools.yaml", "specs: [apis/**.yaml]\n")
    message = "Invalid spec glob 'apis/**.yaml': bad pattern"
    assert run_lint_config(config) == [
        Finding(Rule.INVALIDINPUT, "spectools.yaml", message)
    ]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (None, "File does not exist."),
        ("- spec.yaml\n", _GLOBS),
        ("specs: []\n", _GLOBS),
        ("specs: [/abs/spec.yaml]\n", _GLOBS),
        ("specs: [spec.yaml]\nstainless: [cli.yml]\n", _PAIRS),
    ],
)
def test_run_lint_config_rejects_bad_config(
    in_tmp: Path, text: str | None, message: str
) -> None:
    _write(in_tmp / "spec.yaml", _SCALAR_VARNAMES)
    config = in_tmp / "spectools.yaml"
    if text is not None:
        _write(config, text)
    assert run_lint_config(config) == [
        Finding(Rule.INVALIDINPUT, "spectools.yaml", message)
    ]


def test_run_lint_reports_missing_file(in_tmp: Path) -> None:
    findings = run_lint([in_tmp / "missing.yaml"])
    assert findings == [
        Finding(Rule.INVALIDINPUT, "missing.yaml", "File does not exist.")
    ]


def test_run_lint_reports_unparsable_yaml(in_tmp: Path) -> None:
    findings = run_lint([_write(in_tmp / "bad.yaml", "key: [unclosed\n")])
    assert [finding.rule for finding in findings] == [Rule.INVALIDINPUT]
    assert findings[0].message.startswith("Failed to parse YAML: ")


def test_run_lint_accepts_empty_file(in_tmp: Path) -> None:
    assert run_lint([_write(in_tmp / "empty.yaml", "")]) == []


def test_run_lint_dedups_and_sorts(in_tmp: Path) -> None:
    second = _write(in_tmp / "b.yaml", _SCALAR_VARNAMES)
    first = _write(in_tmp / "a.yaml", _SCALAR_VARNAMES)
    findings = run_lint([second, first])
    assert findings == [
        Finding(Rule.VARNAMEPARITY, "a.yaml", _BOTH_ARRAYS),
        Finding(Rule.VARNAMEPARITY, "b.yaml", _BOTH_ARRAYS),
    ]


def test_run_lint_keeps_paths_outside_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(Path(__file__).parent)
    spec = _write(tmp_path / "spec.yaml", _SCALAR_VARNAMES)
    assert {finding.path for finding in run_lint([spec])} == {spec.as_posix()}


def test_run_lint_checks_stainless_config(in_tmp: Path) -> None:
    spec = _write(in_tmp / "spec.yaml", _LIST_DEVICES)
    config = _write(in_tmp / "cli.yml", "resources: {}\n")
    assert run_lint([spec], [(Path("./spec.yaml"), config)]) == [
        Finding(
            Rule.STAINLESSROUTES,
            "spec.yaml",
            "Route get /devices is in OpenAPI spec but not in Stainless config",
        )
    ]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (None, "File does not exist."),
        ("- get /devices\n", "Stainless config must be a mapping."),
    ],
)
def test_run_lint_reports_broken_stainless_config(
    in_tmp: Path, text: str | None, message: str
) -> None:
    spec = _write(in_tmp / "spec.yaml", _SCALAR_VARNAMES + _LIST_DEVICES)
    config = in_tmp / "cli.yml"
    if text is not None:
        _write(config, text)
    findings = run_lint([spec], [(spec, config)])
    assert [(finding.rule, finding.path) for finding in findings] == [
        (Rule.INVALIDINPUT, "cli.yml"),
        (Rule.VARNAMEPARITY, "spec.yaml"),
    ]
    assert findings[0].message == message


def test_run_lint_reports_unmatched_stainless_specs(in_tmp: Path) -> None:
    spec = _write(in_tmp / "spec.yaml", _LIST_DEVICES)
    routes = "resources:\n  devices:\n    methods:\n      purge: delete /devices\n"
    first = _write(in_tmp / "first.yml", routes)
    second = _write(in_tmp / "second.yml", "resources: {}\n")
    pairs = [(spec, first), (Path("spec.yaml"), second), (Path("b.yaml"), first)]
    findings = run_lint([spec], pairs)
    assert findings[:2] == [
        Finding(
            Rule.INVALIDINPUT, "b.yaml", "Has a Stainless config but isn't linted."
        ),
        Finding(Rule.INVALIDINPUT, "spec.yaml", "Has more than one Stainless config."),
    ]
    assert [finding.message for finding in findings[2:]] == [
        "Route delete /devices is in Stainless config but not in OpenAPI spec",
        "Route get /devices is in OpenAPI spec but not in Stainless config",
    ]


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path
