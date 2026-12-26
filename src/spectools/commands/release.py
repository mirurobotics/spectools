from __future__ import annotations

import argparse
from pathlib import Path

from spectools.commands.commanderror import CommandError
from spectools.services.release import build, publish


def add_release_commands(
    commands: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    """Add the release command, which builds and publishes release specs."""
    release = commands.add_parser(
        "release", help="Build and publish the specs spectools.yaml releases"
    )
    actions = release.add_subparsers(required=True)
    build_parser = actions.add_parser("build", help="Build release package specs")
    build_parser.add_argument(
        "--snapshot",
        action="store_true",
        help="Allow a dirty checkout and build untagged specs with a -next suffix",
    )
    build_parser.set_defaults(handler=_run_build)
    publish_parser = actions.add_parser(
        "publish", help="Publish release artifact to GitHub releases"
    )
    publish_parser.add_argument("--tag", required=True, help="Tag to release")
    publish_parser.add_argument(
        "--spec", type=Path, required=True, help="Path to the spec file to release"
    )
    publish_parser.set_defaults(handler=_run_publish)


def _run_build(args: argparse.Namespace) -> None:
    try:
        build.run(snapshot=args.snapshot)
    except (RuntimeError, ValueError) as error:
        raise CommandError(f"Error: {error}") from error


def _run_publish(args: argparse.Namespace) -> None:
    try:
        publish.run(tag=args.tag, spec=args.spec)
    except (RuntimeError, ValueError) as error:
        raise CommandError(f"Error: {error}") from error
