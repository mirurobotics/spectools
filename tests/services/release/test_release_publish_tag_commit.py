from __future__ import annotations

from types import SimpleNamespace
from unittest import mock

from spectools.services.release import publish as release_publish
from tests.services.release.publish_helpers import github_repo, patch_github


def test_resolve_tag_commit_lightweight() -> None:
    repo = mock.Mock()
    repo.get_git_ref.return_value = SimpleNamespace(
        object=SimpleNamespace(type="commit", sha="lightweight-sha")
    )

    result = _resolve_tag_commit(repo)

    assert result == "lightweight-sha"
    repo.get_git_ref.assert_called_once_with("tags/cli/v0.5.1")
    repo.get_git_tag.assert_not_called()


def test_resolve_tag_commit_annotated() -> None:
    repo = mock.Mock()
    repo.get_git_ref.return_value = SimpleNamespace(
        object=SimpleNamespace(type="tag", sha="tag-object-sha")
    )
    repo.get_git_tag.return_value = SimpleNamespace(
        object=SimpleNamespace(sha="underlying-commit-sha")
    )

    result = _resolve_tag_commit(repo)

    assert result == "underlying-commit-sha"
    repo.get_git_tag.assert_called_once_with("tag-object-sha")


def _resolve_tag_commit(repo: mock.Mock) -> str:
    client = mock.Mock()
    client.get_repo.return_value = repo
    with patch_github(client):
        return release_publish._resolve_tag_commit(
            repo=github_repo(),
            tag="cli/v0.5.1",
        )
