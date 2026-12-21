from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class ReleaseTarget:
    name: str
    audience: str
    src: Path
    stainless: Path | None
    semver: bool

    @property
    def dest(self) -> str:
        return f"{self.name}.yaml"

    @property
    def prefix(self) -> str:
        return f"{self.audience}/"


@dataclass(frozen=True)
class GitCommit:
    repository: str
    sha: str
    message: str
    author: str
    branch: str
    dirty: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "sha": self.sha,
            "url": self.url(),
            "message": self.message,
            "author": self.author,
            "branch": self.branch,
            "dirty": self.dirty,
        }

    def url(self) -> str:
        return f"https://github.com/{self.repository}/commit/{self.sha}"


@dataclass(frozen=True)
class BuildInfo:
    built_at: datetime

    def to_dict(self) -> dict[str, str]:
        return {"built_at": self.built_at.isoformat()}


@dataclass(frozen=True)
class ReleaseMetadata:
    tag: str
    release_version: str
    git_commit: GitCommit
    build_info: BuildInfo


@dataclass(frozen=True)
class GitHubRepo:
    owner: str
    name: str
    token: str = field(repr=False)
