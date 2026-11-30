import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.queryexample import queryexample


@pytest.mark.parametrize(
    "parameter",
    [
        {"name": "q", "in": "query", "example": "a"},
        {"name": "q", "in": "query", "example": None},
        {"name": "q", "in": "query", "schema": {"example": "a"}},
        {"name": "q", "in": "query", "x-miru-example-exempt": True},
    ],
)
def test_check_accepts_examples_and_exemptions(parameter: object) -> None:
    assert _messages(parameter) == []


@pytest.mark.parametrize(
    "parameter",
    [
        {"name": "q", "in": "query"},
        {"name": "q", "in": "query", "schema": {"type": "string"}},
        {"name": "q", "in": "query", "x-miru-example-exempt": "true"},
    ],
)
def test_check_reports_parameters_without_example(parameter: object) -> None:
    assert _messages(parameter) == [
        "Query parameter q used by GET /devices does not define example or "
        "schema.example; add one or set x-miru-example-exempt: true."
    ]


def _messages(parameter: object) -> list[str]:
    operation = {"parameters": [parameter]}
    document = {"paths": {"/devices": {"get": operation}}}
    findings = queryexample.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
