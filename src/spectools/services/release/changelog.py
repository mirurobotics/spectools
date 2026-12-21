from __future__ import annotations

import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from html import escape as _html_escape
from itertools import dropwhile
from pathlib import Path
from typing import TYPE_CHECKING, Final

from spectools.services.output.output import write_line
from spectools.services.release.models import GitHubRepo

if TYPE_CHECKING:
    from github.GitRelease import GitRelease
    from github.GitReleaseAsset import GitReleaseAsset

_API_CHANGES_HEADING: Final = "## API Changes"
_OASDIFF_NO_CHANGES: Final = "No changes to report, but the specs are different"
_STABLE_SPEC: Final = "previous-stable-spec.yaml"
_LATEST_SPEC: Final = "previous-latest-spec.yaml"

_FENCE_PATTERN: Final = r"^\s*```"
_H2_PATTERN: Final = r"^## (?!#)"


@dataclass(frozen=True)
class PriorRelease:
    spec_path: Path
    tag: str


@dataclass(frozen=True)
class PriorReleases:
    stable: PriorRelease | None
    latest: PriorRelease | None


def previous_release_assets(
    *, repo: GitHubRepo, audience: str, current_tag: str, dest_dir: Path
) -> PriorReleases:
    import github

    client = github.Github(auth=github.Auth.Token(repo.token))
    gh_repo = client.get_repo(f"{repo.owner}/{repo.name}")
    found = _find_candidates(gh_repo.get_releases(), f"{audience}/", current_tag)
    is_shared = found.latest is found.stable
    stable = _download_baseline(
        found.stable,
        "stable",
        repo.token,
        dest_dir / _STABLE_SPEC,
        audience,
        also_latest=is_shared,
    )
    if is_shared:
        return PriorReleases(stable=stable, latest=stable)
    latest = _download_baseline(
        found.latest, "latest", repo.token, dest_dir / _LATEST_SPEC, audience
    )
    return PriorReleases(stable=stable, latest=latest)


@dataclass
class _Candidates:
    stable: GitRelease | None = None
    latest: GitRelease | None = None


def _find_candidates(
    releases: Iterable[GitRelease], prefix: str, current_tag: str
) -> _Candidates:
    found = _Candidates()
    for release in releases:
        if not release.tag_name.startswith(prefix) or release.tag_name == current_tag:
            continue
        if release.draft:
            continue
        if found.latest is None:
            found.latest = release
        if found.stable is None and not release.prerelease:
            found.stable = release
        if found.stable is not None and found.latest is not None:
            break
    return found


def _download_baseline(
    release: GitRelease | None,
    kind: str,
    github_token: str,
    out_path: Path,
    audience: str,
    *,
    also_latest: bool = False,
) -> PriorRelease | None:
    if release is None:
        return None
    prior = _download_prior(release, github_token, out_path)
    shared_note = " (also used as latest baseline)" if also_latest else ""
    write_line(
        f"Found prior {kind} release '{prior.tag}' for "
        f"audience '{audience}'; downloaded spec.yaml -> {out_path}{shared_note}"
    )
    return prior


def _download_prior(
    release: GitRelease, github_token: str, out_path: Path
) -> PriorRelease:
    asset = _spec_asset(release)
    _download_private_asset(asset.url, github_token=github_token, out_path=out_path)
    return PriorRelease(spec_path=out_path, tag=release.tag_name)


def _spec_asset(release: GitRelease) -> GitReleaseAsset:
    assets = release.get_assets()
    spec_asset = next(
        (
            asset
            for asset in assets
            if asset.name == "spec.yaml" or asset.label == "spec.yaml"
        ),
        None,
    )
    if spec_asset is None:
        raise RuntimeError(f"prior release '{release.tag_name}' has no spec.yaml asset")
    return spec_asset


def _download_private_asset(api_url: str, *, github_token: str, out_path: Path) -> None:
    import requests

    resp = requests.get(
        api_url,
        headers={
            "Authorization": f"Bearer {github_token}",
            "Accept": "application/octet-stream",
        },
        stream=True,
        timeout=60,
    )
    resp.raise_for_status()
    with out_path.open("wb") as out_file:
        out_file.writelines(
            chunk for chunk in resp.iter_content(chunk_size=64 * 1024) if chunk
        )


