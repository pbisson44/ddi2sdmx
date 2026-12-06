"""Shared pytest fixtures for ddi2sdmx tests."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def lfs_xml_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Return a temporary file path for the bundled LFS.xml."""
    tmp = tmp_path_factory.mktemp("lfs")
    dest = tmp / "LFS.xml"
    dest.write_bytes((files("ddi2sdmx.examples.lfs") / "LFS.xml").read_bytes())
    return dest


@pytest.fixture(scope="session")
def irl_xml_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Return a temporary file path for the bundled Ireland_LabourSurvey.xml."""
    tmp = tmp_path_factory.mktemp("irl")
    dest = tmp / "Ireland_LabourSurvey.xml"
    dest.write_bytes(
        (files("ddi2sdmx.examples.lfs") / "Ireland_LabourSurvey.xml").read_bytes()
    )
    return dest


@pytest.fixture
def garbage_xml(tmp_path: Path) -> Path:
    """Return a path to a file that is not valid XML."""
    p = tmp_path / "bad.xml"
    p.write_text("this is not xml <<>>&&", encoding="utf-8")
    return p


@pytest.fixture
def missing_file(tmp_path: Path) -> Path:
    """Return a path to a file that does not exist."""
    return tmp_path / "does_not_exist.xml"


# Property tests: a quick default, and a thorough run with
# pytest --hypothesis-profile=ci
import os  # noqa: E402

from hypothesis import HealthCheck, settings  # noqa: E402

settings.register_profile(
    "default",
    max_examples=40,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.register_profile(
    "ci",
    max_examples=400,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
# Mutation runs repeat the tests thousands of times: fewer examples each.
settings.register_profile(
    "mutation",
    max_examples=8,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "default"))


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Leave the ``rocksdb`` and ``course`` tests out of mutation runs.

    mutmut runs the tests once in its own process, then forks a child per
    mutant. By then an on-disk Oxigraph store has started RocksDB's
    background threads, which a forked child does not get: its next store
    waits forever for a flush and mutmut records a "timeout", which counts as
    caught. The ``course`` tests run the code on every documentation page:
    they take time and add no kill the unit tests miss. mutmut sets
    ``MUTANT_UNDER_TEST`` in every phase of a run.
    """
    if "MUTANT_UNDER_TEST" not in os.environ:
        return
    left_out = [
        item
        for item in items
        if item.get_closest_marker("rocksdb") or item.get_closest_marker("course")
    ]
    if left_out:
        config.hook.pytest_deselected(items=left_out)
        items[:] = [item for item in items if item not in left_out]
