from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.scopesrequired import scopesrequired


def test_check_skips_specs_without_scopes() -> None:
    assert _messages({"paths": {"/devices": {"get": {"operationId": "x"}}}}) == []


def test_check_reports_operations_without_scopes() -> None:
    item: dict[str, object] = {
        "get": {"x-scopes": []},
        "post": {"operationId": "createDevice"},
    }
    webhooks = {"deployed": {"post": {"operationId": "deployed"}}}
    assert _messages({"paths": {"/devices": item}, "webhooks": webhooks}) == [
        "Operation POST /devices (operationId=createDevice) "
        "is missing the x-scopes extension."
    ]


def test_check_ignores_webhook_scopes() -> None:
    document: dict[str, object] = {
        "paths": {"/devices": {"get": {"operationId": "x"}}},
        "webhooks": {"deployed": {"post": {"x-scopes": []}}},
    }
    assert _messages(document) == []


def _messages(document: object) -> list[str]:
    findings = scopesrequired.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
