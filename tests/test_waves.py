"""One wave of a series file, Dataflow output and artefact versions."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.transform.validate import structure_errors
from tests.helpers import found

SERIES = Path(__file__).parent / "data" / "series_two_waves.xml"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"


def _ids(root: etree._Element, tag: str) -> list[str]:
    return [found(e.get("id")) for e in root.iter(f"{STR}{tag}")]


@pytest.mark.parametrize(
    ("wave", "dims", "attrs", "dsd_id"),
    [
        ("pi-2024", ["SEX"], ["INCOME"], "SURVEY_2024"),
        ("survey 2025", ["SEX", "REGION"], [], "SURVEY_2025"),
    ],
)
def test_one_wave_only(
    wave: str, dims: list[str], attrs: list[str], dsd_id: str
) -> None:
    """Only the chosen wave's variables are used; ID or label selects it."""
    result = convert(SERIES, physical_instance=wave, validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    assert _ids(root, "Dimension") == dims
    assert _ids(root, "Attribute") == attrs
    assert _ids(root, "DataStructure") == [dsd_id]
    assert result.stats.n_variables == len(dims) + len(attrs)


def test_wave_name_becomes_dsd_name_in_each_language() -> None:
    """The wave's title names the DSD, in every requested language."""
    root = etree.fromstring(
        convert(SERIES, physical_instance="pi-2025", lang=["en", "fr"]).sdmx_bytes
    )
    dsd = root.find(f".//{STR}DataStructure")
    assert dsd is not None
    names = [n.text for n in dsd.findall(f"{COM}Name")]
    assert names == ["Survey 2025", "Enquête 2025"]


@pytest.mark.parametrize("lang", [["fr"], ["fr", "en"], ["en"]])
def test_wave_id_does_not_follow_the_language(lang: list[str]) -> None:
    """The DSD ID comes from the wave's first title, whatever the language."""
    root = etree.fromstring(
        convert(SERIES, physical_instance="Enquête 2024", lang=lang).sdmx_bytes
    )
    assert _ids(root, "DataStructure") == ["SURVEY_2024"]


def test_unknown_wave_lists_the_choices() -> None:
    """An unknown wave is an error that shows every available wave."""
    with pytest.raises(Ddi2SdmxError) as exc_info:
        convert(SERIES, physical_instance="2026")
    assert "pi-2024  Survey 2024" in exc_info.value.message
    assert "pi-2025  Survey 2025" in exc_info.value.message


def test_whole_series_warns_that_waves_are_merged() -> None:
    """Without a wave, all variables are used and a warning says so. The
    DSD is named after its ID, not after the first wave."""
    with pytest.warns(UserWarning, match="2 waves"):
        result = convert(SERIES)
    assert result.stats.n_variables == 3
    dsd = etree.fromstring(result.sdmx_bytes).find(f".//{STR}DataStructure")
    assert dsd is not None
    assert dsd.findtext(f"{COM}Name") == "SERIES TWO WAVES"


def test_codelists_counts_those_of_the_wave() -> None:
    """The summary counts the codelists of the wave, not of the file."""
    assert convert(SERIES, physical_instance="pi-2024").stats.n_codelists == 1
    assert convert(SERIES, physical_instance="pi-2025").stats.n_codelists == 2


def test_a_dataflow_id_implies_a_dataflow() -> None:
    """convert(dataflow_id=...) writes the Dataflow, as --dataflow-id does."""
    root = etree.fromstring(
        convert(SERIES, physical_instance="pi-2024", dataflow_id="DF_X").sdmx_bytes
    )
    assert _ids(root, "Dataflow") == ["DF_X"]


def test_dataflow_points_at_the_dsd() -> None:
    """--dataflow writes a valid Dataflow referencing the DSD and version."""
    result = convert(
        SERIES,
        physical_instance="pi-2024",
        dataflow=True,
        artefact_version="2.0.0",
        validate=True,
    )
    root = etree.fromstring(result.sdmx_bytes)
    df = root.find(f".//{STR}Dataflow")
    assert df is not None
    assert df.get("id") == "DF_SURVEY_2024"
    assert df.get("version") == "2.0.0"
    assert df.findtext(f"{STR}Structure", "").endswith(
        "DataStructure=ca.example:SURVEY_2024(2.0.0)"
    )
    assert {e.get("version") for e in root.iter() if e.get("agencyID")} == {"2.0.0"}


def test_dataflow_custom_id_and_default_name() -> None:
    """A custom Dataflow ID is used; without a wave title, a generic name."""
    from ddi2sdmx.model import Variable
    from ddi2sdmx.transform.sdmx_builder import build_sdmx_xml

    var = Variable(id="v", name="V", label="V", representation_type="Text")
    root = etree.fromstring(
        build_sdmx_xml(
            [var],
            [],
            dsd_id="DSD_X",
            dataflow=True,
            dataflow_id="my flow",
            time_dimension=True,
        )
    )
    df = root.find(f".//{STR}Dataflow")
    assert df is not None
    assert df.get("id") == "my_flow"
    assert df.findtext(f"{COM}Name") == "Dataflow for DSD_X"


def test_validator_catches_dataflow_without_dsd() -> None:
    """A Dataflow whose DSD is not in the message is reported."""
    root = etree.fromstring(
        convert(SERIES, physical_instance="pi-2024", dataflow=True).sdmx_bytes
    )
    structure = root.find(f".//{STR}Dataflow/{STR}Structure")
    assert structure is not None
    structure.text = found(structure.text).replace("SURVEY_2024", "MISSING")
    assert any("points at no DSD" in e for e in structure_errors(root))


def test_cli_wave_dataflow_and_version(tmp_path: Path) -> None:
    """The new CLI flags reach convert()."""
    out = tmp_path / "out.xml"
    result = CliRunner().invoke(
        main,
        [
            "convert",
            "--physical",
            str(SERIES),
            "--physical-instance",
            "Survey 2025",
            "--dataflow-id",
            "DF_TEST",
            "--artefact-version",
            "3.0.0",
            "--lang",
            "fr",
            "--lang",
            "en",
            "--output-sdmx",
            str(out),
            "--validate",
        ],
    )
    assert result.exit_code == 0, result.output
    root = etree.parse(str(out)).getroot()
    assert _ids(root, "Dataflow") == ["DF_TEST"]
    concept = root.find(f".//{STR}Concept[@id='REGION']")
    assert concept is not None
    assert [n.text for n in concept.findall(f"{COM}Name")] == ["Région", "Region"]


def test_wave_without_variables_is_an_error() -> None:
    """A wave that lists no variables cannot make a DSD."""
    ddi31 = SERIES.parent / "ddi31_instance.xml"
    with pytest.raises(Ddi2SdmxError, match="lists no variables"):
        convert(ddi31, physical_instance="pi-2025")


def test_ambiguous_wave_title_is_an_error(tmp_path: Path) -> None:
    """Two waves with the same title cannot be chosen by title."""
    twin = tmp_path / "twin.xml"
    twin.write_text(
        SERIES.read_text(encoding="utf-8").replace("Survey 2025", "Survey 2024"),
        encoding="utf-8",
    )
    with pytest.raises(Ddi2SdmxError, match="matches several waves"):
        convert(twin, physical_instance="Survey 2024")
    # The ID still picks one unambiguously.
    assert convert(twin, physical_instance="pi-2025").stats.n_variables == 2
