"""TOML config files for repeatable conversions."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.config import load_config, read_config
from ddi2sdmx.exceptions import Ddi2SdmxError

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"


def _config(tmp_path: Path, body: str) -> Path:
    data_dir = tmp_path / "data"
    data_dir.mkdir(exist_ok=True)
    (data_dir / "series.xml").write_bytes(SERIES.read_bytes())
    cfg = tmp_path / "conv.toml"
    cfg.write_text(body, encoding="utf-8")
    return cfg


def test_load_config_maps_to_convert_arguments(tmp_path: Path) -> None:
    """Keys become convert() arguments; paths resolve next to the config."""
    cfg = _config(
        tmp_path,
        'physical = "data/series.xml"\n'
        'agency = "CA_STATCAN"\n'
        'lang = "fr"\n'
        'dimensions = ["SEX"]\n'
        'physical_instance = "pi-2025"\n'
        "dataflow = true\n",
    )
    kwargs = load_config(cfg)
    assert kwargs["physical_path"] == tmp_path / "data" / "series.xml"
    assert kwargs["agency_id"] == "CA_STATCAN"
    assert kwargs["lang"] == ["fr"]
    result = convert(**kwargs, validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    assert [d.get("id") for d in root.iter(f"{STR}Dimension")] == ["SEX"]
    assert root.find(f".//{STR}Dataflow") is not None


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ('physical = "x.xml"\ncolour = "red"\n', "Unknown key"),
        ('physical = "x.xml"\nvalidate = "yes"\n', "true or false"),
        ('physical = "x.xml"\nagency = ["A", "B"]\n', "must be a string"),
        ('physical = ["x.xml"]\n', "file path"),
        ('physical = "x.xml"\ndimensions = [1, 2]\n', "strings only"),
        ("physical = 3\n", "file path"),
        ("physical = [\n", "not valid TOML"),
        ('agency = "X"\n', "must set physical"),
    ],
)
def test_bad_configs_are_explained(tmp_path: Path, body: str, message: str) -> None:
    """Mistakes in a config file give a message naming the problem."""
    cfg = _config(tmp_path, body)
    with pytest.raises(Ddi2SdmxError, match=message):
        load_config(cfg)


def test_missing_config_file(tmp_path: Path) -> None:
    """A config path that does not exist is reported."""
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        read_config(tmp_path / "nope.toml")


def test_cli_flags_override_config(tmp_path: Path) -> None:
    """Values from the config apply unless the same flag is given."""
    cfg = _config(
        tmp_path,
        'physical = "data/series.xml"\n'
        'physical_instance = "pi-2025"\n'
        'output_sdmx = "out/dsd.xml"\n'
        "validate = true\n",
    )
    (tmp_path / "out").mkdir()
    runner = CliRunner()

    result = runner.invoke(main, ["convert", "--config", str(cfg)])
    assert result.exit_code == 0, result.output
    root = etree.parse(str(tmp_path / "out" / "dsd.xml")).getroot()
    assert [d.get("id") for d in root.iter(f"{STR}Dimension")] == ["SEX", "REGION"]
    assert "SDMX validation passed" in result.stderr

    result = runner.invoke(
        main,
        ["convert", "--config", str(cfg), "--physical-instance", "pi-2024"],
    )
    assert result.exit_code == 0, result.output
    root = etree.parse(str(tmp_path / "out" / "dsd.xml")).getroot()
    assert [d.get("id") for d in root.iter(f"{STR}Dimension")] == ["SEX"]


def test_cli_needs_a_file_from_somewhere() -> None:
    """Without --physical or --config, convert explains what is missing."""
    result = CliRunner().invoke(main, ["convert"])
    assert result.exit_code == 1
    assert "--physical" in result.stderr


def test_cli_reports_bad_config(tmp_path: Path) -> None:
    """A broken config file exits with its error message."""
    cfg = _config(tmp_path, "nonsense = 1\n")
    result = CliRunner().invoke(main, ["convert", "--config", str(cfg)])
    assert result.exit_code == 1
    assert "Unknown key" in result.stderr


def test_shipped_schema_matches_the_model() -> None:
    """config.schema.json is regenerated whenever the config model changes."""
    import json

    from ddi2sdmx.config import CONFIG_KEYS, config_json_schema

    shipped = Path(__file__).parents[1] / "src/ddi2sdmx/schemas/config.schema.json"
    schema = json.loads(shipped.read_text(encoding="utf-8"))
    assert schema == config_json_schema(), (
        'Regenerate it: uv run python -c "import json; from ddi2sdmx.config '
        "import config_json_schema as s; print(json.dumps(s(), indent=2, "
        'ensure_ascii=False))" > src/ddi2sdmx/schemas/config.schema.json'
    )
    assert set(schema["properties"]) == set(CONFIG_KEYS)
    assert schema["additionalProperties"] is False


def test_lang_and_dimensions_take_one_string_or_a_list(tmp_path: Path) -> None:
    """A single string is read as a one-item list."""
    cfg = _config(tmp_path, 'physical = "x.xml"\ndimensions = "SEX"\nlang = ["en"]\n')
    checked = read_config(cfg)
    assert checked["dimensions"] == ["SEX"]
    assert checked["lang"] == ["en"]
    assert checked["physical"] == tmp_path / "x.xml"
