from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from spectools.services.config.config import (
    InvalidInputError,
    Release,
    Spec,
    read_config,
)
from spectools.services.release.models import ReleaseTarget


@dataclass(frozen=True)
class Project:
    repository: str
    targets: tuple[ReleaseTarget, ...]

    def target(self, spec: Path) -> ReleaseTarget:
        found = next(
            (target for target in self.targets if target.dest == spec.name), None
        )
        if found is None:
            raise ValueError(f"No build target publishes '{spec.name}'")
        return found


def load_project(root: Path) -> Project:
    try:
        config = read_config(root)
    except InvalidInputError as error:
        raise ValueError(f"{error.path}: {error.message}") from error
    if config.repository is None:
        raise ValueError("spectools.yaml must set repository to release specs")
    targets = tuple(
        _new_target(root, spec, spec.release)
        for spec in config.specs
        if spec.release is not None
    )
    return Project(config.repository, targets)


def _new_target(root: Path, spec: Spec, release: Release) -> ReleaseTarget:
    return ReleaseTarget(
        name=release.name,
        audience=release.audience,
        src=spec.path.relative_to(root),
        stainless=None if spec.stainless is None else spec.stainless.relative_to(root),
        semver=release.semver,
    )
