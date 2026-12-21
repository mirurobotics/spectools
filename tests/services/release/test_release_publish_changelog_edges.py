from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest

from spectools.services.release import changelog as release_changelog
from tests.services.release.publish_helpers import (
    SRC,
    PublishMocks,
    github_repo,
    prior_release,
    prior_releases,
    resolve_commits,
    run_publish,
    spec_file,
    write_spec,
)


def test_changelog_asset_skipped_when_no_prior_release(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    spec_path = write_spec(tmp_path / "agent.yaml", "v0.1.0")
    mocks = PublishMocks()

    run_publish(mocks, tag="agent/v0.1.0", spec=spec_path)

    mocks.generate.assert_not_called()
    mocks.render.assert_not_called()
    mocks.create_release.assert_called_once()
    assert mocks.create_release.call_args.kwargs["body"] == ""
    assets = mocks.create_release.call_args.kwargs["assets"]
    assert len(assets) == 1
    assert assets[0].name == "spec.yaml"
    names = {a.name for a in assets}
    assert "changelog.stable.md" not in names
    assert "changelog.stable.html" not in names
    assert "changelog.latest.md" not in names
    assert "changelog.latest.html" not in names
    assert "skipping changelog generation" in capsys.readouterr().out


def test_changelog_generation_error_aborts_publish(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "cli.yaml", "v0.2.0")
    prev_path = tmp_path / "prev.yaml"
    prev_path.write_text("openapi: 3.0.0\n")
    mocks = PublishMocks(
        generate=mock.MagicMock(
            side_effect=RuntimeError("oasdiff binary not found on PATH")
        ),
        resolve=resolve_commits(
            {"cli/v0.1.0": "oldsha12345abcdef", "cli/v0.2.0": "newsha67890fedcba"}
        ),
    )

    with pytest.raises(RuntimeError, match="oasdiff binary not found"):
        run_publish(
            mocks,
            tag="cli/v0.2.0",
            spec=spec_path,
            baselines=prior_releases(
                stable=prior_release(prev_path, "cli/v0.1.0"),
                latest=prior_release(prev_path, "cli/v0.1.0"),
            ),
        )

    mocks.create_release.assert_not_called()


def test_changelog_second_pair_failure_aborts(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "cli.yaml", "v0.6.0-beta.2")
    stable_prev_path = tmp_path / "prev-stable.yaml"
    stable_prev_path.write_text("openapi: 3.0.0\n")
    latest_prev_path = tmp_path / "prev-latest.yaml"
    latest_prev_path.write_text("openapi: 3.0.0\n")
    mocks = PublishMocks(
        generate=mock.MagicMock(
            side_effect=[None, RuntimeError("oasdiff failed for latest pair")]
        ),
        resolve=resolve_commits(
            {
                "cli/v0.5.1": "stablesha111111111",
                "cli/v0.6.0-beta.1": "latestsha22222222",
                "cli/v0.6.0-beta.2": "newsha67890fedcba",
            }
        ),
    )

    with pytest.raises(RuntimeError, match="oasdiff failed for latest pair"):
        run_publish(
            mocks,
            tag="cli/v0.6.0-beta.2",
            spec=spec_path,
            prerelease=True,
            baselines=prior_releases(
                stable=prior_release(stable_prev_path, "cli/v0.5.1"),
                latest=prior_release(latest_prev_path, "cli/v0.6.0-beta.1"),
            ),
        )

    assert mocks.generate.call_count == 2
    mocks.create_release.assert_not_called()


def test_changelog_html_absent_when_only_md_exists(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "cli.yaml", "v0.2.0")
    changelog_path = tmp_path / "cli.changelog.stable.md"
    changelog_path.write_text("# Title\n\n## API Changes\n\n")
    prev_path = tmp_path / "prev.yaml"
    prev_path.write_text("openapi: 3.0.0\n")
    shared_prior = prior_release(prev_path, "cli/v0.1.0")
    mocks = PublishMocks(
        resolve=resolve_commits(
            {"cli/v0.1.0": "oldsha12345abcdef", "cli/v0.2.0": "newsha67890fedcba"}
        )
    )

    run_publish(
        mocks,
        tag="cli/v0.2.0",
        spec=spec_path,
        baselines=prior_releases(stable=shared_prior, latest=shared_prior),
    )

    mocks.create_release.assert_called_once()
    assets = mocks.create_release.call_args.kwargs["assets"]
    names = {a.name for a in assets}
    assert "changelog.stable.md" in names
    assert "changelog.stable.html" not in names
    assert "changelog.latest.md" not in names
    assert "changelog.latest.html" not in names


@pytest.mark.parametrize(
    ("tag", "prerelease", "baselines", "expected_baseline", "expected_md"),
    [
        pytest.param(
            "cli/v0.6.0",
            False,
            prior_releases(
                stable=prior_release(Path("prev-stable.yaml"), "cli/v0.5.1"),
                latest=prior_release(Path("prev-latest.yaml"), "cli/v0.6.0-beta.1"),
            ),
            prior_release(Path("prev-stable.yaml"), "cli/v0.5.1"),
            "spec.changelog.stable.md",
            id="stable",
        ),
        pytest.param(
            "cli/v0.6.0-beta.2",
            True,
            prior_releases(
                stable=prior_release(Path("prev-stable.yaml"), "cli/v0.5.1"),
                latest=prior_release(Path("prev-latest.yaml"), "cli/v0.6.0-beta.1"),
            ),
            prior_release(Path("prev-latest.yaml"), "cli/v0.6.0-beta.1"),
            "spec.changelog.latest.md",
            id="prerelease",
        ),
        pytest.param(
            "cli/v0.6.0",
            False,
            prior_releases(
                stable=None,
                latest=prior_release(Path("prev-latest.yaml"), "cli/v0.6.0-beta.1"),
            ),
            prior_release(Path("prev-latest.yaml"), "cli/v0.6.0-beta.1"),
            "spec.changelog.latest.md",
            id="first-stable",
        ),
    ],
)
def test_release_body_uses_audience_baseline(
    tag: str,
    prerelease: bool,
    baselines: release_changelog.PriorReleases,
    expected_baseline: release_changelog.PriorRelease,
    expected_md: str,
    tmp_path: Path,
) -> None:
    spec = spec_file(tmp_path, tag.split("/", 1)[1])
    mocks = PublishMocks(
        resolve=resolve_commits(
            {
                "cli/v0.5.1": "stablesha111111111",
                "cli/v0.6.0-beta.1": "latestsha22222222",
                tag: "newsha67890fedcba",
            }
        )
    )
    mocks.render.return_value = "notes body"

    run_publish(mocks, tag=tag, spec=spec, prerelease=prerelease, baselines=baselines)

    mocks.render.assert_called_once_with(
        tag=tag,
        baseline=expected_baseline,
        changelog_md=tmp_path / expected_md,
        src=Path(SRC),
        repo=github_repo(),
    )
    assert mocks.create_release.call_args.kwargs["body"] == "notes body"
