"""Tests for the ddi2sdmx CLI."""

from __future__ import annotations

import locale
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError


def test_convert_writes_file(lfs_xml_path: Path, tmp_path: Path) -> None:
    """ddi2sdmx convert --physical ... --output-sdmx ... exits 0."""
    out = tmp_path / "out.xml"
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["convert", "--physical", str(lfs_xml_path), "--output-sdmx", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert out.exists()
    assert out.stat().st_size > 0


def test_convert_stdout(lfs_xml_path: Path) -> None:
    """Without --output-sdmx, SDMX XML is written to stdout."""
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["convert", "--physical", str(lfs_xml_path)],
        catch_exceptions=False,
    )
    assert result.exit_code == 0
    assert (
        b"<?xml" in result.output.encode("utf-8", errors="replace")
        or "xml" in result.output.lower()
    )


def test_convert_missing_file_exits_1(tmp_path: Path) -> None:
    """A missing --physical file must cause exit code 1."""
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["convert", "--physical", str(tmp_path / "no_such_file.xml")],
    )
    assert result.exit_code == 1
    assert "File not found" in result.output or "File not found" in (
        result.output + str(result.exception or "")
    )


def test_demo_exits_0(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ddi2sdmx demo must exit 0 and write two output files."""
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["demo"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    assert (tmp_path / "LFS_DSD.xml").exists()
    assert (tmp_path / "LFS_provenance.ttl").exists()


def test_demo_names_its_files_as_written_here(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The demo writes to the current folder, so it names the files as
    ``Wrote LFS.xml`` does: no folder that differs from reader to reader."""
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["demo"], catch_exceptions=False)
    lines = result.output.splitlines()
    assert lines[1:3] == [
        "  SDMX DSD  : LFS_DSD.xml",
        "  Provenance: LFS_provenance.ttl",
    ]


def test_demo_with_inputs_writes_the_course_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``demo --with-inputs`` also writes the example DDI files, which convert."""
    from ddi2sdmx import convert

    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["demo", "--with-inputs"])
    assert result.exit_code == 0, result.output
    names = ["LFS.xml", "Ireland_LabourSurvey.xml", "Survey_series.xml"]
    for name in names:
        assert f"Wrote {name}" in result.output
    assert convert(tmp_path / "LFS.xml").stats.n_variables == 5
    series = convert(tmp_path / "Survey_series.xml", physical_instance="pi-2025")
    assert series.stats.n_variables == 2


def test_validate_warns_if_sdmx1_missing(
    lfs_xml_path: Path, tmp_path: Path, monkeypatch: object
) -> None:
    """--validate with no sdmx1 installed prints a warning and continues."""
    import sys

    # Remove sdmx from sys.modules if present
    sys.modules.pop("sdmx", None)

    runner = CliRunner()
    out = tmp_path / "out.xml"
    # Just run — the key thing is it does not crash with a traceback
    result = runner.invoke(
        main,
        [
            "convert",
            "--physical",
            str(lfs_xml_path),
            "--output-sdmx",
            str(out),
            "--validate",
        ],
    )
    # Exit 0 (sdmx1 installed) or exit 1 with clear message (not installed)
    assert result.exit_code in (0, 1)
    if result.exit_code == 1:
        assert "sdmx1" in result.output.lower() or "validation" in result.output.lower()


def test_lang_is_french_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    """lang_is_french returns True when LANG starts with 'fr'."""
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    from ddi2sdmx.cli import lang_is_french

    assert lang_is_french() is True


def test_lang_is_french_via_locale_module(monkeypatch: pytest.MonkeyPatch) -> None:
    """lang_is_french falls back to locale.getlocale when env vars are clear."""
    for var in ("LANGUAGE", "LANG", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(locale, "getlocale", lambda: ("fr_FR", "UTF-8"))
    from ddi2sdmx.cli import lang_is_french

    assert lang_is_french() is True


def test_lang_is_french_locale_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    """lang_is_french returns False (no crash) when locale.getlocale raises."""
    for var in ("LANGUAGE", "LANG", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(var, raising=False)

    def _boom() -> tuple[str, str]:
        raise ValueError("unknown locale: xx_YY")

    monkeypatch.setattr(locale, "getlocale", _boom)
    from ddi2sdmx.cli import lang_is_french

    assert lang_is_french() is False


def test_demo_cmd_error_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """demo exits 1 and prints message when convert raises Ddi2SdmxError."""
    from click.testing import CliRunner

    from ddi2sdmx.cli import main

    monkeypatch.chdir(tmp_path)
    with patch("ddi2sdmx.convert", side_effect=Ddi2SdmxError("demo broke")):
        result = CliRunner().invoke(main, ["demo"])
    assert result.exit_code == 1
    assert "demo broke" in result.output


@pytest.mark.parametrize(
    ("option", "value"),
    [
        ("--reuse", "=SDMX:CL_FREQ(1.0)"),
        ("--reuse", "CL_FREQUENCY="),
        ("--reuse", "CL_FREQUENCY"),
        ("--reuse-concept", "  =SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"),
    ],
)
def test_reuse_options_need_local_and_reference(option: str, value: str) -> None:
    """A LOCAL=REF option missing either side is a usage error naming it."""
    data = Path(__file__).parent / "data" / "ddi33_instance.xml"
    result = CliRunner().invoke(
        main, ["convert", "--physical", str(data), option, value]
    )
    assert result.exit_code == 2
    assert option in result.output
    assert "LOCAL=REF" in result.output