@dataclass(frozen=True)
class Comparison:
    old_tag: str
    new_tag: str
    old_commit: str
    new_commit: str

    def title(self) -> str:
        return (
            f"API Changelog: {self.old_tag} ({self.old_commit[:7]}) -> "
            f"{self.new_tag} ({self.new_commit[:7]})"
        )


def generate(
    *,
    old_spec: Path,
    new_spec: Path,
    out: Path,
    comparison: Comparison,
) -> None:
    """Run `oasdiff changelog` and write Markdown + HTML assets next to *out*."""
    markdown = _run_oasdiff(old_spec, new_spec, "markdown")
    out.write_text(_postprocess(markdown, comparison), encoding="utf-8")

    html_out = out.with_suffix(".html")
    try:
        html = _run_oasdiff(old_spec, new_spec, "html")
        html = _rewrite_html_title(html, comparison)
        html_out.write_text(html, encoding="utf-8")
    except Exception:
        out.unlink(missing_ok=True)
        html_out.unlink(missing_ok=True)
        raise


def _run_oasdiff(old_spec: Path, new_spec: Path, fmt: str) -> str:
    try:
        result = subprocess.run(  # noqa: S603
            [  # noqa: S607
                "oasdiff",
                "changelog",
                str(old_spec),
                str(new_spec),
                "-f",
                fmt,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "oasdiff binary not found on PATH. Install with "
            "`go install github.com/oasdiff/oasdiff@<version>` "
            "or `brew install oasdiff`."
        ) from exc

    if result.returncode != 0:
        raise RuntimeError(
            f"oasdiff changelog failed (exit {result.returncode}): "
            f"{result.stderr.strip()}"
        )

    return result.stdout


def _postprocess(text: str, comparison: Comparison) -> str:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]

    title = f"# {comparison.title()}"
    title_idx = _title_index(lines)
    if title_idx is None:
        out = [title, "", _API_CHANGES_HEADING, ""]
        rest = lines
    else:
        out = [*lines[:title_idx], title, "", "", _API_CHANGES_HEADING, ""]
        rest = list(dropwhile(lambda line: line == "", lines[title_idx + 1 :]))
    out.extend(_demote_headings(rest))
    return "\n".join(out) + "\n"


def _title_index(lines: list[str]) -> int | None:
    return next(
        (
            idx
            for idx, line in enumerate(lines)
            if line.startswith("# ") and not line.startswith("## ")
        ),
        None,
    )


def _demote_headings(lines: list[str]) -> list[str]:
    out: list[str] = []
    inside_fence = False
    skip_next_blank = False
    for line in lines:
        if re.match(_FENCE_PATTERN, line):
            inside_fence = not inside_fence
            skip_next_blank = False
            out.append(line)
            continue
        if skip_next_blank and line == "":
            skip_next_blank = False
            continue
        skip_next_blank = False
        if inside_fence or not re.match(_H2_PATTERN, line):
            out.append(line)
            continue
        demoted = "###" + line[2:]
        skip_next_blank = demoted.strip() == "### API Changes"
        if not skip_next_blank:
            out.append(demoted)
    return out


def _rewrite_html_title(content: str, comparison: Comparison) -> str:
    escaped = _html_escape(comparison.title())
    content = re.sub(
        r"<title\b[^>]*>[^<]*</title>",
        f"<title>{escaped}</title>",
        content,
        count=1,
    )
    content, replaced = re.subn(
        r'<div\s+class="title"[^>]*>[^<]*</div>',
        f'<div class="title">{escaped}</div>',
        content,
        count=1,
    )
    if replaced == 0:
        raise RuntimeError(
            'oasdiff HTML output schema changed: <div class="title"> not found'
        )
    return content


def api_changes(changelog_md: str) -> str:
    section = changelog_md[changelog_md.index(_API_CHANGES_HEADING) :]
    heading, _, details = section.partition("\n")
    if details.strip() == _OASDIFF_NO_CHANGES:
        return f"{heading}\n"
    return section
