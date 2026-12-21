from __future__ import annotations

from pathlib import Path

from tests.services.release.changelog_helpers import (
    fake_get,
    make_asset,
    make_release,
    previous_assets,
)


def test_previous_releases_distinct_baselines(tmp_path: Path) -> None:
    stable_url = "https://example.com/v0.5.1.yaml"
    latest_url = "https://example.com/v0.6.0-beta.2.yaml"
    stable_asset = make_asset(name="spec.yaml", download_url=stable_url)
    latest_asset = make_asset(name="spec.yaml", download_url=latest_url)
    releases = [
        make_release(
            tag_name="cli/v0.6.0-beta.2",
            prerelease=True,
            assets=[latest_asset],
        ),
        make_release(tag_name="cli/v0.6.0-beta.1", prerelease=True),
        make_release(tag_name="cli/v0.5.1", prerelease=False, assets=[stable_asset]),
        make_release(tag_name="cli/v0.5.0", prerelease=False),
    ]
    payload_by_url = {stable_url: b"stable-spec", latest_url: b"latest-spec"}
    get_mock = fake_get(b"unused", payload_by_url=payload_by_url)

    result = previous_assets(
        releases,
        audience="cli",
        current_tag="cli/v0.6.0-beta.3",
        dest_dir=tmp_path,
        get=get_mock,
    )

    stable_path = tmp_path / "previous-stable-spec.yaml"
    latest_path = tmp_path / "previous-latest-spec.yaml"
    assert result.stable is not None
    assert result.latest is not None
    assert result.stable.tag == "cli/v0.5.1"
    assert result.latest.tag == "cli/v0.6.0-beta.2"
    assert result.stable.spec_path == stable_path
    assert result.latest.spec_path == latest_path
    assert stable_path.read_bytes() == b"stable-spec"
    assert latest_path.read_bytes() == b"latest-spec"
    assert get_mock.call_count == 2


def test_previous_releases_collapsed_to_same_tag(tmp_path: Path) -> None:
    asset = make_asset(name="spec.yaml")
    releases = [
        make_release(tag_name="cli/v0.5.1", prerelease=False, assets=[asset]),
        make_release(tag_name="cli/v0.5.0", prerelease=False),
    ]
    get_mock = fake_get(b"shared-spec")

    result = previous_assets(
        releases,
        audience="cli",
        current_tag="cli/v0.5.2",
        dest_dir=tmp_path,
        get=get_mock,
    )

    shared_path = tmp_path / "previous-stable-spec.yaml"
    assert result.stable is not None
    assert result.latest is not None
    assert result.stable.tag == "cli/v0.5.1"
    assert result.latest.tag == "cli/v0.5.1"
    assert result.stable.spec_path == shared_path
    assert result.latest.spec_path == shared_path
    assert shared_path.read_bytes() == b"shared-spec"
    assert get_mock.call_count == 1


def test_previous_releases_first_stable(tmp_path: Path) -> None:
    asset = make_asset(name="spec.yaml")
    releases = [
        make_release(
            tag_name="cli/v0.1.0-beta.2",
            prerelease=True,
            assets=[asset],
        ),
        make_release(tag_name="cli/v0.1.0-beta.1", prerelease=True),
    ]
    get_mock = fake_get(b"prerelease-spec")

    result = previous_assets(
        releases,
        audience="cli",
        current_tag="cli/v0.1.0",
        dest_dir=tmp_path,
        get=get_mock,
    )

    latest_path = tmp_path / "previous-latest-spec.yaml"
    assert result.stable is None
    assert result.latest is not None
    assert result.latest.tag == "cli/v0.1.0-beta.2"
    assert result.latest.spec_path == latest_path
    assert get_mock.call_count == 1


def test_previous_releases_first_release_ever(tmp_path: Path) -> None:
    get_mock = fake_get(b"unused")

    result = previous_assets(
        [],
        audience="agent",
        current_tag="agent/v0.1.0",
        dest_dir=tmp_path,
        get=get_mock,
    )

    assert result.stable is None
    assert result.latest is None
    get_mock.assert_not_called()


def test_previous_releases_filters_other_audiences(tmp_path: Path) -> None:
    other_a = make_release(tag_name="device/v0.1.0", prerelease=False)
    other_b = make_release(tag_name="frontend/v0.1.0", prerelease=False)

    result = previous_assets(
        [other_a, other_b],
        audience="platform",
        current_tag="platform/2026-05-05.yukon",
        dest_dir=tmp_path,
    )

    assert result.stable is None
    assert result.latest is None


def test_previous_releases_skips_current_tag(tmp_path: Path) -> None:
    asset = make_asset(name="spec.yaml")
    current = make_release(tag_name="cli/v0.2.0", prerelease=False, assets=[asset])
    older = make_release(tag_name="cli/v0.1.0", prerelease=False, assets=[asset])

    result = previous_assets(
        [current, older],
        audience="cli",
        current_tag="cli/v0.2.0",
        dest_dir=tmp_path,
        get=fake_get(b"older-spec"),
    )

    assert result.stable is not None
    assert result.latest is not None
    assert result.stable.tag == "cli/v0.1.0"
    assert result.latest.tag == "cli/v0.1.0"


def test_previous_releases_skips_drafts(tmp_path: Path) -> None:
    asset = make_asset(name="spec.yaml")
    draft = make_release(tag_name="cli/v0.3.0", prerelease=False, draft=True)
    older = make_release(tag_name="cli/v0.1.0", prerelease=False, assets=[asset])

    result = previous_assets(
        [draft, older],
        audience="cli",
        current_tag="cli/v0.2.0",
        dest_dir=tmp_path,
        get=fake_get(b"older-spec"),
    )

    assert result.stable is not None
    assert result.latest is not None
    assert result.stable.tag == "cli/v0.1.0"
    assert result.latest.tag == "cli/v0.1.0"


def test_previous_releases_latest_is_prerelease(tmp_path: Path) -> None:
    stable_url = "https://example.com/tetons.yaml"
    latest_url = "https://example.com/rainier-beta.3.yaml"
    releases = [
        make_release(
            tag_name="platform/2026-05-06.rainier-beta.3",
            prerelease=True,
            assets=[make_asset(name="spec.yaml", download_url=latest_url)],
        ),
        make_release(tag_name="platform/2026-05-06.rainier-beta.2", prerelease=True),
        make_release(
            tag_name="platform/2026-03-09.tetons",
            prerelease=False,
            assets=[make_asset(name="spec.yaml", download_url=stable_url)],
        ),
    ]
    payload_by_url = {stable_url: b"tetons-spec", latest_url: b"rainier-beta.3-spec"}

    result = previous_assets(
        releases,
        audience="platform",
        current_tag="platform/2026-05-06.rainier",
        dest_dir=tmp_path,
        get=fake_get(b"unused", payload_by_url=payload_by_url),
    )

    assert result.stable is not None
    assert result.latest is not None
    assert result.stable.tag == "platform/2026-03-09.tetons"
    assert result.latest.tag == "platform/2026-05-06.rainier-beta.3"
