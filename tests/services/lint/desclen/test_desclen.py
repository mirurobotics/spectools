from typing import Final

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.desclen import desclen

_LONG: Final = "x" * 121


def test_check_accepts_description_at_limit() -> None:
    assert _messages({"info": {"description": " " + "x" * 120 + " "}}) == []


def test_check_labels_operations_by_method_and_route() -> None:
    document = {"paths": {"/devices": {"get": {"description": _LONG}}}}
    assert _messages(document) == [
        "Operation GET /devices description is 121 characters (max 120)."
    ]


def test_check_labels_other_nodes_by_pointer() -> None:
    document = {
        "parameters": [{"name": "limit", "description": _LONG}],
        "schemas": {"Device": {"allOf": [{"description": _LONG}]}},
    }
    assert _messages(document) == [
        "#/parameters/limit description is 121 characters (max 120).",
        "#/schemas/Device/allOf/0 description is 121 characters (max 120).",
    ]


def test_check_skips_example_data() -> None:
    long_node = {"description": _LONG}
    document = {
        "example": long_node,
        "properties": {"example": long_node},
    }
    assert _messages(document) == [
        "#/properties/example description is 121 characters (max 120)."
    ]


def test_check_stops_on_cyclic_documents() -> None:
    document: dict[str, object] = {"description": _LONG}
    document["self"] = document
    assert _messages(document) == ["#/ description is 121 characters (max 120)."]


def test_check_walks_shared_nodes_once() -> None:
    shared = {"description": _LONG}
    document = {"first": shared, "second": [shared]}
    assert _messages(document) == ["#/first description is 121 characters (max 120)."]


def _messages(document: object) -> list[str]:
    findings = desclen.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
