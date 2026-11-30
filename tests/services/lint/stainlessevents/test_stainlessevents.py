import pytest

from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.stainlessevents import stainlessevents


@pytest.mark.parametrize(
    "config", [None, {}, {"resources": {}}, {"resources": {"events": []}}]
)
def test_check_skips_configs_without_events(config: object) -> None:
    assert _messages(config) == []


def test_check_reports_events_on_one_side() -> None:
    models = {
        "added": "#/components/schemas/DeviceAddedEvent",
        "gone": "#/components/schemas/DeviceGoneEvent",
        "envelope": "#/components/schemas/Event",
        "other": "#/components/schemas/Device",
        "bad": 3,
    }
    assert _messages({"resources": {"events": {"models": models}}}) == [
        "Event model 'DeviceGoneEvent' is in Stainless config but not in OpenAPI spec",
        "Event schema 'DeviceSetEvent' is in OpenAPI spec but not in Stainless config",
    ]


def _messages(config: object) -> list[str]:
    schemas: dict[str, object] = {
        "Event": {},
        "DeviceAddedEvent": {},
        "DeviceSetEvent": {},
    }
    spec = CheckInput("spec.yaml", {"components": {"schemas": schemas}}, config)
    return [finding.message for finding in stainlessevents.check(spec)]
