from __future__ import annotations

from contextlib import AbstractContextManager, ExitStack
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Final
from unittest import mock

import pytest
import yaml

from spectools.services.release import build as release_build
from spectools.services.release.models import (
    BuildInfo,
    GitCommit,
    ReleaseMetadata,
    ReleaseTarget,
)
from spectools.services.release.project import Project

_BUILD: Final = "spectools.services.release.build"


@pytest.fixture
def target() -> ReleaseTarget:
    return ReleaseTarget(
        name="cli",
        audience="cli",
        src=Path("apis/apps/backend-server/cli/openapi.gen.yaml"),
        stainless=Path("tools/stainless/cli.yml"),
        semver=False,
    )


def test_run_dirty_errors() -> None:
    with (
        mock.patch(f"{_BUILD}.git.is_dirty", return_value=True),
        pytest.raises(ValueError, match="dirty"),
    ):
        release_build.run(snapshot=False)


def test_run_clean() -> None:
    repo_root = Path("/repo")
    project = Project("example/apis", ())
    with (
        mock.patch(f"{_BUILD}.git.is_dirty", return_value=False),
        mock.patch(f"{_BUILD}.git.repo_root", return_value=repo_root),
        mock.patch(f"{_BUILD}.load_project", return_value=project) as mock_load,
        mock.patch(f"{_BUILD}.build_backend") as mock_build_backend,
    ):
        release_build.run(snapshot=False)

    mock_load.assert_called_once_with(repo_root)
    mock_build_backend.assert_called_once_with(repo_root, project, False)


def test_run_snapshot_skips_dirty() -> None:
    repo_root = Path("/repo")
    project = Project("example/apis", ())
    with (
        mock.patch(f"{_BUILD}.git.is_dirty") as mock_is_dirty,
        mock.patch(f"{_BUILD}.git.repo_root", return_value=repo_root),
        mock.patch(f"{_BUILD}.load_project", return_value=project),
        mock.patch(f"{_BUILD}.build_backend") as mock_build_backend,
    ):
        release_build.run(snapshot=True)

    mock_is_dirty.assert_not_called()
    mock_build_backend.assert_called_once_with(repo_root, project, True)


def test_target_mismatch_skips(
    target: ReleaseTarget,
) -> None:
    with (
        _patch_git(tag="cli/2026-02-23.yukon", tag_sha="old-sha"),
        _patch_parsed_tag("2026-02-23.yukon"),
        mock.patch(f"{_BUILD}._write_target") as mock_write_target,
        mock.patch(f"{_BUILD}.write_line") as mock_write_line,
    ):
        release_build.build_target(
            root=Path("/repo"),
            out_dir=Path("/repo/build/dist"),
            target=target,
            commit=_commit(),
            snapshot=False,
        )

    mock_write_target.assert_not_called()
    mock_write_line.assert_called_once()


def test_snapshot_writes_meta(
    target: ReleaseTarget,
    tmp_path: Path,
) -> None:
    out_dir = _write_spec_template(tmp_path, target)

    with (
        _patch_git(tag="cli/2026-02-23.yukon", tag_sha="old-sha"),
        _patch_parsed_tag("2026-02-23.yukon") as mock_parse,
        _patch_release_metadata(),
        mock.patch(f"{_BUILD}.stainless.build_stainless_target"),
    ):
        release_build.build_target(
            root=tmp_path,
            out_dir=out_dir,
            target=target,
            commit=_commit(),
            snapshot=True,
        )

    mock_parse.assert_called_once_with(
        "cli/2026-02-23.yukon",
        semver=False,
        expected_audience="cli",
    )
    rendered = (out_dir / "cli.yaml").read_text()
    parsed_yaml = yaml.safe_load(rendered)
    assert parsed_yaml["info"]["version"] == "2026-02-23.yukon"
    assert parsed_yaml["info"]["x-release-version"] == "2026-02-23.yukon-next"
    assert parsed_yaml["info"]["x-git-commit"] == _commit().to_dict()
    assert parsed_yaml["info"]["x-build"] == {"built_at": "2026-02-24T00:00:00+00:00"}


