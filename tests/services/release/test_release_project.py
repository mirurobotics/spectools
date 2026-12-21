from pathlib import Path

import pytest

from spectools.services.release.models import ReleaseTarget
from spectools.services.release.project import Project, load_project


def test_load_project_reads_release_targets(tmp_path: Path) -> None:
    (tmp_path / "spectools.yaml").write_text(
        "repository: example/apis\n"
        "specs:\n"
        "  - path: apis/kinds.yaml\n"
        "  - path: apis/cli.yaml\n"
        "    stainless: stainless/cli.yml\n"
        "    release: {name: cli, audience: cli, versioning: semver}\n"
        "  - path: apis/hooks.yaml\n"
        "    release: {name: hooks, audience: platform, versioning: date-train}\n",
        encoding="utf-8",
    )
    assert load_project(tmp_path) == Project(
        "example/apis",
        (
            ReleaseTarget(
                name="cli",
                audience="cli",
                src=Path("apis/cli.yaml"),
                stainless=Path("stainless/cli.yml"),
                semver=True,
            ),
            ReleaseTarget(
                name="hooks",
                audience="platform",
                src=Path("apis/hooks.yaml"),
                stainless=None,
                semver=False,
            ),
        ),
    )


def test_load_project_requires_repository(tmp_path: Path) -> None:
    (tmp_path / "spectools.yaml").write_text(
        "specs:\n  - path: a.yaml\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="must set repository"):
        load_project(tmp_path)


def test_load_project_reports_bad_config(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"spectools\.yaml: File does not exist\."):
        load_project(tmp_path)


def test_target_finds_spec_by_name() -> None:
    target = ReleaseTarget(
        name="cli",
        audience="cli",
        src=Path("apis/cli.yaml"),
        stainless=None,
        semver=True,
    )
    project = Project("example/apis", (target,))
    assert project.target(Path("build/dist/cli.yaml")) == target
    with pytest.raises(ValueError, match=r"No build target publishes 'other\.yaml'"):
        project.target(Path("build/dist/other.yaml"))
