import argparse

from spectools.commands.lint import add_lint_commands
from spectools.commands.release import add_release_commands


def run(argv: list[str]) -> None:
    """Parse argv and run the chosen spectools command."""
    args = _new_parser().parse_args(argv)
    args.handler(args)


def _new_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spectools",
        description="A collection of OpenAPI spec tools for Miru projects.",
    )
    commands = parser.add_subparsers(required=True)
    add_lint_commands(commands)
    add_release_commands(commands)
    return parser
