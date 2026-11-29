import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.bodyrequired import bodyrequired


@pytest.mark.parametrize("body", [{"required": True}, None, "not a mapping"])
def test_check_accepts_required_or_missing_bodies(body: object) -> None:
    assert _messages({"paths": {"/devices": {"post": {"requestBody": body}}}}) == []


@pytest.mark.parametrize("body", [{}, {"required": False}, {"required": "true"}])
def test_check_reports_optional_operation_body(body: object) -> None:
    operation = {"operationId": "createDevice", "requestBody": body}
    assert _messages({"paths": {"/devices": {"post": operation}}}) == [
        "Operation POST /devices (operationId=createDevice) "
        "has a requestBody without required: true."
    ]


def test_check_reports_optional_webhook_body() -> None:
    webhook = {"operationId": "deployed", "requestBody": {}}
    assert _messages({"webhooks": {"deployed": {"post": webhook}}}) == [
        "Webhook deployed (operationId=deployed) "
        "has a requestBody without required: true."
    ]


def _messages(document: dict[str, object]) -> list[str]:
    findings = bodyrequired.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
