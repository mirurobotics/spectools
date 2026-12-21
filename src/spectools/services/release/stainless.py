from __future__ import annotations

from pathlib import Path

from spectools.services.output.output import write_line
from spectools.services.release.models import ReleaseMetadata, ReleaseTarget


def build_stainless_target(
    *,
    root: Path,
    out_dir: Path,
    target: ReleaseTarget,
    release: ReleaseMetadata,
) -> Path | None:
    """Build the stainless config for *target*, injecting release metadata."""
    if target.stainless is None:
        return None
    src = root / target.stainless
    if not src.exists():
        raise FileNotFoundError(
            f"stainless config for target '{target.name}' not found at '{src}'"
        )
    dest = out_dir / f"{target.name}.stainless.yml"
    dest.write_text(_header(release) + src.read_text(), encoding="utf-8")
    write_line(f"Built stainless config: '{dest}'")
    return dest


def _header(release: ReleaseMetadata) -> str:
    lines = [
        "# --- stainless release metadata ---",
        f"# release:    {release.tag}",
        f"# version:    {release.release_version}",
        f"# commit:     {release.git_commit.sha}",
        f"# commit-url: {release.git_commit.url()}",
        f"# built-at:   {release.build_info.built_at.isoformat()}",
        "# ---",
        "",
        "",
    ]
    return "\n".join(lines)
