from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Final
from unittest import mock

import yaml

from spectools.services.release import changelog as release_changelog
from spectools.services.release import publish as release_publish
from spectools.services.release.models import GitHubRepo, ReleaseTarget

SRC: Final = Path("apis/spec.yaml")
_PUBLISH: Final = "spectools.services.release.publish"


@dataclass(frozen=True)
class PublishMocks:
    create_release: mock.MagicMock = field(default_factory=mock.MagicMock)
    generate: mock.MagicMock = field(default_factory=mock.MagicMock)
    render: mock.MagicMock = field(default_factory=mock.MagicMock)
    resolve: mock.MagicMock = field(default_factory=mock.MagicMock)


def run_publish(
    mocks: PublishMocks,
    *,
    tag: str,
    spec: Path,
    prerelease: bool = False,
    baselines: release_changelog.PriorReleases | None = None,
) -> None:
    audience, version = tag.split("/", 1)
    parsed_tag = SimpleNamespace(
        version_token=version, prerelease=prerelease, audience=audience
    )
    project = mock.Mock(repository="mirurobotics/openapi")
    project.target.return_value = ReleaseTarget(
        name=audience, audience=audience, src=SRC, stainless=None, semver=False
    )
    with (
        mock.patch(f"{_PUBLISH}.git.repo_root", return_value=Path("/repo")),
        mock.patch(f"{_PUBLISH}.load_project", return_value=project) as load_project,
        mock.patch(f"{_PUBLISH}.parse_release_tag", return_value=parsed_tag) as parse,
        mock.patch(f"{_PUBLISH}.create_release", mocks.create_release),
        mock.patch(
            f"{_PUBLISH}.changelog.previous_release_assets",
            return_value=baselines or prior_releases(),
        ),
        mock.patch(f"{_PUBLISH}.changelog.generate", mocks.generate),
        mock.patch(f"{_PUBLISH}._resolve_tag_commit", mocks.resolve),
        mock.patch(f"{_PUBLISH}.notes.render", mocks.render),
    ):
        release_publish.run(tag=tag, spec=spec, github_token=github_repo().token)
    load_project.assert_called_once_with(Path("/repo"))
    project.target.assert_called_once_with(spec)
    parse.assert_called_once_with(tag, semver=False, expected_audience=audience)


def prior_releases(
    *,
    stable: release_changelog.PriorRelease | None = None,
    latest: release_changelog.PriorRelease | None = None,
) -> release_changelog.PriorReleases:
    return release_changelog.PriorReleases(stable=stable, latest=latest)


def github_repo() -> GitHubRepo:
    return GitHubRepo(owner="mirurobotics", name="openapi", token="secret")  # noqa: S106


def resolve_commits(commits: dict[str, str]) -> mock.MagicMock:
    return mock.MagicMock(side_effect=lambda **call: commits[call["tag"]])


def write_spec(path: Path, release_version: str) -> Path:
    info = {"version": "unused", "x-release-version": release_version}
    path.write_text(yaml.safe_dump({"info": info}))
    return path


def spec_file(directory: Path, release_version: str) -> mock.Mock:
    spec = mock.Mock(spec=Path)
    spec.read_text.return_value = yaml.safe_dump(
        {"info": {"version": "unused", "x-release-version": release_version}}
    )
    spec.absolute.return_value = directory / "spec.yaml"
    spec.parent = directory
    spec.stem = "spec"
    return spec


def prior_release(
    prev_path: Path, tag: str = "cli/v0.1.0"
) -> release_changelog.PriorRelease:
    return release_changelog.PriorRelease(spec_path=prev_path, tag=tag)


def patch_github(client: mock.Mock) -> AbstractContextManager[object]:
    github_module = SimpleNamespace(
        Auth=SimpleNamespace(Token=mock.Mock(return_value="auth-token")),
        Github=mock.Mock(return_value=client),
    )
    return mock.patch.dict("sys.modules", {"github": github_module})
