from dataclasses import dataclass
from enum import StrEnum
from typing import Final, Self

_METHODS: Final = ("get", "put", "post", "delete", "options", "head", "patch", "trace")
ORDER_BY_DIRECTIONS: Final = frozenset(("asc", "desc"))
TOTAL_COUNT: Final = "total_count"


class Rule(StrEnum):
    """A spec lint rule ID."""

    INVALIDINPUT = "MIRU000_INVALID_INPUT"
    ORDERBYDEFAULT = "MIRU001_ORDER_BY_DEFAULT_REQUIRED"
    EXPANSIONPARITY = "MIRU002_EXPANSION_LIST_CONGRUENCE"
    SEARCHPARITY = "MIRU005_SEARCH_ENUM_PARAMETER_PARITY"
    VARNAMEPARITY = "MIRU006_ENUM_VARNAME_PARITY"
    ORDERBYPAIRS = "MIRU007_ORDER_BY_PAIR_COMPLETENESS"
    ORDERBYFORMAT = "MIRU008_ORDER_BY_VALUE_FORMAT"
    EXPANSIONPROPS = "MIRU009_EXPANSION_SCHEMA_PROPERTY_MATCH"
    VARNAMEPREFIX = "MIRU010_ENUM_VARNAME_PREFIX"
    VERSIONHEADER = "MIRU011_MIRU_VERSION_HEADER"
    SUMMARYLEN = "MIRU012_OPERATION_SUMMARY_LENGTH"
    DESCREQUIRED = "MIRU013_DESCRIPTION_REQUIRED"
    DESCFORMAT = "MIRU014_DESCRIPTION_FORMAT"
    BODYREQUIRED = "MIRU015_REQUEST_BODY_REQUIRED"
    SCOPESREQUIRED = "MIRU016_X_SCOPES_REQUIRED"
    SCOPESFORMAT = "MIRU017_X_SCOPES_FORMAT"
    STAINLESSROUTES = "MIRU018_STAINLESS_ROUTE_PARITY"
    OBJECTEXAMPLE = "MIRU019_SCHEMA_OBJECT_EXAMPLE_REQUIRED"
    QUERYEXAMPLE = "MIRU020_QUERY_PARAMETER_EXAMPLE_REQUIRED"
    TOTALCOUNTEXAMPLE = "MIRU021_LIST_EXPANSION_TOTAL_COUNT_EXAMPLE"
    ARRAYEXAMPLE = "MIRU022_EXPANDED_ARRAY_PROPERTY_EXAMPLE_REQUIRED"
    REQUESTSUFFIX = "MIRU023_REQUEST_SCHEMA_NAME_SUFFIX"
    EVENTSUMMARY = "MIRU024_EVENT_SCHEMA_X_SUMMARY_REQUIRED"
    STAINLESSEVENTS = "MIRU025_STAINLESS_EVENT_MODEL_PARITY"
    DESCLEN = "MIRU026_DESCRIPTION_LENGTH"


@dataclass(frozen=True)
class Finding:
    """A single lint violation in one spec file."""

    rule: Rule
    path: str
    message: str

    def __str__(self) -> str:
        return f"ERROR {self.rule} {self.path} :: {self.message}"

    def sort_key(self) -> tuple[str, str, str]:
        """Order findings by file, then rule, then message."""
        return (self.path, self.rule, self.message)


@dataclass(frozen=True)
class Operation:
    """One operation under a spec's paths or webhooks."""

    route: str
    method: str
    fields: dict[object, object]
    shared_parameters: list[object]
    is_webhook: bool = False

    def label(self) -> str:
        """Name the operation the way findings refer to it."""
        kind = "Webhook" if self.is_webhook else "Operation"
        return f"{kind} {self._subject()}"

    def response_label(self, status: object) -> str:
        """Name one of the operation's responses the way findings refer to it."""
        prefix = "webhook " if self.is_webhook else ""
        return f"Response {status} on {prefix}{self._subject()}"

    def _subject(self) -> str:
        op_id = self.fields.get("operationId", "<unnamed>")
        if self.is_webhook:
            return f"{self.route} (operationId={op_id})"
        return f"{self.endpoint()} (operationId={op_id})"

    def endpoint(self) -> str:
        """Name the operation by method and route."""
        return f"{self.method.upper()} {self.route}"

    def parameters(self) -> list[object]:
        """Return the path item's shared parameters, then the operation's own."""
        own = self.fields.get("parameters")
        return [*self.shared_parameters, *(own if isinstance(own, list) else [])]


@dataclass(frozen=True)
class Documentable:
    """A spec element that must carry a description."""

    label: str
    text: str

    @classmethod
    def of(cls, label: str, description: object) -> Self:
        """Build one from a raw description value."""
        return cls(label, description_text(description))


def description_text(description: object) -> str:
    """Return a description's stripped text, or "" when it isn't a string."""
    return description.strip() if isinstance(description, str) else ""


def is_sentence(text: str) -> bool:
    """Say whether text starts with a capital letter and ends with a period."""
    return text[:1].isupper() and text.endswith(".")


@dataclass(frozen=True)
class Expansion:
    """An *Expansion or *ListExpansion schema and the resource it expands."""

    resource: str
    is_list: bool
    schema: object

    @classmethod
    def of(cls, name: str, schema: object) -> Self:
        """Split a schema name into its resource and whether it is a list."""
        base = name.removesuffix("Expansion")
        return cls(base.removesuffix("List"), base.endswith("List"), schema)

    @property
    def name(self) -> str:
        """Return the schema's name."""
        return f"{self.resource}{'List' if self.is_list else ''}Expansion"


