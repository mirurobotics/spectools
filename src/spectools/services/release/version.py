from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Final

# Canonical version pattern.
#
# NOTE: The prerelease suffix pattern uses .search() and takes priority over
# the train regex. Train names must NOT end with '-alpha', '-beta', or '-rc';
# such a token (e.g. '2026-02-24.foo-rc') will be parsed as train='foo' with
# channel='rc', not as a stable release with train 'foo-rc'.
DATE_TRAIN_VERSION_PATTERN: Final = (
    r"^(?P<date>\d{4}-\d{2}-\d{2})\.(?P<train>[a-z][a-z0-9-]*)"
    r"(?:\.(?P<collision>[1-9]\d*))?$"
)
PRERELEASE_SUFFIX_PATTERN: Final = (
    r"-(?P<channel>alpha|beta|rc)(?:\.(?P<channel_iteration>[1-9]\d*))?$"
)
SEMVER_VERSION_PATTERN: Final = (
    r"^v\d+\.\d+(?:\.\d+)?(?:-(?:alpha|beta|rc)(?:\.[1-9]\d*)?)?$"
)
DATE_ONLY_VERSION_PATTERN: Final = r"^\d{4}-\d{2}-\d{2}$"
COMPACT_DATE_PATTERN: Final = r"^\d{8}$"

# API semver — dot-separated, with major-dependent component count.
# Beta (major 0): v0.MINOR.PATCH (three components).
# Stable (major 1+): vMAJOR.MINOR (two components).
SEMVER_BASE_PATTERN: Final = (
    r"^v(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)(?:\.(?P<patch>0|[1-9]\d*))?$"
)
SEMVER_CHANNEL_PATTERN: Final = (
    r"-(?P<channel>alpha|beta|rc)(?:\.(?P<channel_iteration>[1-9]\d*))?$"
)


@dataclass(frozen=True)
class ParsedSemver:
    raw: str
    major: int
    minor: int
    patch: int | None  # Present for beta (major 0), None for stable (major 1+).
    channel: str | None
    channel_iteration: int | None

    @property
    def prerelease(self) -> bool:
        return self.channel is not None

    @property
    def api_version(self) -> str:
        if self.major == 0:
            return f"v{self.major}.{self.minor}"
        return f"v{self.major}"


@dataclass(frozen=True)
class ParsedVersionToken:
    raw: str
    date: str
    train: str
    collision: int | None
    channel: str | None
    channel_iteration: int | None

    @property
    def prerelease(self) -> bool:
        return self.channel is not None

    @property
    def api_version(self) -> str:
        base = f"{self.date}.{self.train}"
        if self.collision is not None:
            base = f"{base}.{self.collision}"
        return base


@dataclass(frozen=True)
class ParsedReleaseTag:
    raw: str
    audience: str
    version: ParsedVersionToken | ParsedSemver

    @property
    def version_token(self) -> str:
        return self.version.raw

    @property
    def prerelease(self) -> bool:
        return self.version.prerelease

    @property
    def channel(self) -> str | None:
        return self.version.channel

    @property
    def api_version(self) -> str:
        return self.version.api_version


def parse_release_tag(
    tag: str, *, semver: bool, expected_audience: str | None = None
) -> ParsedReleaseTag:
    if "/" not in tag:
        raise ValueError(f"Release tag '{tag}' must be '<audience>/<version_token>'.")

    audience, version_token = tag.split("/", 1)
    if not audience:
        raise ValueError(f"Release tag '{tag}' is missing audience before '/'.")
    if not version_token:
        raise ValueError(f"Release tag '{tag}' is missing version token after '/'.")

    if expected_audience is not None and audience != expected_audience:
        raise ValueError(
            f"Release tag audience '{audience}' does not match expected "
            f"audience '{expected_audience}'."
        )

    version: ParsedVersionToken | ParsedSemver
    if semver:
        version = parse_semver(version_token, audience=audience)
    else:
        version = parse_version_token(version_token, audience=audience)
    return ParsedReleaseTag(raw=tag, audience=audience, version=version)


