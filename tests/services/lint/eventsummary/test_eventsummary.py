import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.eventsummary import eventsummary


@pytest.mark.parametrize("schema", [{}, {"x-summary": "  "}, {"x-summary": 1}])
def test_check_reports_event_without_summary(schema: object) -> None:
    assert _messages({"DeviceEvent": schema}) == [
        "Event data schema 'DeviceEvent' is missing a non-empty x-summary."
    ]


@pytest.mark.parametrize(
    "schemas",
    [
        {"DeviceEvent": {"x-summary": "Device changed"}},
        {"Event": {}},
        {"DeviceEvent": "bad"},
        {"EventLog": {}},
    ],
)
def test_check_accepts_summaries_and_other_schemas(schemas: object) -> None:
    assert _messages(schemas) == []


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = eventsummary.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