@dataclass(frozen=True)
class CheckInput:
    """One parsed spec, and its parsed Stainless config if it has one."""

    path: str
    document: object
    stainless: dict[object, object] | None = None

    def documentable(self) -> list[Documentable]:
        """Return operations, responses, schema properties and parameters."""
        operations = self.operations()
        parameters = self.components("parameters").items()
        return [
            *(
                Documentable.of(item.label(), item.fields.get("description"))
                for item in operations
            ),
            *(found for item in operations for found in _responses(self, item)),
            *(
                found
                for name, schema in self.components("schemas").items()
                for found in _schema_properties(str(name), schema)
            ),
            *(
                Documentable.of(
                    f"Component parameter {name}", parameter.get("description")
                )
                for name, parameter in parameters
                if isinstance(parameter, dict) and "$ref" not in parameter
            ),
        ]

    def operations(self) -> list[Operation]:
        """Return every operation under paths, then under webhooks."""
        webhooks = as_mapping(self.document).get("webhooks")
        return [*self.path_operations(), *_operations(webhooks, is_webhook=True)]

    def path_operations(self) -> list[Operation]:
        """Return every operation under paths."""
        paths = as_mapping(self.document).get("paths")
        return _operations(paths, is_webhook=False)

    def schema_parts(self, schema: object) -> list[dict[object, object]]:
        """Return a schema and the schemas its $ref and allOf reach, in order."""
        parts: list[dict[object, object]] = []
        seen: set[int] = set()
        pending = [schema]
        while pending:
            node = pending.pop()
            if not isinstance(node, dict) or id(node) in seen:
                continue
            seen.add(id(node))
            parts.append(node)
            all_of = node.get("allOf")
            entries = all_of if isinstance(all_of, list) else []
            pending.extend(reversed([self.resolve(node), *entries]))
        return parts

    def resolve(self, node: object) -> object:
        """Follow a local components $ref one hop; None if its target is missing."""
        target = component_ref(node)
        if target is None:
            return node
        section, name = target
        return self.components(section).get(name)

    def expansions(self) -> list[Expansion]:
        """Return the *Expansion and *ListExpansion schemas."""
        schemas = self.schemas_with_suffix("Expansion").items()
        return [Expansion.of(name, schema) for name, schema in schemas]

    def schemas_with_suffix(self, suffix: str) -> dict[str, object]:
        """Return the component schemas whose name ends in suffix."""
        schemas = self.components("schemas").items()
        return {
            str(name): schema for name, schema in schemas if str(name).endswith(suffix)
        }

    def components(self, section: str) -> dict[object, object]:
        """Return one map under components, such as schemas, or an empty map."""
        components = as_mapping(as_mapping(self.document).get("components"))
        return as_mapping(components.get(section))


def _responses(spec: CheckInput, operation: Operation) -> list[Documentable]:
    responses = as_mapping(operation.fields.get("responses")).items()
    resolved = [(status, spec.resolve(response)) for status, response in responses]
    return [
        Documentable.of(operation.response_label(status), response.get("description"))
        for status, response in resolved
        if isinstance(response, dict) and "$ref" not in response
    ]


def _schema_properties(name: str, schema: object) -> list[Documentable]:
    fields = as_mapping(schema)
    all_of = fields.get("allOf")
    entries = [fields, *(all_of if isinstance(all_of, list) else [])]
    return [
        Documentable.of(f"Property {name}.{prop}", prop_schema.get("description"))
        for entry in entries
        for prop, prop_schema in as_mapping(as_mapping(entry).get("properties")).items()
        if isinstance(prop_schema, dict) and "$ref" not in prop_schema
    ]


def _operations(items: object, *, is_webhook: bool) -> list[Operation]:
    routes = sorted(as_mapping(items).items(), key=lambda pair: str(pair[0]))
    operations: list[Operation] = []
    for route, item in routes:
        shared = as_mapping(item).get("parameters")
        shared_parameters = shared if isinstance(shared, list) else []
        operations.extend(
            Operation(
                str(route), method, fields, shared_parameters, is_webhook=is_webhook
            )
            for method, fields in _methods(item)
        )
    return operations


def schema_component(parameter: object) -> str | None:
    """Return the component schema a parameter's schema, or its items, names."""
    schema = as_mapping(as_mapping(parameter).get("schema"))
    node = schema if isinstance(schema.get("$ref"), str) else schema.get("items")
    return named_component(node, "schemas")


def named_component(node: object, section: str) -> str | None:
    """Return the component in section that a node's $ref names, if it names one."""
    target = component_ref(node)
    return target[1] if target and target[0] == section and target[1] else None


def component_ref(node: object) -> tuple[str, str] | None:
    """Split a node's local components $ref into section and name, if it has one."""
    ref = as_mapping(node).get("$ref")
    if not isinstance(ref, str) or not ref.startswith("#/components/"):
        return None
    section, _, name = ref.removeprefix("#/components/").partition("/")
    return section, name


def _methods(item: object) -> list[tuple[str, dict[object, object]]]:
    fields = as_mapping(item)
    return [
        (method, as_mapping(fields[method]))
        for method in _METHODS
        if isinstance(fields.get(method), dict)
    ]


def enum_strings(schema: object) -> list[str]:
    """Return the string values of a schema's enum, or none if it has no enum."""
    values = as_mapping(schema).get("enum")
    if not isinstance(values, list):
        return []
    return [item for item in values if isinstance(item, str)]


def as_mapping(node: object) -> dict[object, object]:
    """Return node if it is a mapping, or an empty mapping."""
    return node if isinstance(node, dict) else {}
