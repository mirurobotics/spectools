from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest

from spectools.services.release import changelog as release_changelog
from tests.services.release.changelog_helpers import (
    completed_run,
    generate_changelog,
    sample_comparison,
)

NEW_TITLE_LINE: Final = "# API Changelog: cli/v0.5.0 (abc1234) -> cli/v0.5.1 (def5678)"


def test_generate_typical_output(tmp_path: Path) -> None:
    sample = (
        "# What's Changed\n"
        "\n"
        "## Endpoint Modified\n"
        "\n"
        "### POST /v1/resource\n"
        "- changed: response 200 schema added a property `flag`\n"
        "\n"
        "```yaml\n"
        "## fake heading\n"
        "key: value\n"
        "```\n"
    )
    out = tmp_path / "out.md"

    mock_run = generate_changelog(
        out, completed_run(stdout=sample), completed_run(stdout=_minimal_html())
    )

    assert mock_run.call_count == 2
    args = mock_run.call_args_list[0].args[0]
    assert args[:2] == ["oasdiff", "changelog"]
    assert args[-2:] == ["-f", "markdown"]

    text = out.read_text()
    assert text.endswith("\n")
    lines = text.splitlines()
    assert lines[0] == NEW_TITLE_LINE
    non_blank = [line for line in lines[1:] if line]
    assert non_blank[0] == "## API Changes"
    assert "### Endpoint Modified" in lines
    assert "### POST /v1/resource" in lines
    assert "## fake heading" in lines
    assert "### API Changes" not in text


def test_generate_empty_changelog(tmp_path: Path) -> None:
    out = tmp_path / "out.md"

    generate_changelog(
        out,
        completed_run(stdout="# What's Changed\n\n"),
        completed_run(stdout=_minimal_html()),
    )

    text = out.read_text()
    assert text.endswith("\n")
    assert NEW_TITLE_LINE in text
    assert "## API Changes" in text
    assert "### " not in text


def test_generate_oasdiff_missing(tmp_path: Path) -> None:
    out = tmp_path / "out.md"
    with pytest.raises(RuntimeError, match="oasdiff binary not found"):
        generate_changelog(out, FileNotFoundError("no such binary"))

    assert not out.exists()
    assert not out.with_suffix(".html").exists()


def test_generate_oasdiff_nonzero_exit(tmp_path: Path) -> None:
    out = tmp_path / "out.md"
    completed = completed_run(returncode=2, stderr="boom\n")
    with pytest.raises(RuntimeError, match=r"oasdiff changelog failed.*boom"):
        generate_changelog(out, completed)

    assert not out.exists()
    assert not out.with_suffix(".html").exists()


def test_generate_no_title_in_output(tmp_path: Path) -> None:
    sample = "## Endpoint Modified\n\n### GET /x\n- info\n"
    out = tmp_path / "out.md"

    generate_changelog(
        out, completed_run(stdout=sample), completed_run(stdout=_minimal_html())
    )

    text = out.read_text()
    assert text.startswith(f"{NEW_TITLE_LINE}\n\n## API Changes\n")
    assert "### Endpoint Modified" in text
    assert "### GET /x" in text


def test_generate_rewrites_h1_with_tags_and_shas(tmp_path: Path) -> None:
    sample = (
        "# What's Changed\n"
        "\n"
        "## Endpoint Modified\n"
        "\n"
        "### POST /v1/resource\n"
        "- changed: response 200 schema added a property `flag`\n"
    )
    out = tmp_path / "out.md"

    generate_changelog(
        out, completed_run(stdout=sample), completed_run(stdout=_minimal_html())
    )

    text = out.read_text()
    assert text.splitlines()[0] == NEW_TITLE_LINE
    assert "# What's Changed" not in text


def _minimal_html() -> str:
    return (
        "<html><head><title>What's Changed</title></head>"
        '<body><div class="title">What\'s Changed</div></body></html>'
    )


def test_postprocess_drops_duplicate_api_changes() -> None:
    sample = "# What's Changed\n\n## API Changes\n\n## Something Else\n\nbody\n"
    text = release_changelog._postprocess(sample, sample_comparison())

    assert text.count("\n## API Changes\n") == 1
    assert "### API Changes" not in text
    assert "### Something Else" in text
    assert "## API Changes\n\n\n### Something Else" not in text
    assert "## API Changes\n\n### Something Else" in text
    assert text.splitlines()[0] == NEW_TITLE_LINE


def test_api_changes_drops_title() -> None:
    sample = f"{NEW_TITLE_LINE}\n\n\n## API Changes\n\n### GET /devices\n- added tags\n"

    assert release_changelog.api_changes(sample) == (
        "## API Changes\n\n### GET /devices\n- added tags\n"
    )


def test_api_changes_drops_metadata_only_difference() -> None:
    sample = (
        f"{NEW_TITLE_LINE}\n\n\n## API Changes\n\n"
        "No changes to report, but the specs are different\n\n\n"
    )

    assert release_changelog.api_changes(sample) == "## API Changes\n"
