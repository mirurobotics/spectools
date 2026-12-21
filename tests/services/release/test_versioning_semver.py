import pytest

from spectools.services.release.version import (
    ParsedSemver,
    parse_semver,
)
from tests.services.release.version_helpers import parse_tag


def test_semver_no_iteration_fields() -> None:
    parsed = parse_semver("v0.1.0-rc")
    assert parsed == ParsedSemver(
        raw="v0.1.0-rc", major=0, minor=1, patch=0, channel="rc", channel_iteration=None
    )
    assert parsed.prerelease is True

    parsed_with = parse_semver("v0.1.0-rc.3")
    assert parsed_with.channel == "rc"
    assert parsed_with.channel_iteration == 3
    assert parsed_with.prerelease is True

    parsed_stable = parse_semver("v1.0-rc")
    assert parsed_stable == ParsedSemver(
        raw="v1.0-rc",
        major=1,
        minor=0,
        patch=None,
        channel="rc",
        channel_iteration=None,
    )
    assert parsed_stable.prerelease is True

    parsed_stable_with = parse_semver("v1.0-rc.2")
    assert parsed_stable_with.channel == "rc"
    assert parsed_stable_with.channel_iteration == 2
    assert parsed_stable_with.prerelease is True


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        pytest.param(
            "device/v0.1.0", ("v0.1.0", False, None, 0, 1, 0, "v0.1"), id="dev-v0.1.0"
        ),
        pytest.param(
            "device/v0.2.0", ("v0.2.0", False, None, 0, 2, 0, "v0.2"), id="dev-v0.2.0"
        ),
        pytest.param(
            "device/v0.1.2", ("v0.1.2", False, None, 0, 1, 2, "v0.1"), id="dev-v0.1.2"
        ),
        pytest.param(
            "device/v0.1.0-rc.1",
            ("v0.1.0-rc.1", True, "rc", 0, 1, 0, "v0.1"),
            id="dev-rc",
        ),
        pytest.param(
            "device/v0.1.0-alpha.1",
            ("v0.1.0-alpha.1", True, "alpha", 0, 1, 0, "v0.1"),
            id="dev-alpha",
        ),
        pytest.param(
            "device/v0.1.0-beta.1",
            ("v0.1.0-beta.1", True, "beta", 0, 1, 0, "v0.1"),
            id="dev-beta",
        ),
        pytest.param(
            "device/v0.1.0-beta",
            ("v0.1.0-beta", True, "beta", 0, 1, 0, "v0.1"),
            id="dev-beta-no-iter",
        ),
        pytest.param(
            "device/v0.1.0-alpha",
            ("v0.1.0-alpha", True, "alpha", 0, 1, 0, "v0.1"),
            id="dev-alpha-no-iter",
        ),
        pytest.param(
            "agent/v0.1.0", ("v0.1.0", False, None, 0, 1, 0, "v0.1"), id="ag-v0.1.0"
        ),
        pytest.param(
            "agent/v0.3.1", ("v0.3.1", False, None, 0, 3, 1, "v0.3"), id="ag-v0.3.1"
        ),
        pytest.param(
            "cli/v0.1.0", ("v0.1.0", False, None, 0, 1, 0, "v0.1"), id="cli-v0.1.0"
        ),
        pytest.param(
            "cli/v0.1.0-alpha.1",
            ("v0.1.0-alpha.1", True, "alpha", 0, 1, 0, "v0.1"),
            id="cli-alpha",
        ),
        pytest.param(
            "cli/v0.1.0-rc",
            ("v0.1.0-rc", True, "rc", 0, 1, 0, "v0.1"),
            id="cli-rc-no-iter",
        ),
        pytest.param(
            "frontend/v0.1.0",
            ("v0.1.0", False, None, 0, 1, 0, "v0.1"),
            id="frontend-v0.1.0",
        ),
        pytest.param(
            "device/v1.0", ("v1.0", False, None, 1, 0, None, "v1"), id="dev-v1.0"
        ),
        pytest.param(
            "device/v1.3", ("v1.3", False, None, 1, 3, None, "v1"), id="dev-v1.3"
        ),
        pytest.param(
            "device/v2.0", ("v2.0", False, None, 2, 0, None, "v2"), id="dev-v2.0"
        ),
        pytest.param(
            "device/v1.0-rc.2",
            ("v1.0-rc.2", True, "rc", 1, 0, None, "v1"),
            id="dev-v1-rc",
        ),
        pytest.param(
            "mqtt/v1.0", ("v1.0", False, None, 1, 0, None, "v1"), id="mqtt-v1.0"
        ),
        pytest.param(
            "mqtt/v1.1", ("v1.1", False, None, 1, 1, None, "v1"), id="mqtt-v1.1"
        ),
        pytest.param(
            "mqtt/v1.0-rc.1", ("v1.0-rc.1", True, "rc", 1, 0, None, "v1"), id="mqtt-rc"
        ),
        pytest.param(
            "mqtt/v1.0-alpha.1",
            ("v1.0-alpha.1", True, "alpha", 1, 0, None, "v1"),
            id="mqtt-alpha",
        ),
        pytest.param(
            "cli/v1.0", ("v1.0", False, None, 1, 0, None, "v1"), id="cli-v1.0"
        ),
        pytest.param(
            "cli/v1.0-beta.2",
            ("v1.0-beta.2", True, "beta", 1, 0, None, "v1"),
            id="cli-beta",
        ),
        pytest.param(
            "frontend/v1.0", ("v1.0", False, None, 1, 0, None, "v1"), id="frontend-v1.0"
        ),
        pytest.param(
            "agent/v1.0-rc.1", ("v1.0-rc.1", True, "rc", 1, 0, None, "v1"), id="ag-rc"
        ),
        pytest.param(
            "mqtt/v1.0-rc",
            ("v1.0-rc", True, "rc", 1, 0, None, "v1"),
            id="mqtt-rc-no-iter",
        ),
        pytest.param(
            "cli/v1.0-alpha",
            ("v1.0-alpha", True, "alpha", 1, 0, None, "v1"),
            id="cli-alpha-no-iter",
        ),
    ],
)
def test_semver_ok(tag: str, expected: tuple[object, ...]) -> None:
    parsed = parse_tag(tag)
    version = parsed.version
    assert isinstance(version, ParsedSemver)
    assert (
        parsed.version_token,
        parsed.prerelease,
        parsed.channel,
        version.major,
        version.minor,
        version.patch,
        parsed.api_version,
    ) == expected


