from dataclasses import dataclass
from enum import StrEnum
from typing import Final

_METHODS: Final = ("get", "put", "post", "delete", "options", "head", "patch", "trace")


class Rule(StrEnum):
    """A spec lint rule ID."""

    INVALIDINPUT = "MIRU000_INVALID_INPUT"
    VARNAMEPARITY = "MIRU006_ENUM_VARNAME_PARITY"
    VARNAMEPREFIX = "MIRU010_ENUM_VARNAME_PREFIX"
    SUMMARYLEN = "MIRU012_OPERATION_SUMMARY_LENGTH"
    BODYREQUIRED = "MIRU015_REQUEST_BODY_REQUIRED"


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
    is_webhook: bool = False

    def label(self) -> str:
        """Name the operation the way findings refer to it."""
        op_id = self.fields.get("operationId", "<unnamed>")
        if self.is_webhook:
            return f"Webhook {self.route} (operationId={op_id})"
        return f"Operation {self.method.upper()} {self.route} (operationId={op_id})"


@dataclass(frozen=True)
class CheckInput:
    """One parsed spec for the rule checks."""

    path: str
    document: object

    def resolve(self, node: object) -> object:
        """Follow a local components $ref one hop; None if its target is missing."""
        ref = as_mapping(node).get("$ref")
        if not isinstance(ref, str) or not ref.startswith("#/components/"):
            return node
        section, _, name = ref.removeprefix("#/components/").partition("/")
        return self.components(section).get(name)

    def components(self, section: str) -> dict[object, object]:
        """Return one map under components, such as schemas, or an empty map."""
        components = as_mapping(as_mapping(self.document).get("components"))
        return as_mapping(components.get(section))

    def operations(self) -> list[Operation]:
        """Return every operation under paths, then under webhooks."""
        root = as_mapping(self.document)
        paths = _operations(root.get("paths"), is_webhook=False)
        return [*paths, *_operations(root.get("webhooks"), is_webhook=True)]


def _operations(items: object, *, is_webhook: bool) -> list[Operation]:
    routes = sorted(as_mapping(items).items(), key=lambda pair: str(pair[0]))
    return [
        Operation(str(route), method, fields, is_webhook=is_webhook)
        for route, item in routes
        for method, fields in _methods(item)
    ]


def _methods(item: object) -> list[tuple[str, dict[object, object]]]:
    fields = as_mapping(item)
    return [
        (method, as_mapping(fields[method]))
        for method in _METHODS
        if isinstance(fields.get(method), dict)
    ]


def as_mapping(node: object) -> dict[object, object]:
    """Return node if it is a mapping, or an empty mapping."""
    return node if isinstance(node, dict) else {}
