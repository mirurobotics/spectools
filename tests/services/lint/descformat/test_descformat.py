import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.descformat import descformat


@pytest.mark.parametrize(
    "description", ["Maximum results.", "  Padded.  ", None, "", "   ", 3]
)
def test_check_accepts_sentences_and_missing(
    description: object,
) -> None:
    assert _messages(description) == []


@pytest.mark.parametrize("description", ["maximum results.", "Maximum results"])
def test_check_reports_misformatted_description(description: str) -> None:
    assert _messages(description) == [
        "Component parameter Limit description must start with a capital letter "
        "and end with a period."
    ]


def _messages(description: object) -> list[str]:
    document = {"components": {"parameters": {"Limit": {"description": description}}}}
    findings = descformat.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
