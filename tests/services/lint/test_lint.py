from pathlib import Path
from typing import Final

import pytest

from spectools.services.lint.analysis.analysis import Finding, Rule
from spectools.services.lint.lint import StainlessPair, run_lint, run_lint_repo

_SCALAR_VARNAMES: Final = (
    "components:\n  schemas:\n"
    "    Kind:\n      enum: [a]\n      x-enum-varnames: KIND_A\n"
    "    Mode:\n      enum: [b]\n      x-enum-varnames: MODE_B\n"
)
_BOTH_ARRAYS: Final = "enum and x-enum-varnames must both be arrays."
_BAD_CONFIG: Final = (
    "Must hold specs: a list of entries, each with a relative path, an optional "
    "relative stainless config and an optional release (a name and an audience "
    "listed in audiences, the name by default); optional audiences mapping each "
    "to date-train or semver; and an optional repository owner/name. Release "
    "names must be unique, and names and audiences may hold only letters, digits, "
    "'.', '_' and '-'."
)
_LIST_DEVICES: Final = (
    "paths:\n  /devices:\n    get:\n      description: List devices.\n"
)


@pytest.fixture
def in_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run from a temporary directory, so findings show paths relative to it."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_run_lint_repo_lints_listed_specs(in_tmp: Path) -> None:
    repo = in_tmp / "repo"
    (repo / "apis" / "cli").mkdir(parents=True)
    _write(repo / "apis" / "cli" / "spec.yaml", _LIST_DEVICES)
    _write(repo / "apis" / "kinds.yaml", _SCALAR_VARNAMES)
    _write(repo / "cli.yml", "resources: {}\n")
    _write(
        repo / "spectools.yaml",
        "specs:\n  - path: apis/kinds.yaml\n"
        "  - path: apis/cli/spec.yaml\n    stainless: cli.yml\n",
    )
    findings = run_lint_repo(repo)
    assert [(finding.rule, finding.path) for finding in findings] == [
        (Rule.STAINLESSROUTES, "repo/apis/cli/spec.yaml"),
        (Rule.VARNAMEPARITY, "repo/apis/kinds.yaml"),
    ]


def test_run_lint_repo_reports_missing_config(in_tmp: Path) -> None:
    assert run_lint_repo(in_tmp) == [
        Finding(Rule.INVALIDINPUT, "spectools.yaml", "File does not exist.")
    ]


def test_run_lint_repo_reports_unparsable_config(in_tmp: Path) -> None:
    _write(in_tmp / "spectools.yaml", "specs: [unclosed\n")
    findings = run_lint_repo(in_tmp)
    assert [(finding.rule, finding.path) for finding in findings] == [
        (Rule.INVALIDINPUT, "spectools.yaml")
    ]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "- path: spec.yaml\n",
        "spec:\n  - path: spec.yaml\n",
        "specs:\n  - path: spec.yaml\nextra: 1\n",
        "specs: []\n",
        "specs:\n  main: spec.yaml\n",
        "specs:\n  - spec.yaml\n",
        "specs:\n  - stainless: cli.yml\n",
        "specs:\n  - path: /abs/spec.yaml\n",
        "specs:\n  - path: ''\n",
        "specs:\n  - path: spec.yaml\n    stainless: 3\n",
        "specs:\n  - path: spec.yaml\n    stainless: /abs/cli.yml\n",
        "specs:\n  - path: spec.yaml\n    stainless: ''\n",
        "specs:\n  - path: spec.yaml\n    root: spec.yaml\n",
    ],
)
def test_run_lint_repo_rejects_bad_config(in_tmp: Path, text: str) -> None:
    _write(in_tmp / "spectools.yaml", text)
    assert run_lint_repo(in_tmp) == [
        Finding(Rule.INVALIDINPUT, "spectools.yaml", _BAD_CONFIG)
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


def test_run_lint_sorts_by_path_then_rule(in_tmp: Path) -> None:
    spec = _write(in_tmp / "a.yaml", _SCALAR_VARNAMES + _LIST_DEVICES)
    config = _write(in_tmp / "cli.yml", "resources: {}\n")
    findings = run_lint([in_tmp / "missing.yaml", spec], [StainlessPair(spec, config)])
    assert [(finding.rule, finding.path) for finding in findings] == [
        (Rule.VARNAMEPARITY, "a.yaml"),
        (Rule.STAINLESSROUTES, "a.yaml"),
        (Rule.INVALIDINPUT, "missing.yaml"),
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
    assert run_lint([spec], [StainlessPair(Path("./spec.yaml"), config)]) == [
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
    findings = run_lint([spec], [StainlessPair(spec, config)])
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
    pairs = [
        StainlessPair(spec, first),
        StainlessPair(Path("spec.yaml"), second),
        StainlessPair(Path("b.yaml"), first),
    ]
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