def test_snapshot_marks_dirty(target: ReleaseTarget, tmp_path: Path) -> None:
    out_dir = _write_spec_template(tmp_path, target)
    dirty = GitCommit("example/apis", "current-sha", "msg", "dev", "main", True)

    with (
        _patch_git(tag="cli/2026-02-23.yukon", tag_sha="current-sha"),
        _patch_parsed_tag("2026-02-23.yukon"),
        _patch_release_metadata(),
        mock.patch(f"{_BUILD}.stainless.build_stainless_target"),
    ):
        release_build.build_target(
            root=tmp_path,
            out_dir=out_dir,
            target=target,
            commit=dirty,
            snapshot=True,
        )

    info = yaml.safe_load((out_dir / "cli.yaml").read_text())["info"]
    assert info["x-release-version"] == "2026-02-23.yukon-next"
    assert info["description"] == "dirty-current-sha"


def test_target_bad_tag(target: ReleaseTarget) -> None:
    with (
        _patch_git(tag="cli/not-a-version", tag_sha="current-sha"),
        mock.patch(
            f"{_BUILD}.parse_release_tag",
            side_effect=ValueError("bad tag"),
        ),
        mock.patch(f"{_BUILD}._write_target") as mock_write_target,
        pytest.raises(ValueError, match="bad tag"),
    ):
        release_build.build_target(
            root=Path("/repo"),
            out_dir=Path("/repo/build/dist"),
            target=target,
            commit=_commit(),
            snapshot=True,
        )

    mock_write_target.assert_not_called()


def test_backend_rebuilds(target: ReleaseTarget) -> None:
    git_root = Path("/repo")
    dist_dir = git_root / "build" / "dist"
    project = Project("example/apis", (target, target))

    with (
        mock.patch.object(Path, "exists", return_value=True),
        mock.patch.object(Path, "mkdir") as mock_mkdir,
        mock.patch(f"{_BUILD}.shutil.rmtree") as mock_rmtree,
        mock.patch(f"{_BUILD}.git.commit", return_value=_commit()) as mock_commit,
        mock.patch(f"{_BUILD}.build_target") as mock_build_target,
    ):
        release_build.build_backend(git_root, project, snapshot=True)

    mock_commit.assert_called_once_with(repository="example/apis")
    mock_rmtree.assert_called_once_with(dist_dir)
    mock_mkdir.assert_called_once_with(parents=True, exist_ok=True)
    assert mock_build_target.call_count == len(project.targets)
    for call in mock_build_target.call_args_list:
        assert call.kwargs["root"] == git_root
        assert call.kwargs["out_dir"] == dist_dir
        assert call.kwargs["commit"] == _commit()
        assert call.kwargs["snapshot"] is True


def test_backend_no_dist() -> None:
    git_root = Path("/repo")

    with (
        mock.patch.object(Path, "exists", return_value=False),
        mock.patch.object(Path, "mkdir"),
        mock.patch(f"{_BUILD}.shutil.rmtree") as mock_rmtree,
        mock.patch(f"{_BUILD}.git.commit"),
        mock.patch(f"{_BUILD}.build_target"),
    ):
        release_build.build_backend(
            git_root, Project("example/apis", ()), snapshot=False
        )

    mock_rmtree.assert_not_called()


@pytest.fixture
def device_target() -> ReleaseTarget:
    return ReleaseTarget(
        name="device",
        audience="device",
        src=Path("apis/apps/device-server/openapi.gen.yaml"),
        stainless=Path("tools/stainless/device.yml"),
        semver=True,
    )


