import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.descrequired import descrequired


@pytest.mark.parametrize("description", [None, "", "   ", 3])
def test_check_reports_missing_description(description: object) -> None:
    assert _messages(description) == [
        "Component parameter Limit is missing a description."
    ]


def test_check_accepts_description() -> None:
    assert _messages("Maximum results.") == []


def test_check_covers_webhooks() -> None:
    document = {"webhooks": {"deployed": {"post": {"operationId": "deployed"}}}}
    findings = descrequired.check(CheckInput("spec.yaml", document))
    assert [finding.message for finding in findings] == [
        "Webhook deployed (operationId=deployed) is missing a description."
    ]


def _messages(description: object) -> list[str]:
    document = {"components": {"parameters": {"Limit": {"description": description}}}}
    findings = descrequired.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
