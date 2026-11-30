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
    lint.add_argument(
        "--stainless",
        action="append",
        default=[],
        type=_stainless_pair,
        metavar="SPEC=CONFIG",
        help="Check SPEC's routes and event models against a Stainless config",
    )
    lint.set_defaults(handler=_run_lint)
    rules = commands.add_parser("rules", help="Print each lint rule and what it checks")
    rules.set_defaults(handler=_run_rules)


def _stainless_pair(text: str) -> tuple[Path, Path]:
    spec, found, config = text.partition("=")
    if not (found and spec and config):
        raise argparse.ArgumentTypeError(f"expected SPEC=CONFIG, got {text!r}")
    return Path(spec), Path(config)


def _run_lint(args: argparse.Namespace) -> None:
    stainless: dict[Path, Path] = dict(args.stainless)
    linted = {file.resolve() for file in args.files}
    unknown = [spec for spec in stainless if spec.resolve() not in linted]
    if unknown:
        raise SystemExit(f"--stainless names a spec that isn't linted: {unknown[0]}")
    findings = run_lint(args.files, stainless)
    for finding in findings:
        write_line(str(finding))
    if findings:
        raise SystemExit(f"{len(findings)} finding(s)")


def _run_rules(_args: argparse.Namespace) -> None:
    write_line(describe_rules())
