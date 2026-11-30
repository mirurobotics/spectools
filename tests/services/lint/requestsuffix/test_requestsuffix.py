import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.requestsuffix import requestsuffix


@pytest.mark.parametrize(
    "body",
    [
        {"$ref": "#/components/requestBodies/CreateDevice"},
        {
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/Device"}},
            },
        },
    ],
)
def test_check_reports_schema_without_suffix(body: object) -> None:
    assert _messages(body) == [
        "Operation POST /devices (operationId=createDevice) references requestBody "
        "schema 'Device' which does not end with an approved suffix (Request, Event)."
    ]


@pytest.mark.parametrize(
    "schema",
    [
        {"$ref": "#/components/schemas/CreateDeviceRequest"},
        {"$ref": "#/components/schemas/DeviceEvent"},
        {"$ref": "#/components/parameters/Device"},
        {"type": "object"},
    ],
)
def test_check_accepts_suffixes_and_inline_schemas(schema: object) -> None:
    assert _messages({"content": {"application/json": {"schema": schema}}}) == []


def test_check_needs_suffix_at_end_of_name() -> None:
    schema = {"$ref": "#/components/schemas/RequestLog"}
    found = _messages({"content": {"application/json": {"schema": schema}}})
    assert [message.split("'")[1] for message in found] == ["RequestLog"]


def test_check_skips_webhook_bodies() -> None:
    schema = {"$ref": "#/components/schemas/Device"}
    body = {"content": {"application/json": {"schema": schema}}}
    document = {"webhooks": {"deployed": {"post": {"requestBody": body}}}}
    assert requestsuffix.check(CheckInput("spec.yaml", document)) == []


def test_check_reads_json_bodies_only() -> None:
    schema = {"$ref": "#/components/schemas/Device"}
    assert _messages({"content": {"text/plain": {"schema": schema}}}) == []


def _messages(body: object) -> list[str]:
    operation = {"operationId": "createDevice", "requestBody": body}
    content = {"application/json": {"schema": {"$ref": "#/components/schemas/Device"}}}
    document = {
        "paths": {"/devices": {"post": operation}},
        "components": {"requestBodies": {"CreateDevice": {"content": content}}},
    }
    findings = requestsuffix.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
