from __future__ import annotations

import argparse
from pathlib import Path
from typing import Final

from spectools.commands.commanderror import CommandError
from spectools.services.config.config import InvalidInputError, read_config
from spectools.services.lint.lint import (
    StainlessPair,
    invalid_input,
    run_lint,
    run_lint_repo,
)
from spectools.services.lint.rules import describe_rules
from spectools.services.output.output import write_line

_DESCRIPTION: Final = (
    "Check OpenAPI specs against Miru's API conventions, the ones generic "
    "OpenAPI linters such as Redocly don't cover. Without spec files, lints the "
    "specs that spectools.yaml lists, with their Stainless configs. Exits "
    "non-zero on any finding."
)


def add_lint_commands(
    commands: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    """Add the lint command, which checks specs, and the specs and rules commands."""
    lint = commands.add_parser(
        "lint", help="Lint OpenAPI specs", description=_DESCRIPTION
    )
    lint.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="OpenAPI spec files to lint, listed before any --stainless",
    )
    lint.add_argument(
        "--stainless",
        action="append",
        default=[],
        type=_stainless_pair,
        metavar="SPEC=CONFIG",
        help="Check SPEC's routes and event models against a Stainless config",
    )
    lint.set_defaults(handler=_run_lint)
    specs = commands.add_parser(
        "specs", help="Print each spec file spectools.yaml lists"
    )
    specs.set_defaults(handler=_run_specs)
    rules = commands.add_parser("rules", help="Print each lint rule and what it checks")
    rules.set_defaults(handler=_run_rules)


def _stainless_pair(text: str) -> StainlessPair:
    spec, found, config = text.partition("=")
    if not (found and spec and config):
        raise argparse.ArgumentTypeError(f"expected SPEC=CONFIG, got {text!r}")
    return StainlessPair(Path(spec), Path(config))


def _run_lint(args: argparse.Namespace) -> None:
    if args.files:
        findings = run_lint(args.files, args.stainless)
    elif args.stainless:
        raise CommandError("--stainless needs the spec files it pairs with")
    else:
        findings = run_lint_repo(Path())
    for finding in findings:
        write_line(str(finding))
    if findings:
        raise CommandError(f"{len(findings)} finding(s)")


def _run_specs(_args: argparse.Namespace) -> None:
    try:
        specs = read_config(Path()).specs
    except InvalidInputError as error:
        raise CommandError(str(invalid_input(error.path, error.message))) from error
    for spec in specs:
        write_line(spec.path.as_posix())


def _run_rules(_args: argparse.Namespace) -> None:
    write_line(describe_rules())
