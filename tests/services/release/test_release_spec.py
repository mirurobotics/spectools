from datetime import UTC, datetime
from pathlib import Path

import yaml

from spectools.services.release import spec as release_spec


def test_render_meta() -> None:
    template = (
        "info:\n"
        '  version: "$API_VERSION$"\n'
        '  x-release-version: "$RELEASE_VERSION$"\n'
        '  x-git-commit: "$API_GIT_COMMIT$"\n'
        "  x-build: {}\n"
    )

    rendered = release_spec.render(
        template=template,
        api_version="2026-02-24.yukon",
        release_version="2026-02-24.yukon-beta.1",
        commit="abc123",
        git_commit={"sha": "abc123"},
        build_info={"built_at": "2026-02-24T00:00:00+00:00"},
    )
    data = yaml.safe_load(rendered)
    assert data["info"]["version"] == "2026-02-24.yukon"
    assert data["info"]["x-release-version"] == "2026-02-24.yukon-beta.1"
    assert data["info"]["x-git-commit"] == {"sha": "abc123"}
    assert data["info"]["x-build"] == {"built_at": "2026-02-24T00:00:00+00:00"}


def test_load_yaml(tmp_path: Path) -> None:
    path = tmp_path / "spec.yaml"
    path.write_text("info:\n  version: 2026-02-24.yukon\n")
    data = release_spec.load(path)
    assert data["info"]["version"] == "2026-02-24.yukon"


def test_build_stamps_current_time() -> None:
    before = datetime.now(UTC)
    info = release_spec.build()
    assert before <= info.built_at <= datetime.now(UTC)
