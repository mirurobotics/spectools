from __future__ import annotations

from pathlib import Path

import pytest

from tests.services.release.changelog_helpers import (
    fake_get,
    make_asset,
    make_release,
    previous_assets,
)


def test_previous_releases_downloads_prior_stable(tmp_path: Path) -> None:
    payload = b"openapi: 3.0.0\ninfo:\n  title: prior\n"
    asset = make_asset(name="spec.yaml")
    prior = make_release(tag_name="cli/v0.1.0", prerelease=False, assets=[asset])
    current = make_release(tag_name="cli/v0.2.0", prerelease=False)
    get_mock = fake_get(payload)

    result = previous_assets(
        [current, prior],
        audience="cli",
        current_tag="cli/v0.2.0",
        dest_dir=tmp_path,
        get=get_mock,
    )

    path = tmp_path / "previous-stable-spec.yaml"
    assert result.stable is not None
    assert result.latest is not None
    assert result.stable.spec_path == path
    assert result.stable.tag == "cli/v0.1.0"
    assert result.latest.tag == "cli/v0.1.0"
    assert result.stable.spec_path.read_bytes() == payload
    get_mock.assert_called_once()
    assert get_mock.call_args.args[0] == "https://example.com/spec.yaml"
    headers = get_mock.call_args.kwargs["headers"]
    assert headers["Authorization"] == "Bearer secret"
    assert headers["Accept"] == "application/octet-stream"


def test_previous_releases_matches_asset_by_label(tmp_path: Path) -> None:
    payload = b"openapi: 3.0.0\ninfo:\n  title: prior-by-label\n"
    asset = make_asset(name="frontend.yaml", label="spec.yaml")
    prior = make_release(tag_name="cli/v0.1.0", prerelease=False, assets=[asset])
    get_mock = fake_get(payload)

    result = previous_assets(
        [prior],
        audience="cli",
        current_tag="cli/v0.2.0",
        dest_dir=tmp_path,
        get=get_mock,
    )

    assert result.stable is not None
    assert result.stable.tag == "cli/v0.1.0"
    assert result.stable.spec_path.read_bytes() == payload
    get_mock.assert_called_once()
    assert get_mock.call_args.args[0] == "https://example.com/spec.yaml"


def test_previous_releases_webhooks_use_platform(tmp_path: Path) -> None:
    payload = b"platform-spec"
    asset = make_asset(name="spec.yaml")
    prior = make_release(
        tag_name="platform/2026-04-01.yukon",
        prerelease=False,
        assets=[asset],
    )

    result = previous_assets(
        [prior],
        audience="platform",
        current_tag="platform/2026-05-05.yukon",
        dest_dir=tmp_path,
        get=fake_get(payload),
    )

    assert result.stable is not None
    assert result.stable.tag == "platform/2026-04-01.yukon"
    assert result.stable.spec_path.read_bytes() == payload


def test_previous_releases_stable_lacks_spec(tmp_path: Path) -> None:
    other_asset = make_asset(name="stainless.yml")
    stable_no_asset = make_release(
        tag_name="cli/v0.5.1", prerelease=False, assets=[other_asset]
    )
    older_with_asset = make_release(
        tag_name="cli/v0.5.0",
        prerelease=False,
        assets=[make_asset(name="spec.yaml")],
    )

    with pytest.raises(RuntimeError, match=r"no spec\.yaml asset"):
        previous_assets(
            [stable_no_asset, older_with_asset],
            audience="cli",
            current_tag="cli/v0.6.0",
            dest_dir=tmp_path,
        )


def test_previous_releases_latest_lacks_spec(tmp_path: Path) -> None:
    latest_no_asset = make_release(
        tag_name="cli/v0.6.0-beta.1", prerelease=True, assets=[]
    )
    stable_with_asset = make_release(
        tag_name="cli/v0.5.0",
        prerelease=False,
        assets=[make_asset(name="spec.yaml")],
    )

    with pytest.raises(RuntimeError, match=r"no spec\.yaml asset"):
        previous_assets(
            [latest_no_asset, stable_with_asset],
            audience="cli",
            current_tag="cli/v0.6.0-beta.2",
            dest_dir=tmp_path,
            get=fake_get(b"stable-spec"),
        )