def test_device_semver(
    device_target: ReleaseTarget,
    tmp_path: Path,
) -> None:
    out_dir = _write_spec_template(tmp_path, device_target)

    with (
        _patch_git(tag="device/v0.1.0", tag_sha="current-sha"),
        _patch_release_metadata(),
        mock.patch(f"{_BUILD}.stainless.build_stainless_target"),
    ):
        release_build.build_target(
            root=tmp_path,
            out_dir=out_dir,
            target=device_target,
            commit=_commit(),
            snapshot=False,
        )

    rendered = (out_dir / "device.yaml").read_text()
    parsed_yaml = yaml.safe_load(rendered)
    assert parsed_yaml["info"]["version"] == "v0.1"
    assert parsed_yaml["info"]["x-release-version"] == "v0.1.0"


def _patch_release_metadata() -> ExitStack[bool | None]:
    stack = ExitStack()
    stack.enter_context(
        mock.patch(
            f"{_BUILD}.spec.build",
            return_value=SimpleNamespace(
                to_dict=lambda: {"built_at": "2026-02-24T00:00:00+00:00"}
            ),
        )
    )
    return stack


def test_build_target_calls_stainless(target: ReleaseTarget, tmp_path: Path) -> None:
    out_dir = _write_spec_template(tmp_path, target)
    fake_build = BuildInfo(built_at=datetime(2026, 4, 8, tzinfo=UTC))

    with (
        _patch_git(tag="cli/2026-04-08.yukon", tag_sha="current-sha"),
        _patch_parsed_tag("2026-04-08.yukon"),
        mock.patch(f"{_BUILD}.spec.build", return_value=fake_build),
        mock.patch(f"{_BUILD}.stainless.build_stainless_target") as mock_stainless,
    ):
        release_build.build_target(
            root=tmp_path,
            out_dir=out_dir,
            target=target,
            commit=_commit(),
            snapshot=False,
        )

    mock_stainless.assert_called_once_with(
        root=tmp_path,
        out_dir=out_dir,
        target=target,
        release=ReleaseMetadata(
            tag="cli/2026-04-08.yukon",
            release_version="2026-04-08.yukon",
            git_commit=_commit(),
            build_info=fake_build,
        ),
    )


def _write_spec_template(root: Path, target: ReleaseTarget) -> Path:
    out_dir = root / "build/dist"
    out_dir.mkdir(parents=True)
    src_file = root / target.src
    src_file.parent.mkdir(parents=True, exist_ok=True)
    src_file.write_text(_spec_template())
    return out_dir


def _spec_template() -> str:
    return (
        "info:\n"
        '  version: "$API_VERSION$"\n'
        '  x-release-version: "$RELEASE_VERSION$"\n'
        '  x-git-commit: "$API_GIT_COMMIT$"\n'
        '  description: "$API_GIT_COMMIT$"\n'
        "  x-build: {}\n"
    )


def test_build_target_skipped_stainless_not_called(target: ReleaseTarget) -> None:
    with (
        _patch_git(tag="cli/2026-04-08.yukon", tag_sha="old-sha"),
        _patch_parsed_tag("2026-04-08.yukon"),
        mock.patch(f"{_BUILD}.stainless.build_stainless_target") as mock_stainless,
    ):
        release_build.build_target(
            root=Path("/repo"),
            out_dir=Path("/repo/build/dist"),
            target=target,
            commit=_commit(),
            snapshot=False,
        )

    mock_stainless.assert_not_called()


def _patch_git(*, tag: str, tag_sha: str) -> ExitStack[bool | None]:
    stack = ExitStack()
    values = {
        "latest_tag": tag,
        "tag_commit": tag_sha,
    }
    for name, value in values.items():
        stack.enter_context(mock.patch(f"{_BUILD}.git.{name}", return_value=value))
    return stack


def _patch_parsed_tag(
    version: str,
) -> AbstractContextManager[mock.MagicMock | mock.AsyncMock]:
    return mock.patch(
        f"{_BUILD}.parse_release_tag",
        return_value=SimpleNamespace(version_token=version, api_version=version),
    )


def _commit() -> GitCommit:
    return GitCommit("example/apis", "current-sha", "msg", "dev", "main", False)
