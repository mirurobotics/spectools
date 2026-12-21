import pytest

from spectools.services.release.version import (
    ParsedVersionToken,
    parse_release_tag,
    parse_version_token,
)
from tests.services.release.version_helpers import parse_tag


@pytest.mark.parametrize(
    ("tag", "version", "prerelease", "channel", "api_version"),
    [
        pytest.param(
            "platform/2026-02-23.yukon",
            "2026-02-23.yukon",
            False,
            None,
            "2026-02-23.yukon",
            id="stable",
        ),
        pytest.param(
            "platform/2026-02-23.yukon-beta.1",
            "2026-02-23.yukon-beta.1",
            True,
            "beta",
            "2026-02-23.yukon",
            id="beta1",
        ),
        pytest.param(
            "platform/2026-02-23.yukon.1",
            "2026-02-23.yukon.1",
            False,
            None,
            "2026-02-23.yukon.1",
            id="collision",
        ),
        pytest.param(
            "platform/2026-02-24.zion-beta",
            "2026-02-24.zion-beta",
            True,
            "beta",
            "2026-02-24.zion",
            id="beta-no-iter",
        ),
        pytest.param(
            "platform/2026-02-24.zion-alpha",
            "2026-02-24.zion-alpha",
            True,
            "alpha",
            "2026-02-24.zion",
            id="alpha-no-iter",
        ),
        pytest.param(
            "platform/2026-02-24.zion-rc",
            "2026-02-24.zion-rc",
            True,
            "rc",
            "2026-02-24.zion",
            id="rc-no-iter",
        ),
        pytest.param(
            "platform/2026-02-24.zion.2-beta",
            "2026-02-24.zion.2-beta",
            True,
            "beta",
            "2026-02-24.zion.2",
            id="collision-beta-no-iter",
        ),
    ],
)
def test_tag_ok(
    tag: str,
    version: str,
    prerelease: bool,
    channel: str | None,
    api_version: str,
) -> None:
    parsed = parse_tag(tag)
    assert (
        parsed.version_token,
        parsed.prerelease,
        parsed.channel,
        parsed.api_version,
    ) == (version, prerelease, channel, api_version)


def test_tag_audience_mismatch() -> None:
    with pytest.raises(ValueError, match="does not match expected audience"):
        parse_release_tag("cli/v0.1.0", semver=True, expected_audience="frontend")


@pytest.mark.parametrize(
    ("version_token", "error_fragment"),
    [
        pytest.param("v0.1.0", "Semver is not supported", id="semver-3"),
        pytest.param("v1.0", "Semver is not supported", id="semver-2"),
        pytest.param(
            "v0.5.0-beta.3",
            "Semver is not supported",
            id="semver-beta",
        ),
        pytest.param("2026-02-23", "must include a train suffix", id="date-only"),
        pytest.param("20260223", "must use YYYY-MM-DD format", id="compact-date"),
    ],
)
def test_version_bad(version_token: str, error_fragment: str) -> None:
    with pytest.raises(ValueError, match=error_fragment):
        parse_version_token(version_token)


def test_prerelease_no_iteration_fields() -> None:
    parsed = parse_version_token("2026-02-24.zion-beta")
    assert parsed == _date_train("2026-02-24.zion-beta", "zion", "beta", None)
    assert parsed.prerelease is True

    parsed_with = parse_version_token("2026-02-24.zion-beta.1")
    assert parsed_with == _date_train("2026-02-24.zion-beta.1", "zion", "beta", 1)
    assert parsed_with.prerelease is True


def test_train_ending_in_channel_is_prerelease() -> None:
    parsed = parse_version_token("2026-02-24.foo-rc")
    assert parsed == _date_train("2026-02-24.foo-rc", "foo", "rc", None)
    assert parsed.prerelease is True

    parsed2 = parse_version_token("2026-02-24.my-train-beta")
    assert parsed2 == _date_train("2026-02-24.my-train-beta", "my-train", "beta", None)
    assert parsed2.prerelease is True


def _date_train(
    raw: str, train: str, channel: str, channel_iteration: int | None
) -> ParsedVersionToken:
    return ParsedVersionToken(
        raw=raw,
        date=raw[:10],
        train=train,
        collision=None,
        channel=channel,
        channel_iteration=channel_iteration,
    )


def test_version_bad_date() -> None:
    with pytest.raises(ValueError, match="invalid calendar date"):
        parse_version_token("2026-02-31.yukon")


def test_version_bad_pattern() -> None:
    with pytest.raises(ValueError, match="must match"):
        parse_version_token("not-a-version")


@pytest.mark.parametrize(
    ("tag", "error_fragment"),
    [
        pytest.param("cli", "must be '<audience>/<version_token>'", id="missing-slash"),
        pytest.param("/2026-02-23.yukon", "missing audience", id="missing-audience"),
        pytest.param("cli/", "missing version token", id="missing-version"),
    ],
)
def test_release_tag_bad_shape(tag: str, error_fragment: str) -> None:
    with pytest.raises(ValueError, match=error_fragment):
        parse_tag(tag)


@pytest.mark.parametrize(
    ("tag", "message"),
    [
        pytest.param(
            "cli/not-a-version",
            r"Semver token 'not-a-version' for audience 'cli' must match",
            id="cli-not-a-version",
        ),
        pytest.param(
            "frontend/2026-02-23",
            r"Semver token '2026-02-23' for audience 'frontend' must match",
            id="frontend-date",
        ),
        pytest.param(
            "device/v0.1",
            r"Semver token 'v0.1' for audience 'device'"
            r".*beta versions.*require three components",
            id="device-beta-two-components",
        ),
        pytest.param(
            "device/v1.0.0",
            r"Semver token 'v1.0.0' for audience 'device'"
            r".*stable versions.*use two components",
            id="device-stable-three-components",
        ),
        pytest.param(
            "platform/v0.1.0",
            r"Semver is not supported for audience 'platform': 'v0.1.0'",
            id="platform-semver-3",
        ),
        pytest.param(
            "platform/v1.0",
            r"Semver is not supported for audience 'platform': 'v1.0'",
            id="platform-semver-2",
        ),
        pytest.param(
            "platform/2026-02-31.yukon",
            r"Version token '2026-02-31.yukon' for audience 'platform' has invalid "
            r"calendar date '2026-02-31'",
            id="platform-bad-date",
        ),
    ],
)
def test_error_message_includes_audience(tag: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_tag(tag)
