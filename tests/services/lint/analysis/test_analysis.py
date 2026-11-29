from spectools.services.lint.analysis.analysis import Finding, Rule


def test_finding_formats_as_error_line() -> None:
    finding = Finding(Rule.VARNAMEPARITY, "spec.yaml", "Bad.")
    assert str(finding) == "ERROR MIRU006_ENUM_VARNAME_PARITY spec.yaml :: Bad."


def test_finding_sort_key_orders_by_path_rule_message() -> None:
    finding = Finding(Rule.INVALIDINPUT, "spec.yaml", "Bad.")
    assert finding.sort_key() == ("spec.yaml", "MIRU000_INVALID_INPUT", "Bad.")
