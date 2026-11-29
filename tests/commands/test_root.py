import pytest

from spectools.commands.root import run


def test_run_dispatches_to_rules(capsys: pytest.CaptureFixture[str]) -> None:
    run(["rules"])
    assert capsys.readouterr().out.startswith("Rules:\n")


@pytest.mark.parametrize("argv", [[], ["unknown"], ["lint"]])
def test_run_rejects_bad_arguments(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        run(argv)
    assert excinfo.value.code == 2
