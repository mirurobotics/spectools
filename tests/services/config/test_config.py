from pathlib import Path

import pytest

from spectools.services.config.config import (
    Config,
    InvalidInputError,
    Release,
    Spec,
    load_yaml,
    read_config,
)


def test_read_config_resolves_paths_against_config(tmp_path: Path) -> None:
    (tmp_path / "spectools.yaml").write_text(
        "specs:\n  - path: apis/kinds.yaml\n"
        "  - path: apis/cli/spec.yaml\n    stainless: cli.yml\n",
        encoding="utf-8",
    )
    assert read_config(tmp_path) == Config(
        None,
        [
            Spec(tmp_path / "apis/kinds.yaml", None, None),
            Spec(tmp_path / "apis/cli/spec.yaml", tmp_path / "cli.yml", None),
        ],
    )


def test_read_config_reads_releases_and_repository(tmp_path: Path) -> None:
    (tmp_path / "spectools.yaml").write_text(
        "repository: example/apis\n"
        "audiences: {cli: semver, platform: date-train}\n"
        "specs:\n"
        "  - path: cli.yaml\n"
        "    release: {name: cli}\n"
        "  - path: hooks.yaml\n"
        "    release: {name: hooks, audience: platform}\n",
        encoding="utf-8",
    )
    assert read_config(tmp_path) == Config(
        "example/apis",
        [
            Spec(tmp_path / "cli.yaml", None, Release("cli", "cli", semver=True)),
            Spec(
                tmp_path / "hooks.yaml",
                None,
                Release("hooks", "platform", semver=False),
            ),
        ],
    )


@pytest.mark.parametrize(
    "text",
    [
        "specs: []\n",
        "specs:\n  - path: a.yaml\nextra: 1\n",
        "specs:\n  - path: /abs.yaml\n",
        "specs:\n  - path: a.yaml\n    stainless: ''\n",
        "specs:\n  - path: a.yaml\nrepository: 1\n",
        "specs:\n  - path: a.yaml\nrepository: example\n",
        "specs:\n  - path: a.yaml\nrepository: example/apis/extra\n",
        "specs:\n  - path: a.yaml\n    release: {name: a}\n",
        "audiences: {a: semver}\nspecs:\n  - path: a.yaml\n"
        "    release: {audience: a}\n",
        "audiences: {a: semver}\nspecs:\n  - path: a.yaml\n    release: {name: ''}\n",
        "audiences: {a: semver}\nspecs:\n  - path: a.yaml\n"
        "    release: {name: a, versioning: semver}\n",
        "audiences: {a: calver}\nspecs:\n  - path: a.yaml\n    release: {name: a}\n",
        "audiences: [a]\nspecs:\n  - path: a.yaml\n",
        "audiences: {a: semver}\nspecs:\n  - path: a.yaml\n"
        "    release: {name: ../x, audience: a}\n",
        "audiences: {a/b: semver}\nspecs:\n  - path: a.yaml\n"
        "    release: {name: a, audience: a/b}\n",
        "audiences: {a: semver}\nspecs:\n  - path: a.yaml\n    release: {name: a}\n"
        "  - path: b.yaml\n    release: {name: a}\n",
    ],
)
def test_read_config_rejects_bad_config(tmp_path: Path, text: str) -> None:
    config = tmp_path / "spectools.yaml"
    config.write_text(text, encoding="utf-8")
    with pytest.raises(InvalidInputError) as excinfo:
        read_config(tmp_path)
    assert excinfo.value.path == config
    assert excinfo.value.message.startswith("Must hold specs")


def test_load_yaml_reads_empty_file_as_mapping(tmp_path: Path) -> None:
    file = tmp_path / "empty.yaml"
    file.write_text("", encoding="utf-8")
    assert load_yaml(file) == {}


def test_load_yaml_rejects_missing_file(tmp_path: Path) -> None:
    file = tmp_path / "missing.yaml"
    with pytest.raises(InvalidInputError) as excinfo:
        load_yaml(file)
    assert excinfo.value.path == file
    assert excinfo.value.message == "File does not exist."


def test_load_yaml_rejects_unparsable_file(tmp_path: Path) -> None:
    file = tmp_path / "bad.yaml"
    file.write_text("specs: [unclosed\n", encoding="utf-8")
    with pytest.raises(InvalidInputError) as excinfo:
        load_yaml(file)
    assert excinfo.value.path == file
    assert excinfo.value.message.startswith("Failed to parse YAML:")
