import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.summarylen import summarylen


@pytest.mark.parametrize("summary", ["List devices", "Get", None, 3])
def test_check_accepts_short_or_missing_summaries(summary: object) -> None:
    assert _messages({"paths": {"/devices": {"get": {"summary": summary}}}}) == []


def test_check_reports_long_operation_summary() -> None:
    operation = {"operationId": "listDevices", "summary": "List all devices"}
    assert _messages({"paths": {"/devices": {"get": operation}}}) == [
        "Operation GET /devices (operationId=listDevices) summary is 3 words "
        '(max 2): "List all devices"'
    ]


def test_check_reports_long_webhook_summary() -> None:
    webhook = {"operationId": "deployed", "summary": "Deployment was deployed"}
    assert _messages({"webhooks": {"deployed": {"post": webhook}}}) == [
        "Webhook deployed (operationId=deployed) summary is 3 words "
        '(max 2): "Deployment was deployed"'
    ]


def _messages(document: dict[str, object]) -> list[str]:
    findings = summarylen.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
