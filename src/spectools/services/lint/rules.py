from collections.abc import Callable

from spectools.services.lint.analysis.analysis import CheckInput, Finding, Rule
from spectools.services.lint.arrayexample import arrayexample
from spectools.services.lint.bodyrequired import bodyrequired
from spectools.services.lint.descformat import descformat
from spectools.services.lint.desclen import desclen
from spectools.services.lint.descrequired import descrequired
from spectools.services.lint.eventsummary import eventsummary
from spectools.services.lint.expansionparity import expansionparity
from spectools.services.lint.expansionprops import expansionprops
from spectools.services.lint.objectexample import objectexample
from spectools.services.lint.orderbydefault import orderbydefault
from spectools.services.lint.orderbyformat import orderbyformat
from spectools.services.lint.orderbypairs import orderbypairs
from spectools.services.lint.queryexample import queryexample
from spectools.services.lint.requestsuffix import requestsuffix
from spectools.services.lint.scopesformat import scopesformat
from spectools.services.lint.scopesrequired import scopesrequired
from spectools.services.lint.searchparity import searchparity
from spectools.services.lint.stainlessevents import stainlessevents
from spectools.services.lint.stainlessroutes import stainlessroutes
from spectools.services.lint.summarylen import summarylen
from spectools.services.lint.totalcountexample import totalcountexample
from spectools.services.lint.varnameparity import varnameparity
from spectools.services.lint.varnameprefix import varnameprefix
from spectools.services.lint.versionheader import versionheader

type Check = Callable[[CheckInput], list[Finding]]


def run_checks(spec: CheckInput) -> list[Finding]:
    """Run every rule's check on one parsed spec."""
    return [finding for check in _checks().values() for finding in check(spec)]


def _checks() -> dict[Rule, Check]:
    return {
        Rule.ORDERBYDEFAULT: orderbydefault.check,
        Rule.EXPANSIONPARITY: expansionparity.check,
        Rule.SEARCHPARITY: searchparity.check,
        Rule.VARNAMEPARITY: varnameparity.check,
        Rule.ORDERBYPAIRS: orderbypairs.check,
        Rule.ORDERBYFORMAT: orderbyformat.check,
        Rule.EXPANSIONPROPS: expansionprops.check,
        Rule.VARNAMEPREFIX: varnameprefix.check,
        Rule.VERSIONHEADER: versionheader.check,
        Rule.SUMMARYLEN: summarylen.check,
        Rule.DESCREQUIRED: descrequired.check,
        Rule.DESCFORMAT: descformat.check,
        Rule.BODYREQUIRED: bodyrequired.check,
        Rule.SCOPESREQUIRED: scopesrequired.check,
        Rule.SCOPESFORMAT: scopesformat.check,
        Rule.STAINLESSROUTES: stainlessroutes.check,
        Rule.OBJECTEXAMPLE: objectexample.check,
        Rule.QUERYEXAMPLE: queryexample.check,
        Rule.TOTALCOUNTEXAMPLE: totalcountexample.check,
        Rule.ARRAYEXAMPLE: arrayexample.check,
        Rule.REQUESTSUFFIX: requestsuffix.check,
        Rule.EVENTSUMMARY: eventsummary.check,
        Rule.STAINLESSEVENTS: stainlessevents.check,
        Rule.DESCLEN: desclen.check,
    }


def describe_rules() -> str:
    """Return the rule catalog, one rule per line."""
    lines = [f"- {rule}: {text}" for rule, text in _descriptions().items()]
    return "\n".join(["Rules:", *lines])


def _descriptions() -> dict[Rule, str]:
    return {
        Rule.INVALIDINPUT: "Input file is missing or cannot be parsed as YAML.",
        Rule.ORDERBYDEFAULT: (
            "Every *OrderBy schema must set type: string, a non-empty enum, and a "
            "default in that enum."
        ),
        Rule.EXPANSIONPARITY: (
            "A *ListExpansion enum must hold the same values as its *Expansion enum, "
            "plus an optional total_count."
        ),
        Rule.SEARCHPARITY: (
            "Each *_search_* parameter's suffix must be a value in its resource's "
            "*Search enum, and each value must have a parameter."
        ),
        Rule.VARNAMEPARITY: (
            "enum and x-enum-varnames must both be arrays, the same length, "
            "with unique non-empty varnames."
        ),
        Rule.ORDERBYPAIRS: (
            "Every field in an *OrderBy enum's string values must have both :asc "
            "and :desc values."
        ),
        Rule.ORDERBYFORMAT: (
            "Every string value in an *OrderBy enum must match field:asc or "
            "field:desc, with a field of lowercase letters and underscores."
        ),
        Rule.EXPANSIONPROPS: (
            "Values in an *Expansion enum, apart from total_count, must name a "
            "property of its resource, a property's prefix before _, or a schema "
            "named by the value or a trailing part of it, in snake_case."
        ),
        Rule.VARNAMEPREFIX: (
            "A schema's x-enum-varnames must all start with their most common "
            "prefix once two or more share it."
        ),
        Rule.VERSIONHEADER: (
            "Every path operation must take the Miru-Version header when the spec "
            "defines a MiruVersion parameter."
        ),
        Rule.SUMMARYLEN: "Operation and webhook summaries must be 2 words or fewer.",
        Rule.DESCREQUIRED: (
            "Operations, webhooks, responses, schema properties, and component "
            "parameters must have non-empty descriptions."
        ),
        Rule.DESCFORMAT: (
            "Operation, webhook, response, schema property, and component parameter "
            "descriptions must start with a capital letter and end with a period."
        ),
        Rule.BODYREQUIRED: "Every path operation requestBody must set required: true.",
        Rule.SCOPESREQUIRED: (
            "Every path operation must declare x-scopes once any path operation does."
        ),
        Rule.SCOPESFORMAT: (
            "Each x-scopes entry needs a string slug and a boolean required, plus a "
            "capitalized condition ending in a period exactly when required is false."
        ),
        Rule.STAINLESSROUTES: (
            "With a Stainless config, every route it lists must be a path operation, "
            "and every path operation must be listed. A route marked skip: true "
            "need not be in the spec."
        ),
        Rule.OBJECTEXAMPLE: (
            "Every object schema a successful path response reaches must set an "
            "example, unless it is a Base*, *Request or *List schema or sets "
            "x-miru-example-exempt: true."
        ),
        Rule.QUERYEXAMPLE: (
            "Every query parameter a path operation uses must set example or "
            "schema.example, unless it sets x-miru-example-exempt: true."
        ),
        Rule.TOTALCOUNTEXAMPLE: (
            "A list expansion query parameter's example must not use total_count."
        ),
        Rule.ARRAYEXAMPLE: (
            "In each schema a successful path response reaches, the array "
            "properties its *Expansion or *ListExpansion enum names must set an "
            "example."
        ),
        Rule.REQUESTSUFFIX: (
            "A component schema a path operation's JSON requestBody names must end "
            "in Request or Event."
        ),
        Rule.EVENTSUMMARY: (
            "Every *Event schema, other than Event itself, must have a non-empty "
            "x-summary."
        ),
        Rule.STAINLESSEVENTS: (
            "With a Stainless config that has an events resource, its event models "
            "and the spec's *Event schemas must match."
        ),
        Rule.DESCLEN: "Descriptions must be 120 characters or fewer.",
    }
