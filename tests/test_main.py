import runpy
import sys
from pathlib import Path

import pytest

from spectools import __main__ as entry
from spectools.commands.commanderror import CommandError


def test_main_runs_command_line_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    argvs: list[list[str]] = []
    monkeypatch.setattr(entry, "run", argvs.append)
    monkeypatch.setattr(sys, "argv", ["spectools", "lint", "a.yaml"])
    assert entry.main() == 0
    assert argvs == [["lint", "a.yaml"]]


def test_main_returns_one_on_command_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(_argv: list[str]) -> None:
        raise CommandError("bad tag")

    monkeypatch.setattr(entry, "run", fail)
    assert entry.main() == 1
    assert capsys.readouterr().err == "bad tag\n"


def test_main_runs_as_script(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["spectools", "--help"])
    with pytest.raises(SystemExit) as raised:
        runpy.run_path(entry.__file__, run_name="__main__")
    assert raised.value.code == 0


def test_main_exits_one_on_failure_as_script(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["spectools", "specs"])
    with pytest.raises(SystemExit) as raised:
        runpy.run_path(entry.__file__, run_name="__main__")
    assert raised.value.code == 1
