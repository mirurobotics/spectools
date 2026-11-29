import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.versionheader import versionheader


def test_check_skips_specs_without_the_header() -> None:
    document = {
        "paths": {"/devices": {"get": {"operationId": "listDevices"}}},
        "components": {"parameters": {"Limit": {"name": "limit", "in": "query"}}},
    }
    assert versionheader.check(CheckInput("spec.yaml", document)) == []


def test_check_skips_webhooks() -> None:
    assert _messages({"webhooks": {"deployed": {"post": {"operationId": "x"}}}}) == []


@pytest.mark.parametrize(
    "item",
    [
        {"get": {"parameters": [{"name": "Miru-Version"}]}},
        {"parameters": [{"$ref": "#/components/parameters/MiruVersion"}], "get": {}},
    ],
)
def test_check_accepts_header_at_either_level(item: object) -> None:
    assert _messages({"paths": {"/devices": item}}) == []


@pytest.mark.parametrize(
    "parameters",
    [None, [{"name": "Other"}], [{"$ref": "#/components/parameters/Missing"}]],
)
def test_check_reports_operations_without_header(parameters: object) -> None:
    operation = {"operationId": "listDevices", "parameters": parameters}
    assert _messages({"paths": {"/devices": {"get": operation}}}) == [
        "Operation GET /devices (operationId=listDevices) "
        "is missing the Miru-Version header parameter."
    ]


def _messages(document: dict[str, object]) -> list[str]:
    header = {"name": "Miru-Version", "in": "header"}
    components = {"parameters": {"MiruVersion": header}}
    spec = CheckInput("spec.yaml", {**document, "components": components})
    return [finding.message for finding in versionheader.check(spec)]
