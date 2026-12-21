from typing import Final

from spectools.services.release.version import ParsedReleaseTag, parse_release_tag

_SEMVER_AUDIENCES: Final = frozenset({"agent", "cli", "device", "frontend", "mqtt"})


def parse_tag(tag: str) -> ParsedReleaseTag:
    return parse_release_tag(tag, semver=tag.partition("/")[0] in _SEMVER_AUDIENCES)
