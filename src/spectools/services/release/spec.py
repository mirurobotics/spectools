from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from spectools.services.release.models import BuildInfo


def build() -> BuildInfo:
    return BuildInfo(built_at=datetime.now(UTC))


def render(
    *,
    template: str,
    api_version: str,
    release_version: str,
    commit: str,
    git_commit: dict[str, object],
    build_info: dict[str, str],
) -> str:
    text = template.replace("$API_VERSION$", api_version)
    text = text.replace("$RELEASE_VERSION$", release_version)
    text = text.replace("$API_GIT_COMMIT$", commit)
    data: dict[str, Any] = yaml.safe_load(text)
    info = data["info"]
    info["version"] = api_version
    info["x-release-version"] = release_version
    info["x-git-commit"] = git_commit
    info["x-build"] = build_info
    return yaml.dump(
        data,
        default_flow_style=False,
        sort_keys=False,
        allow_unicode=True,
    )


def load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(path.read_text())
    return data
