from typing import Final

import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.varnameparity import varnameparity

_ARRAYS: Final = "enum and x-enum-varnames must both be arrays."
_LENGTH: Final = "enum and x-enum-varnames must have equal length."
_UNIQUE: Final = "x-enum-varnames values must be unique."
_NON_EMPTY: Final = "x-enum-varnames must only contain non-empty strings."


@pytest.mark.parametrize(
    ("schema", "expected"),
    [
        ({"enum": ["a", "b"], "x-enum-varnames": ["A", "B"]}, []),
        ({"enum": ["a"]}, []),
        ({"enum": ["a"], "x-enum-varnames": "A"}, [_ARRAYS]),
        ({"enum": "a", "x-enum-varnames": ["A"]}, [_ARRAYS]),
        ({"enum": ["a", "b"], "x-enum-varnames": ["A"]}, [_LENGTH]),
        ({"enum": ["a", "b"], "x-enum-varnames": [" ", " "]}, [_UNIQUE, _NON_EMPTY]),
        ({"enum": ["a"], "x-enum-varnames": [1]}, [_NON_EMPTY]),
        ({"enum": ["a"], "x-enum-varnames": [["A"]]}, [_NON_EMPTY]),
    ],
)
def test_check_reports_varname_problems(
    schema: dict[str, object], expected: list[str]
) -> None:
    assert _messages(schema) == expected


def test_check_finds_enums_nested_in_maps_and_lists() -> None:
    bad = {"enum": ["a"], "x-enum-varnames": "A"}
    document = {"components": {"schemas": {"Kind": {"allOf": [bad]}}}}
    assert _messages(document) == [_ARRAYS]


def test_check_ignores_scalar_document() -> None:
    assert _messages("not a mapping") == []


def test_check_stops_on_cyclic_documents() -> None:
    document: dict[str, object] = {"enum": ["a"], "x-enum-varnames": "A"}
    document["self"] = document
    assert _messages(document) == [_ARRAYS]


def _messages(document: object) -> list[str]:
    findings = varnameparity.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
