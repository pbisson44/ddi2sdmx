"""Byte-for-byte reproducible output: fixed time, content-based IDs."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.reproducible import content_id, prepared_time
from tests.helpers import found

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"
MES = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message}"


def test_prepared_time_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    """The caller's time wins, then SOURCE_DATE_EPOCH, then the clock."""
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    naive = datetime(2026, 1, 2, 3, 4, 5)
    assert prepared_time(naive) == naive.replace(tzinfo=UTC)
    now = prepared_time()
    assert now.tzinfo is UTC
    assert now.microsecond == 0

    monkeypatch.setenv("SOURCE_DATE_EPOCH", "86400")
    assert prepared_time() == datetime(1970, 1, 2, tzinfo=UTC)
    assert prepared_time(naive) == naive.replace(tzinfo=UTC)

    monkeypatch.setenv("SOURCE_DATE_EPOCH", "yesterday")
    with pytest.raises(Ddi2SdmxError, match="SOURCE_DATE_EPOCH"):
        prepared_time()


def test_content_id_fingerprints() -> None:
    """Same bytes, same ID; different bytes, different ID."""
    assert content_id(b"a") == content_id(b"a")
    assert content_id(b"a") != content_id(b"b")
    assert content_id(b"a").startswith("DDI2SDMX_")
    assert len(content_id(b"a")) == len("DDI2SDMX_") + 16


def test_convert_twice_gives_identical_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With SOURCE_DATE_EPOCH set, SDMX and provenance files are identical."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1793102400")
    outputs = []
    for run in ("a", "b"):
        sdmx, prov = tmp_path / f"{run}.xml", tmp_path / f"{run}.ttl"
        convert(
            SERIES,
            physical_instance="pi-2025",
            lang=["en", "fr"],
            dataflow=True,
            output_sdmx=sdmx,
            output_prov=prov,
        )
        outputs.append((sdmx.read_bytes(), prov.read_bytes()))
    assert outputs[0] == outputs[1]
    header = found(etree.fromstring(outputs[0][0]).find(f"{MES}Header"))
    assert header.findtext(f"{MES}Prepared") == "2026-10-27T12:00:00Z"
    assert b"2026-10-27T12:00:00" in outputs[0][1]  # provenance time


def test_cli_prepared_flag_and_config(tmp_path: Path) -> None:
    """--prepared and the config key 'prepared' set the header time."""
    out = tmp_path / "dsd.xml"
    runner = CliRunner()
    args = ["convert", "--physical", str(SERIES), "--output-sdmx", str(out)]

    result = runner.invoke(main, [*args, "--prepared", "2026-10-27T08:00:00-04:00"])
    assert result.exit_code == 0, result.output
    prepared = etree.parse(str(out)).getroot().findtext(f".//{MES}Prepared")
    assert prepared == "2026-10-27T08:00:00-04:00"

    result = runner.invoke(main, [*args, "--prepared", "soon"])
    assert result.exit_code == 1
    assert "ISO 8601" in result.stderr

    cfg = tmp_path / "conv.toml"
    cfg.write_text(
        f'physical = "{SERIES.as_posix()}"\n'
        f'output_sdmx = "{out.as_posix()}"\n'
        "prepared = 2025-12-31T23:59:59Z\n",
        encoding="utf-8",
    )
    result = runner.invoke(main, ["convert", "--config", str(cfg)])
    assert result.exit_code == 0, result.output
    prepared = etree.parse(str(out)).getroot().findtext(f".//{MES}Prepared")
    assert prepared == "2025-12-31T23:59:59Z"

    cfg.write_text('physical = "x.xml"\nprepared = "today"\n', encoding="utf-8")
    result = runner.invoke(main, ["convert", "--config", str(cfg)])
    assert result.exit_code == 1
    assert "TOML date-time" in result.stderr
