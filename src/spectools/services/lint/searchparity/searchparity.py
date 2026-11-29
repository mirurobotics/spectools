from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Final

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Finding,
    Operation,
    Rule,
    as_mapping,
    component_ref,
    enum_strings,
)

_CONTEXT_SUFFIXES: Final = ("_order_bys", "_list_expansions", "_expansions")
_CONTEXT_SCHEMA_SUFFIXES: Final = ("OrderBy", "ListExpansion", "Expansion")

type _OperationRefs = tuple[str, set[str]]


@dataclass(frozen=True)
class _Index:
    searches: dict[str, set[str]]
    suffixes: dict[str, set[str]]
    contexts: dict[str, set[str]]
    usages: dict[str, set[str]]


def check(spec: CheckInput) -> list[Finding]:
    """Report *Search enum values and *_search_* parameters that don't match."""
    operations = _operation_refs(spec)
    searches = spec.schemas_with_suffix("Search").items()
    index = _Index(
        searches={name: set(enum_strings(schema)) for name, schema in searches},
        suffixes=_search_suffixes(spec),
        contexts=_contexts(spec, operations),
        usages=_usages(operations),
    )
    prefixes = sorted(index.suffixes.keys() | index.contexts.keys())
    return [
        Finding(Rule.SEARCHPARITY, spec.path, message)
        for prefix in prefixes
        for message in _mismatches(index, prefix)
    ]


def _operation_refs(spec: CheckInput) -> list[_OperationRefs]:
    paths = as_mapping(as_mapping(spec.document).get("paths"))
    pairs = [
        (_usage(operation), _operation_parameters(paths, operation))
        for operation in spec.operations()
        if not operation.is_webhook
    ]
    return [(usage, refs) for usage, refs in pairs if refs]


def _usage(operation: Operation) -> str:
    op_id = operation.fields.get("operationId")
    suffix = f" operationId={op_id}" if isinstance(op_id, str) and op_id else ""
    segments = [
        seg
        for seg in operation.route.split("/")
        if seg and not (seg.startswith("{") and seg.endswith("}"))
    ]
    resource = segments[0] if segments else "<unknown>"
    endpoint = f"{operation.method.upper()} {operation.route}"
    return f"resource={resource} endpoint={endpoint}{suffix}"


def _operation_parameters(
    paths: dict[object, object], operation: Operation
) -> set[str]:
    shared = _parameter_refs(paths.get(operation.route))
    return shared | _parameter_refs(operation.fields)


def _parameter_refs(item: object) -> set[str]:
    parameters = as_mapping(item).get("parameters")
    nodes = parameters if isinstance(parameters, list) else []
    targets = [component_ref(node) for node in nodes]
    return {
        target[1]
        for target in targets
        if target is not None and target[0] == "parameters" and target[1]
    }


def _search_suffixes(spec: CheckInput) -> dict[str, set[str]]:
    suffixes: dict[str, set[str]] = {}
    for name in spec.components("parameters"):
        parts = _split_search(str(name))
        if parts is not None:
            suffixes.setdefault(parts[0], set()).add(parts[1])
    return suffixes


def _contexts(
    spec: CheckInput, operations: list[_OperationRefs]
) -> dict[str, set[str]]:
    contexts: dict[str, set[str]] = {}
    pairs = [*_family_pairs(spec), *_operation_pairs(spec, operations)]
    for prefix, schemas in pairs:
        contexts.setdefault(prefix, set()).update(schemas)
    return contexts


def _family_pairs(spec: CheckInput) -> list[tuple[str, set[str]]]:
    pairs: list[tuple[str, set[str]]] = []
    for name, parameter in spec.components("parameters").items():
        prefix = _strip_suffix(str(name), _CONTEXT_SUFFIXES)
        schema = _search_schema(spec, parameter)
        if prefix and schema:
            pairs.append((prefix, {schema}))
    return pairs


def _operation_pairs(
    spec: CheckInput, operations: list[_OperationRefs]
) -> list[tuple[str, set[str]]]:
    parameters = spec.components("parameters")
    pairs: list[tuple[str, set[str]]] = []
    for _usage_text, refs in operations:
        parts = [found for ref in refs if (found := _split_search(ref))]
        prefixes = {prefix for prefix, _suffix in parts}
        schemas = {
            schema
            for ref in refs
            if (schema := _search_schema(spec, parameters.get(ref)))
        }
        if prefixes and schemas and (len(prefixes) == 1 or len(schemas) == 1):
            pairs.extend((prefix, schemas) for prefix in prefixes)
    return pairs


def _split_search(name: str) -> tuple[str, str] | None:
    prefix, found, suffix = name.partition("_search_")
    return (prefix, suffix) if found and prefix and suffix else None


def _search_schema(spec: CheckInput, parameter: object) -> str:
    schema = as_mapping(as_mapping(parameter).get("schema"))
    node = schema if isinstance(schema.get("$ref"), str) else schema.get("items")
    target = component_ref(node)
    if target is None or target[0] != "schemas":
        return ""
    base = _strip_suffix(target[1], _CONTEXT_SCHEMA_SUFFIXES)
    search = f"{base}Search"
    return search if base and search in spec.components("schemas") else ""


def _strip_suffix(name: str, suffixes: tuple[str, ...]) -> str:
    stripped = (name.removesuffix(end) for end in suffixes if name.endswith(end))
    return next(stripped, "")


def _usages(operations: list[_OperationRefs]) -> dict[str, set[str]]:
    usages: dict[str, set[str]] = {}
    for usage, refs in operations:
        for ref in refs:
            usages.setdefault(ref, set()).add(usage)
    return usages


def _mismatches(index: _Index, prefix: str) -> list[str]:
    suffixes = index.suffixes.get(prefix, set())
    names = _schema_names(index, prefix, suffixes)
    values = {value for name in names for value in index.searches.get(name, set())}
    messages: list[str] = []
    if missing := sorted(values - suffixes):
        details = [
            f"{value} (schemas: {_sources(index, names, value)})" for value in missing
        ]
        messages.append(
            "Search enum values are missing matching *_search_ parameters: "
            f"{details}; parameter prefix: {prefix}"
        )
    if stale := sorted(suffixes - values):
        details = [_stale(index, prefix, value) for value in stale]
        messages.append(
            "Search parameters are missing matching *Search enum values: "
            f"{details}; checked *Search schemas: {names or ['<none>']}; "
            f"parameter prefix: {prefix}"
        )
    return messages


def _schema_names(index: _Index, prefix: str, suffixes: set[str]) -> list[str]:
    if schemas := index.contexts.get(prefix):
        return sorted(schemas)
    scored = [
        ((len(suffixes & values), _similarity(prefix, name)), name)
        for name, values in index.searches.items()
        if suffixes & values
    ]
    if not scored:
        return []
    best = max(scored)[0]
    winners = [name for score, name in scored if score == best]
    return winners if len(winners) == 1 else []


def _similarity(prefix: str, schema: str) -> float:
    left = "".join(char for char in prefix.lower() if char.isalnum())
    base = schema.removesuffix("Search").lower()
    right = "".join(char for char in base if char.isalnum())
    return SequenceMatcher(None, left, right).ratio()


def _sources(index: _Index, names: list[str], value: str) -> list[str]:
    return [name for name in names if value in index.searches.get(name, set())]


def _stale(index: _Index, prefix: str, value: str) -> str:
    parameter = f"{prefix}_search_{value}"
    used_by = sorted(index.usages.get(parameter, set()))
    usage = used_by or ["<unreferenced component parameter>"]
    return f"{value} (parameters: {[parameter]}; used by: {usage})"
