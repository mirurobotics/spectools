import argparse
from pathlib import Path
from typing import Final

from spectools.services.lint.lint import run_lint
from spectools.services.lint.linter.rules import describe_rules
from spectools.services.output.output import write_line

_DESCRIPTION: Final = (
    "Check OpenAPI specs against Miru's API conventions, the ones generic "
    "OpenAPI linters such as Redocly don't cover. Exits non-zero on any finding."
)


def add_lint_command(
    commands: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    """Add the lint command, which checks OpenAPI specs."""
    parser = commands.add_parser(
        "lint", help="Lint OpenAPI specs", description=_DESCRIPTION
    )
    parser.add_argument(
        "--describe-rules",
        action="store_true",
        help="print each rule and what it checks, then exit",
    )
    parser.add_argument(
        "files", nargs="*", type=Path, help="OpenAPI spec files to lint"
    )
    parser.set_defaults(handler=_run)


def _run(args: argparse.Namespace) -> None:
    if args.describe_rules:
        write_line(describe_rules())
        return
    if not args.files:
        raise SystemExit("no spec files given: pass files or --describe-rules")
    findings = run_lint(args.files)
    for finding in findings:
        write_line(str(finding))
    if findings:
        raise SystemExit(f"{len(findings)} finding(s)")
