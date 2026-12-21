from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest

from tests.services.release.changelog_helpers import completed_run, generate_changelog

HTML_TITLE_TEXT: Final = (
    "API Changelog: cli/v0.5.0 (abc1234) -&gt; cli/v0.5.1 (def5678)"
)
SAMPLE_MD: Final = "# What's Changed\n\n## Endpoint Modified\n\n### GET /x\n- info\n"


def test_generate_emits_html_with_rewritten_title(tmp_path: Path) -> None:
    sample_html = (
        "<!doctype html><html><head><title>What's Changed</title></head>"
        '<body><div class="title">API Changelog 1.0.0 vs 1.0.1</div>'
        "<p>diff content</p></body></html>"
    )
    out = tmp_path / "out.md"

    mock_run = generate_changelog(
        out, completed_run(stdout=SAMPLE_MD), completed_run(stdout=sample_html)
    )

    html_out = out.with_suffix(".html")
    assert html_out.exists()
    html_text = html_out.read_text()
    assert f"<title>{HTML_TITLE_TEXT}</title>" in html_text
    assert f'<div class="title">{HTML_TITLE_TEXT}</div>' in html_text
    assert "What's Changed" not in html_text
    assert "<p>diff content</p>" in html_text
    assert mock_run.call_args_list[1].args[0][-2:] == ["-f", "html"]
    assert mock_run.call_count == 2


def test_generate_html_without_div_title_raises(tmp_path: Path) -> None:
    sample_html = (
        "<!doctype html><html><head><title>What's Changed</title></head>"
        "<body><h1>What's Changed</h1><p>no title div</p></body></html>"
    )
    out = tmp_path / "out.md"

    with pytest.raises(
        RuntimeError,
        match=r'oasdiff HTML output schema changed: <div class="title"> not found',
    ):
        generate_changelog(
            out, completed_run(stdout=SAMPLE_MD), completed_run(stdout=sample_html)
        )

    assert not out.exists()
    assert not out.with_suffix(".html").exists()


def test_generate_html_failure_cleans_up_both(tmp_path: Path) -> None:
    out = tmp_path / "out.md"

    with pytest.raises(RuntimeError, match="oasdiff binary not found"):
        generate_changelog(
            out, completed_run(stdout=SAMPLE_MD), FileNotFoundError("oasdiff")
        )

    assert not out.exists()
    assert not out.with_suffix(".html").exists()


def test_rewrite_html_title_without_title_tag(tmp_path: Path) -> None:
    sample_html = (
        "<!doctype html><html><head></head>"
        '<body><div class="title">old title</div>'
        "<p>diff content</p></body></html>"
    )
    out = tmp_path / "out.md"

    generate_changelog(
        out, completed_run(stdout=SAMPLE_MD), completed_run(stdout=sample_html)
    )

    html_text = out.with_suffix(".html").read_text()
    assert f'<div class="title">{HTML_TITLE_TEXT}</div>' in html_text
    assert "<title>" not in html_text
