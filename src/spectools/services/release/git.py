from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

from spectools.services.release.models import GitCommit


def repo_root() -> Path:
    return Path(_run("git", "rev-parse", "--show-toplevel"))


def latest_tag(prefix: str = "") -> str:
    return _run("git", "describe", "--tags", "--match", f"{prefix}*", "--abbrev=0")


def tag_commit(tag: str) -> str:
    return _run("git", "rev-parse", f"{tag}^{{commit}}")


def commit_subjects(*, old_tag: str, new_tag: str, path: Path) -> list[str]:
    out = _run("git", "log", "--format=%s", f"{old_tag}..{new_tag}", "--", str(path))
    return out.splitlines()


def commit(*, repository: str, dirty: bool | None = None) -> GitCommit:
    is_dirty_value = is_dirty() if dirty is None else dirty
    return GitCommit(
        repository=repository,
        sha=head_commit(),
        message=head_subject(),
        author=head_author(),
        branch=head_branch(),
        dirty=is_dirty_value,
    )


def is_dirty() -> bool:
    return bool(_run("git", "status", "--porcelain"))


def head_commit() -> str:
    return _run("git", "rev-parse", "HEAD")


def head_subject() -> str:
    return _run("git", "log", "-1", "--pretty=%s")


def head_author() -> str:
    return _run("git", "log", "-1", "--pretty=%an")


def head_branch() -> str:
    return _run("git", "rev-parse", "--abbrev-ref", "HEAD")


def _run(*args: str, cwd: Path | None = None) -> str:
    try:
        result = subprocess.run(  # noqa: S603
            list(args),
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        cmd = shlex.join(args)
        raise RuntimeError(
            f"Error running command: {cmd}\nError: {exc.stderr}"
        ) from exc
    return result.stdout.strip()
