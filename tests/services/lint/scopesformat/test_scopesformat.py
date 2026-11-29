import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.scopesformat import scopesformat


@pytest.mark.parametrize(
    "scopes",
    [
        None,
        [],
        [{"slug": "devices:read", "required": True}],
        [{"slug": "devices:read", "required": False, "condition": "When asked."}],
    ],
)
def test_check_accepts_valid_scopes(scopes: object) -> None:
    assert _messages(scopes) == []


@pytest.mark.parametrize(
    ("entry", "problem"),
    [
        ("devices:read", " must be a struct with 'slug' and 'required', got str."),
        ({"slug": "a"}, " missing keys: ['required']."),
        (
            {"required": True, "other": 1},
            " missing keys: ['slug'], extra keys: ['other'].",
        ),
        ({"slug": 1, "required": True}, ".slug must be a string."),
        ({"slug": "a", "required": "yes"}, ".required must be a boolean."),
        (
            {"slug": "a", "required": True, "condition": "When asked."},
            " must not have 'condition' when required is true.",
        ),
        (
            {"slug": "a", "required": False},
            " requires a non-empty 'condition' when required is false.",
        ),
        (
            {"slug": "a", "required": False, "condition": 1},
            " requires a non-empty 'condition' when required is false.",
        ),
        (
            {"slug": "a", "required": False, "condition": " "},
            " requires a non-empty 'condition' when required is false.",
        ),
        (
            {"slug": "a", "required": False, "condition": "when asked."},
            ".condition must start with a capital letter and end with a period.",
        ),
        (
            {"slug": "a", "required": False, "condition": "When asked"},
            ".condition must start with a capital letter and end with a period.",
        ),
    ],
)
def test_check_reports_malformed_entry(entry: object, problem: str) -> None:
    assert _messages([entry]) == [
        f"Operation GET /devices (operationId=listDevices) x-scopes[0]{problem}"
    ]


def test_check_skips_webhooks() -> None:
    document = {"webhooks": {"deployed": {"post": {"x-scopes": ["bad"]}}}}
    assert scopesformat.check(CheckInput("spec.yaml", document)) == []


def test_check_reports_each_problem_at_its_index() -> None:
    valid = {"slug": "a", "required": True}
    prefix = "Operation GET /devices (operationId=listDevices) x-scopes[1]"
    assert _messages([valid, {"slug": 1, "required": "yes"}]) == [
        f"{prefix}.slug must be a string.",
        f"{prefix}.required must be a boolean.",
    ]


def _messages(scopes: object) -> list[str]:
    operation = {"operationId": "listDevices", "x-scopes": scopes}
    document = {"paths": {"/devices": {"get": operation}}}
    findings = scopesformat.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
