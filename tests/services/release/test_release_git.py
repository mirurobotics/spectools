import subprocess
from pathlib import Path
from typing import Final
from unittest import mock

import pytest

from spectools.services.release import git as release_git
from spectools.services.release.models import GitCommit

_GIT: Final = "spectools.services.release.git"


def test_commit_dirty_override() -> None:
    with (
        mock.patch(f"{_GIT}.head_commit", return_value="abc123"),
        mock.patch(f"{_GIT}.head_subject", return_value="subject"),
        mock.patch(f"{_GIT}.head_author", return_value="author"),
        mock.patch(f"{_GIT}.head_branch", return_value="main"),
        mock.patch(f"{_GIT}.is_dirty") as mock_is_dirty,
    ):
        commit = release_git.commit(repository="example/apis", dirty=True)

    mock_is_dirty.assert_not_called()
    assert commit == GitCommit(
        repository="example/apis",
        sha="abc123",
        message="subject",
        author="author",
        branch="main",
        dirty=True,
    )


def test_run_error() -> None:
    error = subprocess.CalledProcessError(
        returncode=1,
        cmd=["git", "status"],
        stderr="boom",
    )
    with (
        mock.patch(f"{_GIT}.subprocess.run", side_effect=error),
        pytest.raises(RuntimeError, match="Error running command: git status"),
    ):
        release_git._run("git", "status", cwd=Path("/repo"))


def test_run_trims_stdout() -> None:
    result = subprocess.CompletedProcess(
        args=["git", "rev-parse", "HEAD"],
        returncode=0,
        stdout="abc123\n",
        stderr="",
    )
    with mock.patch(f"{_GIT}.subprocess.run", return_value=result):
        assert release_git._run("git", "rev-parse", "HEAD") == "abc123"


def test_repo_root() -> None:
    with mock.patch(f"{_GIT}._run", return_value="/repo") as mock_run:
        root = release_git.repo_root()
    mock_run.assert_called_once_with("git", "rev-parse", "--show-toplevel")
    assert root == Path("/repo")


def test_latest_tag() -> None:
    with mock.patch(f"{_GIT}._run", return_value="cli/2026-02-23.yukon") as mock_run:
        tag = release_git.latest_tag("cli/")
    mock_run.assert_called_once_with(
        "git",
        "describe",
        "--tags",
        "--match",
        "cli/*",
        "--abbrev=0",
    )
    assert tag == "cli/2026-02-23.yukon"


@pytest.mark.parametrize(
    ("func_name", "args", "expected_call"),
    [
        ("head_commit", (), ("git", "rev-parse", "HEAD")),
        ("head_subject", (), ("git", "log", "-1", "--pretty=%s")),
        ("head_author", (), ("git", "log", "-1", "--pretty=%an")),
        ("head_branch", (), ("git", "rev-parse", "--abbrev-ref", "HEAD")),
        (
            "tag_commit",
            ("cli/2026-02-23.yukon",),
            ("git", "rev-parse", "cli/2026-02-23.yukon^{commit}"),
        ),
    ],
)
def test_git_wrappers_call_run(
    func_name: str,
    args: tuple[str, ...],
    expected_call: tuple[str, ...],
) -> None:
    with mock.patch(f"{_GIT}._run", return_value="value") as mock_run:
        result = getattr(release_git, func_name)(*args)
    mock_run.assert_called_once_with(*expected_call)
    assert result == "value"


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        pytest.param(
            "feat: add tags\nfix: handle null",
            ["feat: add tags", "fix: handle null"],
            id="commits",
        ),
        pytest.param("", [], id="no-commits"),
    ],
)
def test_commit_subjects(stdout: str, expected: list[str]) -> None:
    with mock.patch(f"{_GIT}._run", return_value=stdout) as mock_run:
        subjects = release_git.commit_subjects(
            old_tag="cli/v0.5.1",
            new_tag="cli/v0.6.0",
            path=Path("apis/apps/backend-server/cli/openapi.gen.yaml"),
        )
    mock_run.assert_called_once_with(
        "git",
        "log",
        "--format=%s",
        "cli/v0.5.1..cli/v0.6.0",
        "--",
        "apis/apps/backend-server/cli/openapi.gen.yaml",
    )
    assert subjects == expected


def test_is_dirty() -> None:
    with mock.patch(f"{_GIT}._run", return_value=" M file.yaml"):
        assert release_git.is_dirty() is True

    with mock.patch(f"{_GIT}._run", return_value=""):
        assert release_git.is_dirty() is False


def test_commit_checks_dirty() -> None:
    with (
        mock.patch(f"{_GIT}.head_commit", return_value="abc123"),
        mock.patch(f"{_GIT}.head_subject", return_value="subject"),
        mock.patch(f"{_GIT}.head_author", return_value="author"),
        mock.patch(f"{_GIT}.head_branch", return_value="main"),
        mock.patch(f"{_GIT}.is_dirty", return_value=False) as mock_is_dirty,
    ):
        commit = release_git.commit(repository="example/apis")

    mock_is_dirty.assert_called_once_with()
    assert commit.dirty is False
    assert commit.message == "subject"
