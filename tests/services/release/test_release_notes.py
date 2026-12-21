from __future__ import annotations

from pathlib import Path
from typing import Final
from unittest import mock

import pytest

from spectools.services.release import notes as release_notes
from spectools.services.release.changelog import PriorRelease
from tests.services.release.publish_helpers import github_repo

TAG: Final = "cli/v0.6.0"
SRC: Final = "apis/apps/backend-server/cli/openapi.gen.yaml"
CHANGES: Final = "## Changes\n\n### Features\n\n- feat: add tags\n"
COMPARE: Final = (
    "**Full Changelog**: "
    "https://github.com/mirurobotics/openapi/compare/cli/v0.5.1...cli/v0.6.0\n"
)


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        pytest.param("feat: add tags", "Features", id="feat"),
        pytest.param("feat(devices): add tags", "Features", id="feat-scoped"),
        pytest.param("fix: handle null", "Fixes", id="fix"),
        pytest.param("feat!: drop field", "Breaking changes", id="breaking"),
        pytest.param(
            "refactor(api)!: rename field", "Breaking changes", id="breaking-scoped"
        ),
        pytest.param("docs: fix typo", "Other", id="other-type"),
        pytest.param("Update spec", "Other", id="not-conventional"),
    ],
)
def test_group(subject: str, expected: str) -> None:
    assert release_notes._group(subject) == expected


def test_changes_section_no_subjects() -> None:
    section = release_notes._changes_section(
        [], src=Path(SRC), previous_tag="cli/v0.5.1"
    )

    assert section == f"## Changes\n\nNo commit changed `{SRC}` since cli/v0.5.1.\n"


def test_changes_section_groups_in_fixed_order() -> None:
    subjects = [
        "fix: handle null",
        "docs: fix typo",
        "feat!: drop field",
        "feat: add tags",
        "Update spec",
    ]

    section = release_notes._changes_section(
        subjects, src=Path(SRC), previous_tag="cli/v0.5.1"
    )

    assert section == (
        "## Changes\n\n"
        "### Breaking changes\n\n- feat!: drop field\n\n"
        "### Features\n\n- feat: add tags\n\n"
        "### Fixes\n\n- fix: handle null\n\n"
        "### Other\n\n- docs: fix typo\n- Update spec\n"
    )


def test_render(tmp_path: Path) -> None:
    changelog_md = _write_changelog_md(tmp_path, "### GET /devices\n- added tags\n")

    with mock.patch(
        "spectools.services.release.notes.git.commit_subjects",
        return_value=["feat: add tags"],
    ) as mock_subjects:
        body = release_notes.render(
            tag=TAG,
            baseline=_baseline(),
            changelog_md=changelog_md,
            src=Path(SRC),
            repo=github_repo(),
        )

    mock_subjects.assert_called_once_with(
        old_tag="cli/v0.5.1", new_tag=TAG, path=Path(SRC)
    )
    assert body == _inline_body("### GET /devices\n- added tags\n")


def test_render_without_api_changes(tmp_path: Path) -> None:
    changelog_md = _write_changelog_md(tmp_path, "")

    assert _render(changelog_md) == (
        f"{CHANGES}\n## API Changes\n\nNo API changes since cli/v0.5.1.\n\n{COMPARE}"
    )


def test_render_at_body_limit_keeps_api_changes(tmp_path: Path) -> None:
    filler = "x" * (120_000 - len(_inline_body("")))
    changelog_md = _write_changelog_md(tmp_path, filler)

    assert _render(changelog_md) == _inline_body(filler)


def test_render_over_body_limit_links_api_changes(tmp_path: Path) -> None:
    filler = "x" * (120_000 - len(_inline_body("")) + 1)
    changelog_md = _write_changelog_md(tmp_path, filler)

    assert _render(changelog_md) == (
        f"{CHANGES}\n"
        "## API Changes\n\n"
        "Too long to show here; see [the API changelog]("
        "https://github.com/mirurobotics/openapi/releases/download/"
        "cli/v0.6.0/cli.changelog.stable.md).\n"
        f"\n{COMPARE}"
    )


def _inline_body(api_body: str) -> str:
    return f"{CHANGES}\n## API Changes\n\n{api_body}\n{COMPARE}"


def _write_changelog_md(tmp_path: Path, api_body: str) -> Path:
    path = tmp_path / "cli.changelog.stable.md"
    path.write_text(
        "# API Changelog: cli/v0.5.1 (abc1234) -> cli/v0.6.0 (def5678)\n\n\n"
        f"## API Changes\n\n{api_body}",
        encoding="utf-8",
    )
    return path


def _render(changelog_md: Path) -> str:
    with mock.patch(
        "spectools.services.release.notes.git.commit_subjects",
        return_value=["feat: add tags"],
    ):
        return release_notes.render(
            tag=TAG,
            baseline=_baseline(),
            changelog_md=changelog_md,
            src=Path(SRC),
            repo=github_repo(),
        )


def _baseline() -> PriorRelease:
    return PriorRelease(spec_path=Path("prev-spec.yaml"), tag="cli/v0.5.1")
