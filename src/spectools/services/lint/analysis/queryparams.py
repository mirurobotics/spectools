from dataclasses import dataclass

from spectools.services.lint.analysis.analysis import (
    CheckInput,
    Operation,
    as_mapping,
    named_component,
)


@dataclass(frozen=True)
class QueryParameter:
    """A query parameter and the path operation it is reported against."""

    component: str | None
    usage: str
    fields: dict[object, object]

    @property
    def label(self) -> str:
        """Name the parameter by its component, or else by its name field."""
        if self.component is not None:
            return self.component
        name = self.fields.get("name")
        return name if isinstance(name, str) and name else "<unnamed>"

    def example(self) -> object:
        """Return the parameter's example, or else its schema's."""
        if "example" in self.fields:
            return self.fields["example"]
        return as_mapping(self.fields.get("schema")).get("example")

    def has_example(self) -> bool:
        """Say whether the parameter or its schema sets an example."""
        schema = as_mapping(self.fields.get("schema"))
        return "example" in self.fields or "example" in schema

    def is_exempt(self) -> bool:
        """Say whether the parameter opts out of the example rules."""
        return self.fields.get("x-miru-example-exempt") is True


def query_parameters(spec: CheckInput) -> list[QueryParameter]:
    """List each operation's query parameters, a component one only at first use."""
    uses = [
        parameter
        for operation in spec.path_operations()
        for parameter in _effective(spec, operation)
    ]
    seen: set[str] = set()
    found: list[QueryParameter] = []
    for parameter in uses:
        if parameter.component in seen:
            continue
        if parameter.component is not None:
            seen.add(parameter.component)
        found.append(parameter)
    return found


def _effective(spec: CheckInput, operation: Operation) -> list[QueryParameter]:
    effective: dict[str, QueryParameter] = {}
    for node in operation.parameters():
        fields = as_mapping(spec.resolve(node))
        if fields.get("in") != "query":
            continue
        parameter = QueryParameter(
            named_component(node, "parameters"), operation.endpoint(), fields
        )
        effective[_key(parameter)] = parameter
    return list(effective.values())


def _key(parameter: QueryParameter) -> str:
    name = parameter.fields.get("name")
    if isinstance(name, str) and name:
        return name
    if parameter.component is None:
        return "<unnamed>"
    return f"<unnamed:{parameter.component}>"
