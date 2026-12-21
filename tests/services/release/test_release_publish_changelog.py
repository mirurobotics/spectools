from __future__ import annotations

from pathlib import Path

from spectools.services.release import publish as release_publish
from spectools.services.release.changelog import Comparison
from tests.services.release.publish_helpers import (
    PublishMocks,
    prior_release,
    prior_releases,
    resolve_commits,
    run_publish,
    write_spec,
)


def test_changelog_assets_for_distinct_baselines(tmp_path: Path) -> None:
    mocks = _publish_distinct_baselines(tmp_path)

    spec_path = tmp_path / "cli.yaml"
    stable_md = tmp_path / "cli.changelog.stable.md"
    latest_md = tmp_path / "cli.changelog.latest.md"
    assert mocks.generate.call_count == 2
    calls_by_out = {
        call.kwargs["out"]: call.kwargs for call in mocks.generate.call_args_list
    }
    assert calls_by_out[stable_md] == _generate_call(
        tmp_path / "prev-stable.yaml", spec_path, stable_md, "cli/v0.5.1"
    )
    assert calls_by_out[latest_md] == _generate_call(
        tmp_path / "prev-latest.yaml", spec_path, latest_md, "cli/v0.6.0-beta.1"
    )
    mocks.create_release.assert_called_once()
    assets = mocks.create_release.call_args.kwargs["assets"]
    names = {a.name for a in assets}
    assert names == {
        "spec.yaml",
        "changelog.stable.md",
        "changelog.stable.html",
        "changelog.latest.md",
        "changelog.latest.html",
    }
    assert "changelog.md" not in names
    assert "changelog.html" not in names
    assert assets[1:] == [
        release_publish.Asset(stable_md, "changelog.stable.md", "text/markdown"),
        release_publish.Asset(
            stable_md.with_suffix(".html"), "changelog.stable.html", "text/html"
        ),
        release_publish.Asset(latest_md, "changelog.latest.md", "text/markdown"),
        release_publish.Asset(
            latest_md.with_suffix(".html"), "changelog.latest.html", "text/html"
        ),
    ]


def _publish_distinct_baselines(tmp_path: Path) -> PublishMocks:
    spec_path = write_spec(tmp_path / "cli.yaml", "v0.6.0-beta.2")
    _write_changelogs(tmp_path, "stable")
    _write_changelogs(tmp_path, "latest")
    stable_prev_path = _write_prior_spec(tmp_path / "prev-stable.yaml")
    latest_prev_path = _write_prior_spec(tmp_path / "prev-latest.yaml")
    mocks = PublishMocks(
        resolve=resolve_commits(
            {
                "cli/v0.5.1": "stablesha111111111",
                "cli/v0.6.0-beta.1": "latestsha22222222",
                "cli/v0.6.0-beta.2": "newsha67890fedcba",
            }
        )
    )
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
    return mocks


def _generate_call(
    old_spec: Path, new_spec: Path, out: Path, old_tag: str
) -> dict[str, object]:
    old_commits = {
        "cli/v0.5.1": "stablesha111111111",
        "cli/v0.6.0-beta.1": "latestsha22222222",
    }
    return {
        "old_spec": old_spec,
        "new_spec": new_spec,
        "out": out,
        "comparison": Comparison(
            old_tag=old_tag,
            new_tag="cli/v0.6.0-beta.2",
            old_commit=old_commits[old_tag],
            new_commit="newsha67890fedcba",
        ),
    }


def test_changelog_collapsed_baselines_emit_two_files(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "cli.yaml", "v0.5.2")
    stable_md, _ = _write_changelogs(tmp_path, "stable")
    latest_md, _ = _write_changelogs(tmp_path, "latest")
    shared_prior = prior_release(
        _write_prior_spec(tmp_path / "prev-shared.yaml"), "cli/v0.5.1"
    )
    mocks = PublishMocks(
        resolve=resolve_commits(
            {"cli/v0.5.1": "stablesha111111111", "cli/v0.5.2": "newsha67890fedcba"}
        )
    )

    run_publish(
        mocks,
        tag="cli/v0.5.2",
        spec=spec_path,
        baselines=prior_releases(stable=shared_prior, latest=shared_prior),
    )

    assert mocks.generate.call_count == 2
    outs = [call.kwargs["out"] for call in mocks.generate.call_args_list]
    assert outs == [stable_md, latest_md]
    resolve_calls = [call.kwargs["tag"] for call in mocks.resolve.call_args_list]
    assert resolve_calls.count("cli/v0.5.1") == 1
    assert resolve_calls.count("cli/v0.5.2") == 1
    assert len(resolve_calls) == 2
    mocks.create_release.assert_called_once()
    assets = mocks.create_release.call_args.kwargs["assets"]
    names = {a.name for a in assets}
    assert names == {
        "spec.yaml",
        "changelog.stable.md",
        "changelog.stable.html",
        "changelog.latest.md",
        "changelog.latest.html",
    }


def test_changelog_first_stable_after_prereleases(tmp_path: Path) -> None:
    spec_path = write_spec(tmp_path / "cli.yaml", "v0.1.0")
    latest_md, _ = _write_changelogs(tmp_path, "latest")
    prev_path = _write_prior_spec(tmp_path / "prev-latest.yaml")
    mocks = PublishMocks(
        resolve=resolve_commits(
            {"cli/v0.1.0-beta.2": "betasha111111111", "cli/v0.1.0": "newsha67890fedcba"}
        )
    )

    run_publish(
        mocks,
        tag="cli/v0.1.0",
        spec=spec_path,
        baselines=prior_releases(
            stable=None, latest=prior_release(prev_path, "cli/v0.1.0-beta.2")
        ),
    )

    mocks.generate.assert_called_once()
    gen_kwargs = mocks.generate.call_args.kwargs
    assert gen_kwargs["out"] == latest_md
    assert gen_kwargs["comparison"].old_tag == "cli/v0.1.0-beta.2"
    assert gen_kwargs["comparison"].old_commit == "betasha111111111"
    mocks.create_release.assert_called_once()
    assets = mocks.create_release.call_args.kwargs["assets"]
    names = {a.name for a in assets}
    assert "changelog.latest.md" in names
    assert "changelog.latest.html" in names
    assert "changelog.stable.md" not in names
    assert "changelog.stable.html" not in names


def _write_changelogs(directory: Path, baseline: str) -> list[Path]:
    md_path = directory / f"cli.changelog.{baseline}.md"
    md_path.write_text(f"# {baseline} diff\n\n## API Changes\n\n")
    html_path = directory / f"cli.changelog.{baseline}.html"
    html_path.write_text(f"<html><body>{baseline} diff</body></html>")
    return [md_path, html_path]


def _write_prior_spec(path: Path) -> Path:
    path.write_text("openapi: 3.0.0\n")
    return path
