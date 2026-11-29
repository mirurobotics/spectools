import sys

import pytest

from spectools import __main__ as entry


def test_main_runs_command_line_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    argvs: list[list[str]] = []
    monkeypatch.setattr(entry, "run", argvs.append)
    monkeypatch.setattr(sys, "argv", ["spectools", "lint", "a.yaml"])
    entry.main()
    assert argvs == [["lint", "a.yaml"]]
