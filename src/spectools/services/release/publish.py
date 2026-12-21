from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from spectools.services.output.output import write_line
from spectools.services.release import changelog, git, notes, spec
from spectools.services.release.changelog import Comparison, PriorReleases
from spectools.services.release.models import GitHubRepo
from spectools.services.release.project import load_project
from spectools.services.release.version import parse_release_tag

_BASELINES_IN_RELEASE_ORDER: Final = ("stable", "latest")


def run(*, tag: str, spec: Path, github_token: str | None = None) -> None:
    token = _token(github_token)
    project = load_project(git.repo_root())
    target = project.target(spec)
    owner, _, name = project.repository.partition("/")
    repo = GitHubRepo(owner=owner, name=name, token=token)
    write_line(f"Spec: '{spec.absolute()}'")
    write_line(f"Tag: '{tag}'")
    parsed = parse_release_tag(
        tag, semver=target.semver, expected_audience=target.audience
    )
    _check_spec_version(spec, tag, parsed.version_token)

    baselines = _generate_changelogs(
        repo=repo, tag=tag, spec_path=spec, audience=parsed.audience
    )
    body = _release_body(
        repo=repo,
        tag=tag,
        spec_path=spec,
        src=target.src,
        baselines=baselines,
        prerelease=parsed.prerelease,
    )
    create_release(
        tag=tag,
        repo=repo,
        assets=_assets(spec),
        body=body,
        prerelease=parsed.prerelease,
    )


def _token(github_token: str | None) -> str:
    token = github_token or os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    raise RuntimeError("GITHUB_TOKEN environment variable is not set")


def _check_spec_version(spec_path: Path, tag: str, version_token: str) -> None:
    release_version = _spec_release_version(spec_path)
    if release_version != version_token:
        raise ValueError(
            f"Spec version '{release_version}' does not match tag "
            f"'{version_token}'\n"
            f"Spec: '{spec_path.absolute()}'\n"
            f"Tag: '{tag}'"
        )


def _spec_release_version(path: Path) -> str:
    data = spec.load(path)
    version: str = data["info"]["x-release-version"]
    return version


def _generate_changelogs(
    *, repo: GitHubRepo, tag: str, spec_path: Path, audience: str
) -> PriorReleases:
    with tempfile.TemporaryDirectory() as tmp_dir:
        baselines = changelog.previous_release_assets(
            repo=repo, audience=audience, current_tag=tag, dest_dir=Path(tmp_dir)
        )
        if baselines.stable is None and baselines.latest is None:
            write_line(
                f"No prior release for audience '{audience}'; "
                "skipping changelog generation."
            )
        else:
            _write_changelogs(
                repo=repo, tag=tag, spec_path=spec_path, baselines=baselines
            )
    return baselines


def _write_changelogs(
    *, repo: GitHubRepo, tag: str, spec_path: Path, baselines: PriorReleases
) -> None:
    new_commit = _resolve_tag_commit(repo=repo, tag=tag)
    old_commits: dict[str, str] = {}
    for baseline, prior in (("stable", baselines.stable), ("latest", baselines.latest)):
        if prior is None:
            continue
        if prior.tag not in old_commits:
            old_commits[prior.tag] = _resolve_tag_commit(repo=repo, tag=prior.tag)
        changelog.generate(
            old_spec=prior.spec_path,
            new_spec=spec_path,
            out=_changelog_path(spec_path, baseline, "md"),
            comparison=Comparison(
                old_tag=prior.tag,
                new_tag=tag,
                old_commit=old_commits[prior.tag],
                new_commit=new_commit,
            ),
        )


def _resolve_tag_commit(*, repo: GitHubRepo, tag: str) -> str:
    import github

    client = github.Github(auth=github.Auth.Token(repo.token))
    gh_repo = client.get_repo(f"{repo.owner}/{repo.name}")
    ref = gh_repo.get_git_ref(f"tags/{tag}")
    if ref.object.type == "commit":
        return ref.object.sha
    tag_obj = gh_repo.get_git_tag(ref.object.sha)
    return tag_obj.object.sha


def _release_body(
    *,
    repo: GitHubRepo,
    tag: str,
    spec_path: Path,
    src: Path,
    baselines: PriorReleases,
    prerelease: bool,
) -> str:
    if prerelease or baselines.stable is None:
        prior, baseline = baselines.latest, "latest"
    else:
        prior, baseline = baselines.stable, "stable"
    if prior is None:
        return ""
    return notes.render(
        tag=tag,
        baseline=prior,
        changelog_md=_changelog_path(spec_path, baseline, "md"),
        src=src,
        repo=repo,
    )


@dataclass(frozen=True)
class Asset:
    path: Path
    name: str
    content_type: str


def _assets(spec_path: Path) -> list[Asset]:
    assets = [Asset(path=spec_path, name="spec.yaml", content_type="application/yaml")]
    stainless = _stainless_asset(spec_path)
    if stainless is not None:
        assets.append(stainless)
    for baseline in _BASELINES_IN_RELEASE_ORDER:
        assets += _changelog_assets(spec_path, baseline)
    return assets


def _stainless_asset(spec_path: Path) -> Asset | None:
    stainless_path = spec_path.parent / f"{spec_path.stem}.stainless.yml"
    if stainless_path.exists():
        return Asset(
            path=stainless_path, name="stainless.yml", content_type="application/yaml"
        )
    return None


def _changelog_assets(spec_path: Path, baseline: str) -> list[Asset]:
    candidates = [
        Asset(
            path=_changelog_path(spec_path, baseline, "md"),
            name=f"changelog.{baseline}.md",
            content_type="text/markdown",
        ),
        Asset(
            path=_changelog_path(spec_path, baseline, "html"),
            name=f"changelog.{baseline}.html",
            content_type="text/html",
        ),
    ]
    return [asset for asset in candidates if asset.path.exists()]


def _changelog_path(spec_path: Path, baseline: str, suffix: str) -> Path:
    return spec_path.parent / f"{spec_path.stem}.changelog.{baseline}.{suffix}"


def create_release(
    *,
    tag: str,
    repo: GitHubRepo,
    assets: list[Asset],
    body: str,
    prerelease: bool = False,
) -> None:
    import github

    write_line(f"Repository: '{repo.owner}/{repo.name}'")
    write_line(f"Tag: '{tag}'")
    client = github.Github(auth=github.Auth.Token(repo.token))
    gh_repo = client.get_repo(f"{repo.owner}/{repo.name}")
    release = gh_repo.create_git_release(
        tag=tag, name=tag, message=body, prerelease=prerelease
    )
    for item in assets:
        release.upload_asset(
            path=str(item.path),
            label=item.name,
            content_type=item.content_type,
        )
