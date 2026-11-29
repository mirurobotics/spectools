from __future__ import annotations

import argparse
from pathlib import Path
from typing import Final

from spectools.services.lint.lint import run_lint
from spectools.services.lint.rules import describe_rules
from spectools.services.output.output import write_line

_DESCRIPTION: Final = (
    "Check OpenAPI specs against Miru's API conventions, the ones generic "
    "OpenAPI linters such as Redocly don't cover. Exits non-zero on any finding."
)


def add_lint_commands(
    commands: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    """Add the lint command, which checks specs, and the rules command."""
    lint = commands.add_parser(
        "lint", help="Lint OpenAPI specs", description=_DESCRIPTION
    )
    lint.add_argument("files", nargs="+", type=Path, help="OpenAPI spec files to lint")
    lint.set_defaults(handler=_run_lint)
    rules = commands.add_parser("rules", help="Print each lint rule and what it checks")
    rules.set_defaults(handler=_run_rules)


def _run_lint(args: argparse.Namespace) -> None:
    findings = run_lint(args.files)
    for finding in findings:
        write_line(str(finding))
    if findings:
        raise SystemExit(f"{len(findings)} finding(s)")


def _run_rules(_args: argparse.Namespace) -> None:
    write_line(describe_rules())
