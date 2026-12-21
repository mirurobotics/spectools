from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from spectools.services.output.output import write_line
from spectools.services.release import git, spec, stainless
from spectools.services.release.models import ReleaseMetadata, ReleaseTarget
from spectools.services.release.project import Project, load_project
from spectools.services.release.version import parse_release_tag

_SNAPSHOT_SUFFIX: Final = "-next"


def run(*, snapshot: bool = False) -> None:
    if not snapshot and git.is_dirty():
        raise ValueError("Git repository is dirty")
    root = git.repo_root()
    build_backend(root, load_project(root), snapshot)


def build_backend(root: Path, project: Project, snapshot: bool) -> None:
    out_dir = _dist_dir(root)
    _clean_dist(out_dir)
    for target in project.targets:
        build_target(
            root=root,
            out_dir=out_dir,
            target=target,
            repository=project.repository,
            snapshot=snapshot,
        )


def _dist_dir(root: Path) -> Path:
    return root / "build" / "dist"


def _clean_dist(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class _Checkout:
    head: str
    dirty: bool
    tag: str
    tag_sha: str


def build_target(
    *,
    root: Path,
    out_dir: Path,
    target: ReleaseTarget,
    repository: str,
    snapshot: bool,
) -> None:
    head = git.head_commit()
    dirty = git.is_dirty()
    tag = git.latest_tag(target.prefix)
    parsed = parse_release_tag(
        tag, semver=target.semver, expected_audience=target.audience
    )
    tag_sha = git.tag_commit(tag)
    checkout = _Checkout(head=head, dirty=dirty, tag=tag, tag_sha=tag_sha)
    release_version = _pick_version(target, parsed.version_token, checkout, snapshot)
    if release_version is None:
        return
    release = ReleaseMetadata(
        tag=tag,
        release_version=release_version,
        git_commit=git.commit(repository=repository, dirty=dirty),
        build_info=spec.build(),
    )
    _write_target(
        root=root,
        out_dir=out_dir,
        target=target,
        api_version=parsed.api_version,
        commit_sha=f"dirty-{head}" if dirty else head,
        release=release,
    )
    stainless.build_stainless_target(
        root=root, out_dir=out_dir, target=target, release=release
    )


def _pick_version(
    target: ReleaseTarget, version: str, checkout: _Checkout, snapshot: bool
) -> str | None:
    if not checkout.dirty and checkout.tag_sha == checkout.head:
        return version
    if not snapshot:
        write_line(_skip_msg(target, checkout))
        return None
    write_line(_snapshot_msg(target, checkout))
    return f"{version}{_SNAPSHOT_SUFFIX}"


def _skip_msg(target: ReleaseTarget, checkout: _Checkout) -> str:
    return (
        f"Skipping {target.name} release since "
        f"tag {checkout.tag} commit {checkout.tag_sha[:7]} "
        f"is not the current commit {checkout.head[:7]}"
    )


def _snapshot_msg(target: ReleaseTarget, checkout: _Checkout) -> str:
    return (
        f"Marking {target.name} release as snapshot since "
        f"tag {checkout.tag} commit {checkout.tag_sha[:7]} "
        f"is not the current commit {checkout.head[:7]}"
    )


def _write_target(
    *,
    root: Path,
    out_dir: Path,
    target: ReleaseTarget,
    api_version: str,
    commit_sha: str,
    release: ReleaseMetadata,
) -> None:
    src = root / target.src
    dest = out_dir / target.dest
    rendered = spec.render(
        template=src.read_text(),
        api_version=api_version,
        release_version=release.release_version,
        commit=commit_sha,
        git_commit=release.git_commit.to_dict(),
        build_info=release.build_info.to_dict(),
    )
    dest.write_text(rendered, encoding="utf-8")
