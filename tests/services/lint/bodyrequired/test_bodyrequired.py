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


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        ("#/components/requestBodies/Required", 0),
        ("#/components/requestBodies/Optional", 1),
        ("#/missing", 0),
        ("#/components/requestBodies/Alias", 0),
    ],
)
def test_check_resolves_referenced_bodies(ref: str, expected: int) -> None:
    bodies = {
        "Required": {"required": True},
        "Optional": {"content": {}},
        "Alias": {"$ref": "#/components/requestBodies/Required"},
    }
    document = {
        "paths": {"/devices": {"post": {"requestBody": {"$ref": ref}}}},
        "components": {"requestBodies": bodies},
    }
    assert len(_messages(document)) == expected


def test_check_reports_optional_webhook_body() -> None:
    webhook = {"operationId": "deployed", "requestBody": {}}
    assert _messages({"webhooks": {"deployed": {"post": webhook}}}) == [
        "Webhook deployed (operationId=deployed) "
        "has a requestBody without required: true."
    ]


def _messages(document: object) -> list[str]:
    findings = bodyrequired.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