@pytest.mark.parametrize(
    ("version_token", "error_fragment"),
    [
        pytest.param("0.1.0", "must match", id="no-v-prefix"),
        pytest.param("v0-1", "must match", id="dash-separated"),
        pytest.param("v1", "must match", id="single-component"),
        pytest.param("v-1.0", "must match", id="leading-dash"),
        pytest.param("v0.beta", "must match", id="non-numeric-minor"),
        pytest.param("v0.1.0.1", "must match", id="four-components"),
        pytest.param(
            "v0.1", "beta versions.*require three components", id="beta-two-components"
        ),
        pytest.param(
            "v1.0.0",
            "stable versions.*use two components",
            id="stable-three-components",
        ),
        pytest.param(
            "v2.3.1",
            "stable versions.*use two components",
            id="stable-three-components-2",
        ),
    ],
)
def test_semver_bad(version_token: str, error_fragment: str) -> None:
    with pytest.raises(ValueError, match=error_fragment):
        parse_semver(version_token)


def test_semver_audience_mismatch() -> None:
    with pytest.raises(ValueError, match="Semver is not supported"):
        parse_tag("platform/v0.1.0")

    with pytest.raises(ValueError, match="Semver is not supported"):
        parse_tag("platform/v1.0")


@pytest.mark.parametrize(
    "tag",
    [
        pytest.param("device/2026-02-24.yukon", id="device-date-train"),
        pytest.param("mqtt/2026-02-24.yukon", id="mqtt-date-train"),
        pytest.param("agent/2026-02-24.yukon", id="agent-date-train"),
        pytest.param("cli/2026-02-24.yukon", id="cli-date-train"),
        pytest.param("frontend/2026-02-24.yukon", id="frontend-date-train"),
    ],
)
def test_date_train_rejected_for_semver_audiences(tag: str) -> None:
    with pytest.raises(ValueError, match="must match"):
        parse_tag(tag)
