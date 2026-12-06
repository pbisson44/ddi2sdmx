"""ddi2sdmx inspect: look before converting, then write a starter config."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx.cli import main
from ddi2sdmx.config import load_config
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.inspection import inspect_file, starter_config

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"


def test_inspect_lists_waves_and_components() -> None:
    """Waves, components, roles and code counts are reported."""
    info = inspect_file(SERIES)
    assert info.ddi_version == "3.3"
    assert info.agency == "ca.example"
    assert [(w.id, w.label, w.n_variables) for w in info.waves] == [
        ("pi-2024", "Survey 2024", 2),
        ("pi-2025", "Survey 2025", 2),
    ]
    rows = [(c.name, c.role, c.representation, c.n_codes) for c in info.components]
    assert rows == [
        ("SEX", "dimension", "Code", 2),
        ("INCOME", "attribute", "Numeric", 0),
        ("REGION", "dimension", "Code", 2),
    ]


def test_inspect_one_wave_and_language() -> None:
    """A wave narrows the components; lang picks label language."""
    info = inspect_file(SERIES, lang="fr", physical_instance="pi-2024")
    assert [c.name for c in info.components] == ["SEX", "INCOME"]
    assert info.components[1].label == "Revenu total"


def test_inspect_missing_file(tmp_path: Path) -> None:
    """Inspecting a missing file is a clear error."""
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        inspect_file(tmp_path / "nope.xml")


def test_starter_config_round_trip(tmp_path: Path) -> None:
    """The starter config loads, and uncommenting choices takes effect."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    source = data_dir / "series.xml"
    source.write_bytes(SERIES.read_bytes())
    cfg = tmp_path / "conv.toml"
    cfg.write_text(starter_config(inspect_file(source), cfg), encoding="utf-8")

    text = cfg.read_text(encoding="utf-8")
    assert text.startswith("#:schema https://")  # editors check keys with it
    assert 'physical = "data/series.xml"' in text
    assert '# physical_instance = "pi-2025"' in text
    kwargs = load_config(cfg)
    assert kwargs["dimensions"] == []  # nothing chosen yet: automatic

    text = text.replace(
        '# physical_instance = "pi-2025"', 'physical_instance = "pi-2025"'
    )
    text = text.replace('  # "REGION",', '  "REGION",')
    cfg.write_text(text, encoding="utf-8")
    kwargs = load_config(cfg)
    assert kwargs["physical_instance"] == "pi-2025"
    assert kwargs["dimensions"] == ["REGION"]


def test_starter_config_sets_the_wave_inspected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Inspecting one wave writes a config for that wave, dated by
    SOURCE_DATE_EPOCH when it is set."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1793102400")  # 2026-10-27
    cfg = tmp_path / "conv.toml"
    text = starter_config(inspect_file(SERIES, physical_instance="Survey 2024"), cfg)
    assert "on 2026-10-27." in text
    assert '\nphysical_instance = "pi-2024"' in text
    assert '# physical_instance = "pi-2025"' in text
    cfg.write_text(text, encoding="utf-8")
    assert load_config(cfg)["physical_instance"] == "pi-2024"


def test_starter_config_uses_absolute_path_far_away(tmp_path: Path) -> None:
    """Data outside the config's folder is referenced by absolute path."""
    cfg = tmp_path / "configs" / "conv.toml"
    cfg.parent.mkdir()
    text = starter_config(inspect_file(SERIES), cfg)
    assert f'physical = "{SERIES.resolve().as_posix()}"' in text


def test_cli_inspect_tables_json_and_config(tmp_path: Path) -> None:
    """The inspect command prints tables or JSON and writes a config once."""
    runner = CliRunner()
    result = runner.invoke(main, ["inspect", str(SERIES)])
    assert result.exit_code == 0, result.output
    assert "pi-2025" in result.output
    assert "REGION" in result.output

    result = runner.invoke(main, ["inspect", str(SERIES), "--json"])
    assert json.loads(result.output)["waves"][0]["id"] == "pi-2024"

    cfg = tmp_path / "c.toml"
    result = runner.invoke(main, ["inspect", str(SERIES), "--write-config", str(cfg)])
    assert result.exit_code == 0
    assert cfg.exists()
    result = runner.invoke(main, ["inspect", str(SERIES), "--write-config", str(cfg)])
    assert result.exit_code == 1
    assert "already exists" in result.stderr

    result = runner.invoke(main, ["inspect", str(tmp_path / "nope.xml")])
    assert result.exit_code == 1
