from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from spectools.services.release import stainless as release_stainless
from spectools.services.release.models import (
    BuildInfo,
    GitCommit,
    ReleaseMetadata,
    ReleaseTarget,
)


@pytest.fixture
def git_commit() -> GitCommit:
    return GitCommit(
        repository="mirurobotics/openapi",
        sha="abc1234def5678",
        message="chore: bump version",
        author="Bot",
        branch="main",
        dirty=False,
    )


@pytest.fixture
def build_info() -> BuildInfo:
    return BuildInfo(built_at=datetime(2026, 4, 8, 12, 0, 0, tzinfo=UTC))


def test_target_without_stainless_returns_none(
    tmp_path: Path,
    git_commit: GitCommit,
    build_info: BuildInfo,
) -> None:
    out_dir = tmp_path / "dist"
    out_dir.mkdir()
    result = release_stainless.build_stainless_target(
        root=tmp_path,
        out_dir=out_dir,
        target=_target("agent", None),
        release=ReleaseMetadata(
            tag="agent/v0.1.0",
            release_version="v0.1.0",
            git_commit=git_commit,
            build_info=build_info,
        ),
    )
    assert result is None
    assert list(out_dir.iterdir()) == []


def test_missing_src_raises(
    tmp_path: Path,
    git_commit: GitCommit,
    build_info: BuildInfo,
) -> None:
    with pytest.raises(FileNotFoundError, match="cli"):
        release_stainless.build_stainless_target(
            root=tmp_path,
            out_dir=tmp_path,
            target=_target("cli", Path("tools/stainless/cli.yml")),
            release=ReleaseMetadata(
                tag="cli/2026-04-08.yukon",
                release_version="2026-04-08.yukon",
                git_commit=git_commit,
                build_info=build_info,
            ),
        )


def test_writes_stainless_with_header(
    tmp_path: Path,
    git_commit: GitCommit,
    build_info: BuildInfo,
) -> None:
    root = tmp_path / "repo"
    out_dir = tmp_path / "dist"
    out_dir.mkdir()
    src = root / "tools/stainless/cli.yml"
    src.parent.mkdir(parents=True)
    src.write_text("organization:\n  name: miru\n")

    result = release_stainless.build_stainless_target(
        root=root,
        out_dir=out_dir,
        target=_target("cli", Path("tools/stainless/cli.yml")),
        release=ReleaseMetadata(
            tag="cli/2026-04-08.yukon",
            release_version="2026-04-08.yukon",
            git_commit=git_commit,
            build_info=build_info,
        ),
    )

    assert result is not None
    assert result == out_dir / "cli.stainless.yml"
    content = result.read_text()
    assert "# release:    cli/2026-04-08.yukon" in content
    assert "# version:    2026-04-08.yukon" in content
    assert f"# commit:     {git_commit.sha}" in content
    assert git_commit.url() in content
    assert "2026-04-08T12:00:00+00:00" in content
    assert "organization:\n  name: miru\n" in content
    header_start = content.index("# --- stainless release metadata ---")
    assert header_start < content.index("organization:")


def test_header_format(git_commit: GitCommit, build_info: BuildInfo) -> None:
    header = release_stainless._header(
        ReleaseMetadata(
            tag="device/v0.1.0",
            release_version="v0.1.0",
            git_commit=git_commit,
            build_info=build_info,
        )
    )
    assert header.startswith("# --- stainless release metadata ---\n")
    assert header.endswith("\n\n")
    for line in header.strip().splitlines():
        assert line.startswith("#") or line == ""


def test_snapshot_version_in_header(
    tmp_path: Path,
    git_commit: GitCommit,
    build_info: BuildInfo,
) -> None:
    root = tmp_path / "repo"
    out_dir = tmp_path / "dist"
    out_dir.mkdir()
    src = root / "tools/stainless/cli.yml"
    src.parent.mkdir(parents=True)
    src.write_text("organization:\n  name: miru\n")

    result = release_stainless.build_stainless_target(
        root=root,
        out_dir=out_dir,
        target=_target("cli", Path("tools/stainless/cli.yml")),
        release=ReleaseMetadata(
            tag="cli/2026-04-08.yukon",
            release_version="2026-04-08.yukon-next",
            git_commit=git_commit,
            build_info=build_info,
        ),
    )

    assert result is not None
    content = result.read_text()
    assert "# version:    2026-04-08.yukon-next" in content


def _target(name: str, stainless: Path | None) -> ReleaseTarget:
    return ReleaseTarget(
        name=name,
        audience=name,
        src=Path(f"apis/{name}.yaml"),
        stainless=stainless,
        semver=False,
    )
