from pathlib import Path
from typing import Final

import pytest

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
    with pytest.raises(SystemExit) as excinfo:
        run(["lint", str(spec)])
    assert excinfo.value.code == "1 finding(s)"
    assert "MIRU006_ENUM_VARNAME_PARITY" in capsys.readouterr().out


def test_lint_passes_clean_spec(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = tmp_path / "spec.yaml"
    spec.write_text(_CLEAN, encoding="utf-8")
    run(["lint", str(spec)])
    assert capsys.readouterr().out == ""


def test_rules_prints_every_rule(capsys: pytest.CaptureFixture[str]) -> None:
    run(["rules"])
    out = capsys.readouterr().out
    assert "MIRU000_INVALID_INPUT" in out
    assert "MIRU006_ENUM_VARNAME_PARITY" in out
