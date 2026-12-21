from __future__ import annotations

import re
from pathlib import Path
from typing import Final

from spectools.services.release import changelog, git
from spectools.services.release.changelog import PriorRelease
from spectools.services.release.models import GitHubRepo

_MAX_BODY_CHARS: Final = 120_000
_CONVENTIONAL_SUBJECT_PATTERN: Final = r"^(?P<type>\w+)(?:\([^)]*\))?(?P<breaking>!)?:"
_GROUPS: Final = ("Breaking changes", "Features", "Fixes", "Other")


def render(
    *,
    tag: str,
    baseline: PriorRelease,
    changelog_md: Path,
    src: Path,
    repo: GitHubRepo,
) -> str:
    repo_url = f"https://github.com/{repo.owner}/{repo.name}"
    subjects = git.commit_subjects(old_tag=baseline.tag, new_tag=tag, path=src)
    changes = _changes_section(subjects, src=src, previous_tag=baseline.tag)
    api = changelog.api_changes(changelog_md.read_text(encoding="utf-8"))
    heading, _, details = api.partition("\n")
    if not details.strip():
        api = f"{heading}\n\nNo API changes since {baseline.tag}.\n"
    compare = f"**Full Changelog**: {repo_url}/compare/{baseline.tag}...{tag}\n"
    body = "\n".join((changes, api, compare))
    if len(body) <= _MAX_BODY_CHARS:
        return body
    asset_url = f"{repo_url}/releases/download/{tag}/{changelog_md.name}"
    api_link = (
        f"{heading}\n\nToo long to show here; see [the API changelog]({asset_url}).\n"
    )
    return "\n".join((changes, api_link, compare))


def _changes_section(subjects: list[str], *, src: Path, previous_tag: str) -> str:
    if not subjects:
        return f"## Changes\n\nNo commit changed `{src}` since {previous_tag}.\n"
    groups: dict[str, list[str]] = {name: [] for name in _GROUPS}
    for subject in subjects:
        groups[_group(subject)].append(subject)
    lines = ["## Changes"]
    for name, members in groups.items():
        if not members:
            continue
        lines += ["", f"### {name}", ""]
        lines += [f"- {member}" for member in members]
    return "\n".join(lines) + "\n"


def _group(subject: str) -> str:
    match = re.match(_CONVENTIONAL_SUBJECT_PATTERN, subject)
    if match is None:
        return "Other"
    if match.group("breaking"):
        return "Breaking changes"
    return _type_groups().get(match.group("type"), "Other")


def _type_groups() -> dict[str, str]:
    return {"feat": "Features", "fix": "Fixes"}
