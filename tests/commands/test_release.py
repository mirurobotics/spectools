from pathlib import Path
from typing import Final
from unittest import mock

import pytest

from spectools.commands.root import run

_RELEASE: Final = "spectools.commands.release"


def test_release_build_forwards_snapshot() -> None:
    with mock.patch(f"{_RELEASE}.build.run") as mock_run:
        run(["release", "build", "--snapshot"])
    mock_run.assert_called_once_with(snapshot=True)


def test_release_publish_forwards_args() -> None:
    with mock.patch(f"{_RELEASE}.publish.run") as mock_run:
        run(["release", "publish", "--tag", "cli/v0.1.0", "--spec", "cli.yaml"])
    mock_run.assert_called_once_with(tag="cli/v0.1.0", spec=Path("cli.yaml"))


def test_release_build_exits_on_error() -> None:
    error = RuntimeError("boom")
    with (
        mock.patch(f"{_RELEASE}.build.run", side_effect=error),
        pytest.raises(SystemExit) as excinfo,
    ):
        run(["release", "build"])
    assert excinfo.value.code == "Error: boom"


def test_release_publish_exits_on_error() -> None:
    error = ValueError("bad tag")
    with (
        mock.patch(f"{_RELEASE}.publish.run", side_effect=error),
        pytest.raises(SystemExit) as excinfo,
    ):
        run(["release", "publish", "--tag", "cli/x", "--spec", "cli.yaml"])
    assert excinfo.value.code == "Error: bad tag"


def test_release_requires_action() -> None:
    with pytest.raises(SystemExit) as excinfo:
        run(["release"])
    assert excinfo.value.code == 2