def parse_semver(version_token: str, audience: str | None = None) -> ParsedSemver:
    split = _split_channel(version_token, SEMVER_CHANNEL_PATTERN)
    audience_ctx = f" for audience '{audience}'" if audience else ""
    match = re.fullmatch(SEMVER_BASE_PATTERN, split.base)
    if not match:
        raise ValueError(
            f"Semver token '{version_token}'{audience_ctx} must match "
            "'v0.MINOR.PATCH' (beta) or 'vMAJOR.MINOR' (stable, major >= 1) "
            "with optional '-alpha[.N]', '-beta[.N]', or '-rc[.N]' suffix."
        )

    major = int(match.group("major"))
    raw_patch = match.group("patch")
    _check_semver_components(version_token, audience_ctx, major, raw_patch)
    return ParsedSemver(
        raw=version_token,
        major=major,
        minor=int(match.group("minor")),
        patch=int(raw_patch) if raw_patch is not None else None,
        channel=split.channel,
        channel_iteration=split.channel_iteration,
    )


def _check_semver_components(
    version_token: str, audience_ctx: str, major: int, raw_patch: str | None
) -> None:
    if major == 0 and raw_patch is None:
        raise ValueError(
            f"Semver token '{version_token}'{audience_ctx}: "
            "beta versions (major 0) require three components: 'v0.MINOR.PATCH'."
        )
    if major >= 1 and raw_patch is not None:
        raise ValueError(
            f"Semver token '{version_token}'{audience_ctx}: "
            "stable versions (major >= 1) use two components: 'vMAJOR.MINOR'."
        )


def parse_version_token(
    version_token: str, audience: str | None = None
) -> ParsedVersionToken:
    audience_ctx = f" for audience '{audience}'" if audience else ""
    _reject_other_formats(version_token, audience_ctx)

    split = _split_channel(version_token, PRERELEASE_SUFFIX_PATTERN)
    match = re.fullmatch(DATE_TRAIN_VERSION_PATTERN, split.base)
    if not match:
        raise ValueError(_invalid_version_message(version_token, audience=audience))

    date = match.group("date")
    _check_calendar_date(version_token, audience_ctx, date)
    collision = match.group("collision")
    return ParsedVersionToken(
        raw=version_token,
        date=date,
        train=match.group("train"),
        collision=int(collision) if collision is not None else None,
        channel=split.channel,
        channel_iteration=split.channel_iteration,
    )


def _reject_other_formats(version_token: str, audience_ctx: str) -> None:
    if re.fullmatch(SEMVER_VERSION_PATTERN, version_token):
        raise ValueError(
            f"Semver is not supported{audience_ctx}: '{version_token}'. "
            "This audience uses date+train versioning."
        )
    if re.fullmatch(DATE_ONLY_VERSION_PATTERN, version_token):
        raise ValueError(
            f"Version token '{version_token}'{audience_ctx} must include a train "
            "suffix. Expected format: 'YYYY-MM-DD.<train>'."
        )
    if re.fullmatch(COMPACT_DATE_PATTERN, version_token):
        raise ValueError(
            f"Version token '{version_token}'{audience_ctx} must use YYYY-MM-DD "
            "format and include a train suffix, for example '2026-02-24.yukon'."
        )


@dataclass(frozen=True)
class _ChannelSplit:
    base: str
    channel: str | None
    channel_iteration: int | None


def _split_channel(version_token: str, pattern: str) -> _ChannelSplit:
    channel_match = re.search(pattern, version_token)
    if not channel_match:
        return _ChannelSplit(base=version_token, channel=None, channel_iteration=None)
    raw_iter = channel_match.group("channel_iteration")
    return _ChannelSplit(
        base=version_token[: channel_match.start()],
        channel=channel_match.group("channel"),
        channel_iteration=int(raw_iter) if raw_iter is not None else None,
    )


def _invalid_version_message(version_token: str, audience: str | None = None) -> str:
    audience_ctx = f" for audience '{audience}'" if audience else ""
    return (
        f"Version token '{version_token}'{audience_ctx} must match "
        "'YYYY-MM-DD.<train>' with optional '.N' collision suffix and "
        "optional prerelease suffix '-alpha[.N]', '-beta[.N]', or '-rc[.N]'."
    )


def _check_calendar_date(version_token: str, audience_ctx: str, date: str) -> None:
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(
            f"Version token '{version_token}'{audience_ctx} has invalid calendar "
            f"date '{date}'."
        ) from exc
