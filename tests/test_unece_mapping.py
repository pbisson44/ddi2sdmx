"""The mapping follows the UNECE report on DDI and SDMX interoperability.

UNECE (2026), *Towards practical interoperability of SDMX and DDI for data
integration*, section 4.2 and table 5 map DDI-Codebook to an SDMX data
structure. These tests pin the decisions ddi2sdmx takes from it, for DDI-L
(both readers) and DDI-Codebook alike:

- a code's SDMX ID is its value, the key value the data holds
  (``catValu``, ``r:Value``), never the Category's name;
- a temporal variable (``var/@temporal``, ``isTemporal``) becomes the
  ``TIME_PERIOD`` time dimension.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.inspection import inspect_file

DATA = Path(__file__).parent / "data"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"

READERS = ["off"] + (["on"] if importlib.util.find_spec("ddi2sdmx_core") else [])


@pytest.fixture(params=READERS, ids=[f"core-{r}" for r in READERS])
def reader(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """Run the test with the lxml reader, and with the Rust one if installed."""
    monkeypatch.setenv("DDI2SDMX_CORE", request.param)
    return str(request.param)


def _lifecycle(tmp_path: Path) -> Path:
    """The DDI-L 3.3 fixture, with AGE turned into a temporal REF_YEAR and a
    Category that has a name."""
    text = (DATA / "ddi33_instance.xml").read_text(encoding="utf-8")
    edits = [
        (
            "<l:Variable>\n          <r:Agency>ca.example</r:Agency><r:ID>v-age</r:ID>",
            '<l:Variable isTemporal="true">\n'
            "          <r:Agency>ca.example</r:Agency><r:ID>v-age</r:ID>",
        ),
        ("<r:String>AGE</r:String>", "<r:String>REF_YEAR</r:String>"),
        (">Age in years<", ">Reference year<"),
        (">Âge en années<", ">Année de référence<"),
        (
            "<l:Category><r:Agency>ca.example</r:Agency><r:ID>cat-good</r:ID>"
            "<r:Version>1</r:Version>",
            "<l:Category><r:Agency>ca.example</r:Agency><r:ID>cat-good</r:ID>"
            "<r:Version>1</r:Version>"
            '<l:CategoryName><r:String xml:lang="en">GOOD</r:String></l:CategoryName>',
        ),
    ]
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path = tmp_path / "survey.xml"
    path.write_text(text, encoding="utf-8")
    return path


def _codebook(tmp_path: Path) -> Path:
    """The DDI-Codebook fixture with a temporal, coded YEAR variable."""
    text = (DATA / "ddi_codebook25.xml").read_text(encoding="utf-8")
    year = (
        '    <var ID="V6" name="YEAR" files="F2024 F2025" temporal="Y">\n'
        "      <labl>Survey year</labl>\n"
        '      <labl xml:lang="fr">Année de l\'enquête</labl>\n'
        "      <catgry><catValu>2024</catValu><labl>2024</labl></catgry>\n"
        "      <catgry><catValu>2025</catValu><labl>2025</labl></catgry>\n"
        '      <varFormat type="numeric" schema="other"/>\n'
        "    </var>\n"
        "  </dataDscr>"
    )
    text = text.replace("  </dataDscr>", year)
    path = tmp_path / "codebook.xml"
    path.write_text(text, encoding="utf-8")
    return path


def _dsd(result_bytes: bytes) -> etree._Element:
    root = etree.fromstring(result_bytes)
    (dsd,) = root.iter(f"{STR}DataStructure")
    return dsd


def _concept(root: etree._Element, concept_id: str) -> dict[str, str]:
    for concept in root.iter(f"{STR}Concept"):
        if concept.get("id") == concept_id:
            names = concept.findall(f"{COM}Name")
            return {str(n.get(LANG)): str(n.text) for n in names}
    raise AssertionError(f"no concept {concept_id}")


@pytest.mark.usefixtures("reader")
def test_a_code_id_is_its_value_not_its_category_name(tmp_path: Path) -> None:
    """Table 5: ``catValu`` (DDI-L ``r:Value``) gives the key value."""
    result = convert(_lifecycle(tmp_path), validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    codes = {
        c.get("id"): c.findtext(f"{COM}Name")
        for cl in root.iter(f"{STR}Codelist")
        if cl.get("id") == "CL_HEALTH_RATING"
        for c in cl.iter(f"{STR}Code")
    }
    assert codes == {"1": "Good", "2": "Poor"}


@pytest.mark.usefixtures("reader")
def test_a_temporal_variable_becomes_the_time_dimension(tmp_path: Path) -> None:
    """Table 5: ``var@temporal`` identifies the time dimension (DDI-L:
    ``isTemporal``). Its concept keeps the variable's names."""
    result = convert(_lifecycle(tmp_path), lang=["en", "fr"], validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    dsd = _dsd(result.sdmx_bytes)
    assert [t.get("id") for t in dsd.iter(f"{STR}TimeDimension")] == ["TIME_PERIOD"]
    components = {
        c.get("id")
        for kind in ("Dimension", "Attribute")
        for c in dsd.iter(f"{STR}{kind}")
    }
    assert "REF_YEAR" not in components
    assert _concept(root, "TIME_PERIOD") == {
        "en": "Reference year",
        "fr": "Année de référence",
    }
    assert result.stats.n_dimensions == 3  # PROV, GENHLTH and TIME_PERIOD


@pytest.mark.usefixtures("reader")
def test_naming_a_temporal_variable_keeps_it_an_ordinary_dimension(
    tmp_path: Path,
) -> None:
    """Choosing it with ``dimensions`` is a decision the mapping respects."""
    result = convert(_lifecycle(tmp_path), dimensions=["PROV", "REF_YEAR"])
    dsd = _dsd(result.sdmx_bytes)
    assert [d.get("id") for d in dsd.iter(f"{STR}Dimension")] == ["PROV", "REF_YEAR"]
    assert not list(dsd.iter(f"{STR}TimeDimension"))


def test_a_temporal_codebook_variable_becomes_the_time_dimension(
    tmp_path: Path,
) -> None:
    """DDI-Codebook ``temporal="Y"``: TIME_PERIOD, and the year codes (not
    SDMX time periods) do not become a codelist."""
    result = convert(
        _codebook(tmp_path), physical_instance="F2025", lang=["en", "fr"], validate=True
    )
    root = etree.fromstring(result.sdmx_bytes)
    dsd = _dsd(result.sdmx_bytes)
    assert [t.get("id") for t in dsd.iter(f"{STR}TimeDimension")] == ["TIME_PERIOD"]
    assert _concept(root, "TIME_PERIOD") == {
        "en": "Survey year",
        "fr": "Année de l'enquête",
    }
    codelists = {str(cl.get("id")) for cl in root.iter(f"{STR}Codelist")}
    assert not any("YEAR" in cl for cl in codelists)


def test_inspect_and_the_starter_config_show_the_time_variable(
    tmp_path: Path,
) -> None:
    """``inspect`` lists the time variable first, with the role ``time``."""
    from ddi2sdmx.inspection import starter_config

    info = inspect_file(_codebook(tmp_path))
    first = info.components[0]
    assert (first.name, first.role, first.representation) == ("YEAR", "time", "Time")
    assert 'time_dimension = true  # TIME_PERIOD is "YEAR"' in starter_config(
        info, tmp_path / "c.toml"
    )


def test_the_provenance_traces_time_period_to_its_variable(tmp_path: Path) -> None:
    """The TimeDimension is derived from the DDI variable it came from."""
    from rdflib import Graph, URIRef
    from rdflib.namespace import PROV

    out = tmp_path / "prov.ttl"
    convert(
        _codebook(tmp_path), physical_instance="F2025", agency_id="CA", output_prov=out
    )
    graph = Graph().parse(out)
    time_dims = {
        s
        for s in graph.subjects()
        if str(s).endswith(".TIME_PERIOD") and "TimeDimension" in str(s)
    }
    assert len(time_dims) == 1
    sources = set(graph.objects(time_dims.pop(), PROV.wasDerivedFrom))
    ids = {
        str(graph.value(s, URIRef("https://ddi2sdmx.example.org/prov#ddiId")))
        for s in sources
    }
    assert ids == {"V6"}
