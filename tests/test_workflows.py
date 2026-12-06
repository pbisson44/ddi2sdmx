"""Every GitHub workflow says what its token may do.

Without a ``permissions:`` block, a workflow's jobs get the repository's
default token permissions, which can include write access. CodeQL flags each
such job ("Workflow does not contain permissions"). Each workflow here starts
from ``contents: read`` at the top and grants more only to the job that
needs it, such as the release's publishing jobs.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))


def _sets_permissions(text: str) -> bool:
    """Whether a workflow has a top-level ``permissions:`` key."""
    return any(line.startswith("permissions:") for line in text.splitlines())


def test_there_are_workflows_to_check() -> None:
    assert WORKFLOWS


def test_every_workflow_sets_its_token_permissions() -> None:
    missing = [
        str(path.relative_to(ROOT))
        for path in WORKFLOWS
        if not _sets_permissions(path.read_text(encoding="utf-8"))
    ]
    assert not missing, "add `permissions: contents: read` to: " + ", ".join(missing)


def test_the_check_finds_what_it_should() -> None:
    assert _sets_permissions("on: push\npermissions:\n  contents: read\n")
    assert _sets_permissions("permissions: read-all\n")
    # A job's own block does not cover the other jobs.
    assert not _sets_permissions("jobs:\n  a:\n    permissions:\n      x: y\n")
    assert not _sets_permissions("# permissions: none\non: push\n")
