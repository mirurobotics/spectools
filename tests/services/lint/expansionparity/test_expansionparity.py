from spectools.services.lint.analysis.analysis import CheckInput
from spectools.services.lint.expansionparity import expansionparity


def test_check_accepts_matching_enums() -> None:
    schemas: dict[str, object] = {
        "ItemExpansion": {"enum": ["author"]},
        "ItemListExpansion": {"enum": ["author", "total_count"]},
        "TagListExpansion": {"enum": ["total_count"]},
        "UserExpansion": {"enum": ["team"]},
    }
    assert _messages(schemas) == []


def test_check_reports_values_missing_on_each_side() -> None:
    schemas: dict[str, object] = {
        "ItemExpansion": {"enum": ["author", "owner"]},
        "ItemListExpansion": {"enum": ["author", "tags", "total_count"]},
    }
    assert _messages(schemas) == [
        "ItemListExpansion is missing values from ItemExpansion: ['owner']",
        "ItemExpansion is missing values present in ItemListExpansion "
        "(excluding total_count): ['tags']",
    ]


def test_check_reports_list_without_single() -> None:
    schemas: dict[str, object] = {
        "ItemListExpansion": {"enum": ["author", "total_count"]}
    }
    assert _messages(schemas) == [
        "ItemListExpansion has non-total_count values but ItemExpansion is "
        "missing: ['author']"
    ]


def _messages(schemas: object) -> list[str]:
    document = {"components": {"schemas": schemas}}
    findings = expansionparity.check(CheckInput("spec.yaml", document))
    return [finding.message for finding in findings]
