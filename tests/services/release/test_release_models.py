from datetime import UTC, datetime
from pathlib import Path

from spectools.services.release.models import BuildInfo, GitCommit, ReleaseTarget
from tests.services.release.publish_helpers import github_repo


def test_target_dest_and_prefix() -> None:
    target = ReleaseTarget(
        name="webhooks",
        audience="platform",
        src=Path("apis/apps/webhooks/openapi.gen.yaml"),
        stainless=None,
        semver=False,
    )
    assert (target.dest, target.prefix) == ("webhooks.yaml", "platform/")


def test_commit_url_and_dict() -> None:
    commit = GitCommit(
        repository="mirurobotics/openapi",
        sha="abc123",
        message="message",
        author="Author",
        branch="main",
        dirty=False,
    )
    assert commit.url() == "https://github.com/mirurobotics/openapi/commit/abc123"
    assert commit.to_dict() == {
        "sha": "abc123",
        "url": "https://github.com/mirurobotics/openapi/commit/abc123",
        "message": "message",
        "author": "Author",
        "branch": "main",
        "dirty": False,
    }


def test_build_info_to_dict() -> None:
    built_at = datetime(2026, 2, 24, 0, 0, 0, tzinfo=UTC)
    build_info = BuildInfo(built_at=built_at)
    assert build_info.to_dict() == {"built_at": "2026-02-24T00:00:00+00:00"}


def test_github_repo_repr_hides_token() -> None:
    assert github_repo().token not in repr(github_repo())
