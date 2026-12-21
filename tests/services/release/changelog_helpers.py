from __future__ import annotations

from contextlib import AbstractContextManager
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from spectools.services.release import changelog as release_changelog
from tests.services.release.publish_helpers import github_repo, patch_github


def completed_run(
    stdout: str = "", returncode: int = 0, stderr: str = ""
) -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def generate_changelog(out: Path, *run_results: object) -> mock.MagicMock:
    old_spec = out.parent / "a.yaml"
    new_spec = out.parent / "b.yaml"
    old_spec.write_text("openapi: 3.0.0\n")
    new_spec.write_text("openapi: 3.0.0\n")
    with mock.patch(
        "spectools.services.release.changelog.subprocess.run",
        side_effect=list(run_results),
    ) as mock_run:
        release_changelog.generate(
            old_spec=old_spec,
            new_spec=new_spec,
            out=out,
            comparison=sample_comparison(),
        )
    return mock_run


def sample_comparison() -> release_changelog.Comparison:
    return release_changelog.Comparison(
        old_tag="cli/v0.5.0",
        new_tag="cli/v0.5.1",
        old_commit="abc1234deadbeef",
        new_commit="def56780cafebabe",
    )


def make_release(
    *,
    tag_name: str,
    prerelease: bool,
    assets: list[SimpleNamespace] | None = None,
    draft: bool = False,
) -> SimpleNamespace:
    asset_list = assets if assets is not None else []
    return SimpleNamespace(
        tag_name=tag_name,
        prerelease=prerelease,
        draft=draft,
        get_assets=lambda assets=asset_list: assets,
    )


def make_asset(
    *,
    name: str,
    download_url: str = "https://example.com/spec.yaml",
    label: str | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        name=name,
        url=download_url,
        label=label,
    )


def previous_assets(
    releases: list[SimpleNamespace],
    *,
    audience: str,
    current_tag: str,
    dest_dir: Path,
    get: mock.Mock | None = None,
) -> release_changelog.PriorReleases:
    repo = mock.Mock()
    repo.get_releases.return_value = releases
    client = mock.Mock()
    client.get_repo.return_value = repo
    with patch_github(client), _patch_requests(get or fake_get(b"unused")):
        return release_changelog.previous_release_assets(
            repo=github_repo(),
            audience=audience,
            current_tag=current_tag,
            dest_dir=dest_dir,
        )


def _patch_requests(get: mock.Mock) -> AbstractContextManager[object]:
    return mock.patch.dict("sys.modules", {"requests": SimpleNamespace(get=get)})


def fake_get(
    payload: bytes,
    *,
    payload_by_url: dict[str, bytes] | None = None,
) -> mock.Mock:
    def _make_response(body: bytes) -> SimpleNamespace:
        return SimpleNamespace(
            raise_for_status=mock.Mock(),
            iter_content=lambda **_kwargs: iter([body]),
        )

    if payload_by_url is None:
        return mock.Mock(return_value=_make_response(payload))

    by_url = payload_by_url

    def _side_effect(url: str, *_args: object, **_kwargs: object) -> SimpleNamespace:
        return _make_response(by_url.get(url, payload))

    return mock.Mock(side_effect=_side_effect)
