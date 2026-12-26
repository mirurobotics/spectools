from pathlib import Path
from typing import Final

import pytest

from spectools.commands.commanderror import CommandError
from spectools.commands.root import run

_CLEAN: Final = "components:\n  schemas:\n    Status:\n      enum: [a]\n"
_UNEQUAL: Final = (
    "components:\n  schemas:\n    Status:\n"
    "      enum: [a, b]\n      x-enum-varnames: [STATUS_A]\n"
)


def test_lint_prints_findings_and_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "spec.yaml"
    spec.write_text(_UNEQUAL, encoding="utf-8")
    with pytest.raises(CommandError) as excinfo:
        run(["lint", str(spec)])
    assert str(excinfo.value) == "1 finding(s)"
    assert "MIRU006_ENUM_VARNAME_PARITY" in capsys.readouterr().out


def test_lint_passes_clean_spec(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "spec.yaml"
    spec.write_text(_CLEAN, encoding="utf-8")
    run(["lint", str(spec)])
    assert capsys.readouterr().out == ""


def test_lint_reads_stainless_pairs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "spec.yaml"
    spec.write_text(_CLEAN, encoding="utf-8")
    config = tmp_path / "cli.yml"
    routes = "resources:\n  items:\n    methods:\n      list: get /a\n"
    config.write_text(routes, encoding="utf-8")
    with pytest.raises(CommandError) as excinfo:
        run(["lint", str(spec), "--stainless", f"{spec}={config}"])
    assert str(excinfo.value) == "1 finding(s)"
    assert "MIRU018_STAINLESS_ROUTE_PARITY" in capsys.readouterr().out


def test_lint_reads_spectools_config_without_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "spec.yaml").write_text(_UNEQUAL, encoding="utf-8")
    config = "specs:\n  - path: spec.yaml\n"
    (tmp_path / "spectools.yaml").write_text(config, encoding="utf-8")
    with pytest.raises(CommandError) as excinfo:
        run(["lint"])
    assert str(excinfo.value) == "1 finding(s)"
    assert "MIRU006_ENUM_VARNAME_PARITY" in capsys.readouterr().out


def test_lint_rejects_stainless_without_files() -> None:
    with pytest.raises(CommandError) as excinfo:
        run(["lint", "--stainless", "spec.yaml=cli.yml"])
    assert str(excinfo.value) == "--stainless needs the spec files it pairs with"


@pytest.mark.parametrize("pair", ["spec.yaml", "=cli.yml", "spec.yaml="])
def test_lint_rejects_malformed_stainless_pair(pair: str) -> None:
    with pytest.raises(SystemExit) as excinfo:
        run(["lint", "spec.yaml", "--stainless", pair])
    assert excinfo.value.code == 2


def test_specs_prints_listed_specs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    config = "specs:\n  - path: b.yaml\n  - path: apis/a.yaml\n"
    (tmp_path / "spectools.yaml").write_text(config, encoding="utf-8")
    run(["specs"])
    assert capsys.readouterr().out == "b.yaml\napis/a.yaml\n"


def test_specs_fails_without_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(CommandError) as excinfo:
        run(["specs"])
    assert str(excinfo.value) == (
        "ERROR MIRU000_INVALID_INPUT spectools.yaml :: File does not exist."
    )


def test_rules_prints_every_rule(capsys: pytest.CaptureFixture[str]) -> None:
    run(["rules"])
    out = capsys.readouterr().out
    assert "MIRU000_INVALID_INPUT" in out
    assert "MIRU006_ENUM_VARNAME_PARITY" in out
