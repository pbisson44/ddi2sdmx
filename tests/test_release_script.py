"""scripts/release.py decides what the release workflow publishes."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import release  # noqa: E402
from release import (  # noqa: E402
    ReleaseError,
    Versions,
    notes,
    plan,
    read_versions,
    section,
)

CHANGELOG = """# Changelog

## [0.2.0] — 2027-01-15

### English

- Something new.

## [0.1.0] — 2026-10-27

- The first.
"""
SAME = Versions(python="0.2.0", core="0.2.0", pin="0.2.0")


def test_the_repository_can_be_released() -> None:
    """The versions read, and the current version has its notes: a bump
    without a CHANGELOG section fails here, before it reaches main."""
    versions = read_versions()
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert section(changelog, versions.python).startswith("### English")
    assert "### Français" in section(changelog, versions.python)


def _copy(tmp_path: Path) -> Path:
    for name in (
        "pyproject.toml",
        "src/ddi2sdmx/_version.py",
        "rust/ddi2sdmx-core/Cargo.toml",
        "rust/ddi2sdmx-core/pyproject.toml",
    ):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path


def test_the_rust_reader_has_one_version(tmp_path: Path) -> None:
    root = _copy(tmp_path)
    wheel = root / "rust" / "ddi2sdmx-core" / "pyproject.toml"
    text = wheel.read_text(encoding="utf-8")
    wheel.write_text(text.replace('version = "', 'version = "9', 1), encoding="utf-8")
    with pytest.raises(ReleaseError, match="make them the same"):
        read_versions(root)


def test_the_fast_extra_must_pin_the_rust_reader(tmp_path: Path) -> None:
    root = _copy(tmp_path)
    pyproject = root / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    pyproject.write_text(
        text.replace("ddi2sdmx-core==", "ddi2sdmx-core>="), encoding="utf-8"
    )
    with pytest.raises(ReleaseError, match="pin"):
        read_versions(root)


def test_a_section_runs_to_the_next_heading() -> None:
    assert section(CHANGELOG, "0.2.0") == "### English\n\n- Something new."
    assert section(CHANGELOG, "0.1.0") == "- The first."
    assert section("## 1.0.0\n\nPlain heading.\n", "1.0.0") == "Plain heading."
    assert section(CHANGELOG, "0.2") == ""
    assert section(CHANGELOG, "0.3.0") == ""


def test_long_notes_are_cut_at_a_paragraph_with_a_link() -> None:
    assert notes(CHANGELOG, "0.2.0", "o/r") == "### English\n\n- Something new.\n"
    long = "## [1.0.0]\n\n" + "\n\n".join(["x" * 50] * 20)
    cut = notes(long, "1.0.0", "o/r", limit=400)
    assert len(cut) <= 400
    assert cut.startswith("x" * 50 + "\n\nx")
    assert "](https://github.com/o/r/blob/v1.0.0/CHANGELOG.md)" in cut
    assert "x" * 51 not in cut
    one_paragraph = notes("## [1.0.0]\n\n" + "y" * 1000, "1.0.0", "o/r", limit=400)
    assert len(one_paragraph) == 400


@pytest.mark.parametrize(
    ("tags", "python", "core"),
    [
        (set(), "true", "true"),
        ({"core-v0.2.0"}, "true", "false"),
        ({"v0.2.0", "core-v0.2.0"}, "false", "false"),
    ],
)
def test_a_push_to_main_publishes_what_has_no_tag(
    tags: set[str], python: str, core: str
) -> None:
    outputs = plan("push", "refs/heads/main", SAME, tags, CHANGELOG)
    assert outputs == {
        "version": "0.2.0",
        "core_version": "0.2.0",
        "python": python,
        "core": core,
        "index": "pypi",
    }


def test_a_pushed_tag_publishes_its_package_alone() -> None:
    by_tag = plan("push", "refs/tags/v0.2.0", SAME, {"core-v0.2.0"}, CHANGELOG)
    assert (by_tag["python"], by_tag["core"]) == ("true", "false")
    by_tag = plan("push", "refs/tags/core-v0.2.0", SAME, set(), CHANGELOG)
    assert (by_tag["python"], by_tag["core"]) == ("false", "true")
    with pytest.raises(ReleaseError, match=r"Tag v0\.1\.9 does not match .* 0\.2\.0"):
        plan("push", "refs/tags/v0.1.9", SAME, set(), CHANGELOG)
    with pytest.raises(ReleaseError, match=r"Tag core-v1\.0\.0 does not match"):
        plan("push", "refs/tags/core-v1.0.0", SAME, set(), CHANGELOG)
    elsewhere = plan("push", "refs/heads/other", SAME, set(), CHANGELOG)
    assert (elsewhere["python"], elsewhere["core"]) == ("false", "false")


def test_a_run_by_hand_is_a_dry_run_of_both() -> None:
    """TestPyPI takes any version, notes or not."""
    outputs = plan("workflow_dispatch", "refs/heads/main", SAME, set(), "")
    assert (outputs["python"], outputs["core"], outputs["index"]) == (
        "true",
        "true",
        "testpypi",
    )


def test_a_version_without_notes_is_not_released() -> None:
    newer = Versions(python="0.3.0", core="0.2.0", pin="0.2.0")
    with pytest.raises(ReleaseError, match=r"no section for 0\.3\.0"):
        plan("push", "refs/heads/main", newer, {"core-v0.2.0"}, CHANGELOG)


def test_the_pinned_rust_reader_must_be_published() -> None:
    older_pin = Versions(python="0.2.0", core="0.2.0", pin="0.1.0")
    with pytest.raises(ReleaseError, match=r"pins ddi2sdmx-core 0\.1\.0"):
        plan("push", "refs/heads/main", older_pin, set(), CHANGELOG)
    # Published earlier: the release goes ahead.
    outputs = plan("push", "refs/heads/main", older_pin, {"core-v0.1.0"}, CHANGELOG)
    assert outputs["python"] == "true"
    with pytest.raises(ReleaseError, match="Publish it first"):
        plan("push", "refs/tags/v0.2.0", SAME, set(), CHANGELOG)


def test_the_command_line(capsys: pytest.CaptureFixture[str]) -> None:
    assert release.main(["plan", "push", "refs/heads/main"]) == 0
    printed = capsys.readouterr()
    assert "index=pypi" in printed.out
    assert "to pypi" in printed.err
    assert release.main(["notes", read_versions().python, "o/r"]) == 0
    assert capsys.readouterr().out.startswith("### English")
    assert release.main(["notes", "9.9.9", "o/r"]) == 1
    assert "::error::CHANGELOG.md has no section for 9.9.9" in capsys.readouterr().err
    assert release.main(["plan", "push", "refs/tags/v9.9.9"]) == 1
    assert release.main([]) == 2
