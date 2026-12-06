"""Decide what a release publishes, and write its notes.

    python scripts/release.py plan EVENT REF >> "$GITHUB_OUTPUT"
    python scripts/release.py notes VERSION REPOSITORY > release-notes.md

``.github/workflows/release.yml`` runs both. ``plan`` reads the version of
ddi2sdmx (``src/ddi2sdmx/_version.py``, tag ``vX.Y.Z``), that of the Rust
reader ddi2sdmx-core (``rust/ddi2sdmx-core/Cargo.toml``, tag
``core-vX.Y.Z``) and the repository's tags, and prints what to publish:

- a push to ``main`` publishes each package whose version has no tag yet;
- a pushed tag publishes that package alone, if the tag matches its version;
- a run by hand publishes both to TestPyPI, as a dry run.

It fails before anything is built when a release would be wrong: a tag
that does not match its version, a version with no CHANGELOG section, or a
``fast`` extra that pins a ddi2sdmx-core version that is not published.

``notes`` prints the version's CHANGELOG section, cut at a paragraph if it
is over GitHub's limit on a release's text.

---

Décide ce que publie une version, et en écrit les notes : ``plan`` lit les
versions et les étiquettes et dit quoi publier ; ``notes`` imprime la
section du CHANGELOG de la version.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: GitHub's limit on a release's text, in characters.
LIMIT = 125_000

_PIN = re.compile(r'"ddi2sdmx-core==([^"]+)"')
_NEXT_SECTION = re.compile(r"^## ", re.MULTILINE)


class ReleaseError(Exception):
    """A release that must not go ahead, with the reason."""


@dataclass(frozen=True)
class Versions:
    """The versions a release reads from the repository."""

    python: str
    core: str
    pin: str


def read_versions(root: Path = ROOT) -> Versions:
    """Read the two package versions and the ``fast`` extra's pin.

    Raises:
        ReleaseError: If the Rust reader's two version fields disagree, or the
            ``fast`` extra has no pin.
    """
    found = re.search(
        r'__version__ = "([^"]+)"',
        (root / "src" / "ddi2sdmx" / "_version.py").read_text(encoding="utf-8"),
    )
    core_dir = root / "rust" / "ddi2sdmx-core"
    cargo = tomllib.loads((core_dir / "Cargo.toml").read_text(encoding="utf-8"))
    core = cargo["package"]["version"]
    wheel = tomllib.loads((core_dir / "pyproject.toml").read_text(encoding="utf-8"))
    declared = wheel["project"].get("version", core)
    if declared != core:
        raise ReleaseError(
            f"ddi2sdmx-core is {core} in Cargo.toml but {declared} in its "
            "pyproject.toml: make them the same."
        )
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    pin = _PIN.search(pyproject)
    if found is None or pin is None:
        raise ReleaseError("Cannot find the version or the ddi2sdmx-core pin.")
    return Versions(python=found[1], core=core, pin=pin[1])


def section(changelog: str, version: str) -> str:
    """Return the body of ``version``'s CHANGELOG section, or ``""``.

    The section starts at its ``## [X.Y.Z]`` heading and ends at the next
    ``## `` heading.
    """
    heading = re.search(
        rf"^## \[?{re.escape(version)}\]?(?=[ \t]|$).*$", changelog, re.MULTILINE
    )
    if heading is None:
        return ""
    rest = changelog[heading.end() :]
    following = _NEXT_SECTION.search(rest)
    return (rest[: following.start()] if following else rest).strip("\n")


def notes(changelog: str, version: str, repository: str, limit: int = LIMIT) -> str:
    """Return the GitHub release notes for ``version``.

    A section longer than ``limit`` is cut at a paragraph and ends with a
    link to the whole CHANGELOG at the release's tag.
    """
    body = section(changelog, version)
    if len(body) + 1 <= limit:
        return body + "\n"
    footer = (
        "\n\n---\n\nThese notes are cut to fit a GitHub release; the full notes, "
        "in English and French, are in "
        f"[CHANGELOG.md](https://github.com/{repository}/blob/v{version}/CHANGELOG.md).\n"
    )
    room = limit - len(footer)
    cut = body.rfind("\n\n", 0, room)
    return body[: cut if cut > 0 else room].rstrip() + footer


def _wanted(
    event: str, ref: str, versions: Versions, tags: set[str]
) -> tuple[bool, bool]:
    """Return whether to publish ddi2sdmx and ddi2sdmx-core."""
    if event == "workflow_dispatch":
        return True, True
    if ref == "refs/heads/main":
        return f"v{versions.python}" not in tags, f"core-v{versions.core}" not in tags
    tag = ref.removeprefix("refs/tags/")
    for prefix, version, wanted in (
        ("core-v", versions.core, (False, True)),
        ("v", versions.python, (True, False)),
    ):
        if tag.startswith(prefix):
            if tag != prefix + version:
                raise ReleaseError(f"Tag {tag} does not match the version, {version}.")
            return wanted
    return False, False


def plan(
    event: str, ref: str, versions: Versions, tags: set[str], changelog: str
) -> dict[str, str]:
    """Return what to publish, as the workflow's outputs.

    Args:
        event: The GitHub event, such as ``push`` or ``workflow_dispatch``.
        ref: The pushed ref, such as ``refs/heads/main`` or ``refs/tags/v0.0.1``.
        versions: The repository's versions.
        tags: The repository's tags.
        changelog: The text of ``CHANGELOG.md``.

    Raises:
        ReleaseError: If the release must not go ahead.
    """
    python, core = _wanted(event, ref, versions, tags)
    dry_run = event == "workflow_dispatch"
    if python and not dry_run:
        if not section(changelog, versions.python):
            raise ReleaseError(
                f"CHANGELOG.md has no section for {versions.python}: add one, "
                "in English and French, before releasing it."
            )
        published = f"core-v{versions.pin}" in tags
        if not published and not (core and versions.pin == versions.core):
            raise ReleaseError(
                f"The fast extra pins ddi2sdmx-core {versions.pin}, which is not "
                f"published. Publish it first (tag core-v{versions.pin}), or pin "
                f"{versions.core}, which this release publishes."
            )
    return {
        "version": versions.python,
        "core_version": versions.core,
        "python": str(python).lower(),
        "core": str(core).lower(),
        "index": "testpypi" if dry_run else "pypi",
    }


def _tags() -> set[str]:
    """Return the repository's tags."""
    listed = subprocess.run(
        ["git", "tag", "--list"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    )
    return set(listed.stdout.split())


def main(argv: list[str]) -> int:
    """Run ``plan EVENT REF`` or ``notes VERSION REPOSITORY``."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    try:
        if len(argv) == 3 and argv[0] == "plan":
            outputs = plan(argv[1], argv[2], read_versions(), _tags(), changelog)
            for key, value in outputs.items():
                print(f"{key}={value}")
            print(
                f"ddi2sdmx {outputs['version']}: {outputs['python']}; "
                f"ddi2sdmx-core {outputs['core_version']}: {outputs['core']}; "
                f"to {outputs['index']}",
                file=sys.stderr,
            )
            return 0
        if len(argv) == 3 and argv[0] == "notes":
            if not section(changelog, argv[1]):
                raise ReleaseError(f"CHANGELOG.md has no section for {argv[1]}.")
            sys.stdout.write(notes(changelog, argv[1], argv[2]))
            return 0
    except ReleaseError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
