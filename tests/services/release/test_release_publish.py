from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

import pytest

from spectools.services.release import publish as release_publish
from tests.services.release.publish_helpers import (
    PublishMocks,
    github_repo,
    patch_github,
    run_publish,
    spec_file,
    write_spec,
)


def test_missing_token(tmp_path: Path) -> None:
    spec = spec_file(tmp_path, "2026-02-23.yukon")

    with (
        mock.patch.dict("os.environ", {}, clear=True),
        pytest.raises(
            RuntimeError, match="GITHUB_TOKEN environment variable is not set"
        ),
    ):
        release_publish.run(tag="cli/2026-02-23.yukon", spec=spec)

    spec.read_text.assert_not_called()


def test_version_mismatch(tmp_path: Path) -> None:
    mocks = PublishMocks()

    with pytest.raises(ValueError, match="does not match tag"):
        run_publish(
            mocks,
            tag="cli/2026-02-24.yukon",
            spec=spec_file(tmp_path, "2026-02-23.yukon"),
        )

    mocks.create_release.assert_not_called()


def test_prerelease(tmp_path: Path) -> None:
    spec = spec_file(tmp_path, "2026-02-23.yukon-beta.1")
    mocks = PublishMocks()

    run_publish(mocks, tag="cli/2026-02-23.yukon-beta.1", spec=spec, prerelease=True)

    mocks.create_release.assert_called_once()
    kwargs = mocks.create_release.call_args.kwargs
    assert kwargs["tag"] == "cli/2026-02-23.yukon-beta.1"
    assert kwargs["repo"] == github_repo()
    assert kwargs["prerelease"] is True
    assert kwargs["assets"] == [
        release_publish.Asset(
            path=spec, name="spec.yaml", content_type="application/yaml"
        )
    ]


def test_token_precedence(tmp_path: Path) -> None:
    mocks = PublishMocks()

    with mock.patch.dict("os.environ", {"GITHUB_TOKEN": "env-token"}, clear=True):
        run_publish(
            mocks,
            tag="cli/2026-02-23.yukon",
            spec=spec_file(tmp_path, "2026-02-23.yukon"),
        )

    assert mocks.create_release.call_args.kwargs["repo"] == github_repo()


def test_uploads_assets(tmp_path: Path) -> None:
    release = mock.Mock()
    repo = mock.Mock()
    repo.create_git_release.return_value = release
    client = mock.Mock()
    client.get_repo.return_value = repo
    assets = [
        release_publish.Asset(
            path=tmp_path / "spec.yaml",
            name="spec.yaml",
            content_type="application/yaml",
        ),
        release_publish.Asset(
            path=tmp_path / "extra.yaml",
            name="extra.yaml",
            content_type="application/yaml",
        ),
    ]

    with patch_github(client):
        github_module = sys.modules["github"]
        release_publish.create_release(
            tag="cli/2026-02-23.yukon",
            repo=github_repo(),
            assets=assets,
            body="notes body",
            prerelease=False,
        )

    github_module.Auth.Token.assert_called_once_with("secret")
    github_module.Github.assert_called_once_with(auth="auth-token")
    client.get_repo.assert_called_once_with("mirurobotics/openapi")
    repo.create_git_release.assert_called_once_with(
        tag="cli/2026-02-23.yukon",
        name="cli/2026-02-23.yukon",
        message="notes body",
        prerelease=False,
    )
    assert release.upload_asset.call_count == 2


@pytest.mark.parametrize(
    ("tag", "version", "expected_prerelease"),
    [
        pytest.param("device/v0.1.0", "v0.1.0", False, id="dev-v0.1.0-public"),
        pytest.param("device/v0.1.0-rc.1", "v0.1.0-rc.1", True, id="dev-v0.1.0-rc"),
        pytest.param("device/v1.0", "v1.0", False, id="dev-v1.0-public"),
        pytest.param("mqtt/v1.0", "v1.0", False, id="mqtt-v1.0-public"),
        pytest.param("mqtt/v1.0-alpha.1", "v1.0-alpha.1", True, id="mqtt-alpha"),
    ],
)
def test_semver_prerelease(
    tag: str,
    version: str,
    expected_prerelease: bool,
    tmp_path: Path,
) -> None:
    mocks = PublishMocks()

    run_publish(
        mocks,
        tag=tag,
        spec=spec_file(tmp_path, version),
        prerelease=expected_prerelease,
    )

    mocks.create_release.assert_called_once()
    assert mocks.create_release.call_args.kwargs["prerelease"] is expected_prerelease


def test_stainless_asset_included_when_present(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "cli.yaml", "2026-04-08.yukon")
    stainless_path = tmp_path / "cli.stainless.yml"
    stainless_path.write_text("organization:\n  name: miru\n")
    mocks = PublishMocks()

    run_publish(mocks, tag="cli/2026-04-08.yukon", spec=spec_path)

    mocks.create_release.assert_called_once()
    assets = mocks.create_release.call_args.kwargs["assets"]
    assert len(assets) == 2
    names = {a.name for a in assets}
    assert names == {"spec.yaml", "stainless.yml"}
    stainless_asset = next(a for a in assets if a.name == "stainless.yml")
    assert stainless_asset == release_publish.Asset(
        path=stainless_path, name="stainless.yml", content_type="application/yaml"
    )


def test_stainless_asset_absent_when_not_built(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "agent.yaml", "v0.1.0")
    mocks = PublishMocks()

    run_publish(mocks, tag="agent/v0.1.0", spec=spec_path)

    mocks.create_release.assert_called_once()
    assets = mocks.create_release.call_args.kwargs["assets"]
    assert len(assets) == 1
    assert assets[0].name == "spec.yaml"
