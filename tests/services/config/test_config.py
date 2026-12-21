from pathlib import Path

import pytest

from spectools.services.config.config import (
    InvalidInputError,
    Spec,
    load_yaml,
    read_specs,
)


def test_read_specs_resolves_paths_against_config(tmp_path: Path) -> None:
    (tmp_path / "spectools.yaml").write_text(
        "specs:\n  - path: apis/kinds.yaml\n"
        "  - path: apis/cli/spec.yaml\n    stainless: cli.yml\n",
        encoding="utf-8",
    )
    assert read_specs(tmp_path) == [
        Spec(tmp_path / "apis/kinds.yaml", None),
        Spec(tmp_path / "apis/cli/spec.yaml", tmp_path / "cli.yml"),
    ]


def test_read_specs_rejects_bad_config(tmp_path: Path) -> None:
    config = tmp_path / "spectools.yaml"
    config.write_text("specs: []\n", encoding="utf-8")
    with pytest.raises(InvalidInputError) as excinfo:
        read_specs(tmp_path)
    assert excinfo.value.path == config
    assert excinfo.value.message.startswith("Must hold only specs")


def test_load_yaml_reads_empty_file_as_mapping(tmp_path: Path) -> None:
    file = tmp_path / "empty.yaml"
    file.write_text("", encoding="utf-8")
    assert load_yaml(file) == {}


def test_load_yaml_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InvalidInputError) as excinfo:
        load_yaml(tmp_path / "missing.yaml")
    assert excinfo.value.message == "File does not exist."


def test_load_yaml_rejects_unparsable_file(tmp_path: Path) -> None:
    file = tmp_path / "bad.yaml"
    file.write_text("specs: [unclosed\n", encoding="utf-8")
    with pytest.raises(InvalidInputError) as excinfo:
        load_yaml(file)
    assert excinfo.value.message.startswith("Failed to parse YAML:")
