import sys

from spectools.commands.commanderror import CommandError
from spectools.commands.root import run


def main() -> int:
    """Run the spectools command line."""
    try:
        run(sys.argv[1:])
    except CommandError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
