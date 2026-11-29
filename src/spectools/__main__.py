import sys

from spectools.commands.root import run


def main() -> None:
    """Run the spectools command line."""
    run(sys.argv[1:])


if __name__ == "__main__":
    main()
