"""Element-level provenance: every SDMX item traces back to DDI."""

from __future__ import annotations

import json
from pathlib import Path

import pyoxigraph as ox
import pytest
from lxml import etree
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF

from ddi2sdmx import convert
from ddi2sdmx.provenance.prov_builder import DDI2SDMX, PROV
from tests.strategies import (
    CodeListSpec,
    CodeSpec,
    Survey,
    Texts,
    VariableSpec,
    fragments,
    write_fragment_instance,
)

DATA = Path(__file__).parent / "data"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"


def _run(tmp_path: Path, source: Path, suffix: str = ".ttl", **kwargs: object) -> Graph:
    prov = tmp_path / f"prov{suffix}"
    result = convert(source, output_prov=prov, dataflow=True, **kwargs)  # type: ignore[arg-type]
    assert result.prov_graph is not None
    return result.prov_graph


def _sdmx_codes(source: Path, **kwargs: object) -> set[str]:
    root = etree.fromstring(convert(source, **kwargs).sdmx_bytes)  # type: ignore[arg-type]
    agency_version = {
        cl.get("id"): (cl.get("agencyID"), cl.get("version"))
        for cl in root.iter(f"{STR}Codelist")
    }
    return {
        "urn:sdmx:org.sdmx.infomodel.codelist.Code="
        f"{agency_version[cl.get('id')][0]}:{cl.get('id')}"
        f"({agency_version[cl.get('id')][1]}).{code.get('id')}"
        for cl in root.iter(f"{STR}Codelist")
        for code in cl.iter(f"{STR}Code")
    }


def test_every_code_traces_to_its_ddi_code(tmp_path: Path) -> None:
    """Each SDMX code is an entity derived from a DDI code with URN and line."""
    source = DATA / "series_two_waves.xml"
    graph = _run(tmp_path, source, physical_instance="pi-2025")
    codes = {str(s) for s in graph.subjects(DDI2SDMX.sdmxType, Literal("Code"))}
    assert codes == _sdmx_codes(source, physical_instance="pi-2025")
    male = URIRef(
        "urn:sdmx:org.sdmx.infomodel.codelist.Code=ca.example:CL_SEX(1.0.0).1"
    )
    ddi = graph.value(male, PROV.wasDerivedFrom)
    assert ddi == URIRef("urn:ddi:ca.example:c-m:1")
    assert graph.value(ddi, DDI2SDMX.line) == Literal(33)
    assert graph.value(ddi, DDI2SDMX.ddiType) == Literal("Code")
    assert str(graph.value(ddi, DDI2SDMX.inFile)).endswith("source_series_two_waves")


def test_components_and_concepts_trace_to_variables(tmp_path: Path) -> None:
    """Dimensions, attributes and concepts come from their DDI variables;
    the DSD and Dataflow are members of the output."""
    graph = _run(tmp_path, DATA / "ddi31_instance.xml", lang=["en", "fr"])
    kinds = {str(o) for o in graph.objects(None, DDI2SDMX.sdmxType)}
    assert {"Codelist", "Code", "Concept", "Dimension", "DataStructure"} <= kinds
    assert "Dataflow" in kinds
    dims = list(graph.subjects(DDI2SDMX.sdmxType, Literal("Dimension")))
    for dim in dims:
        sources = list(graph.objects(dim, PROV.wasDerivedFrom))
        assert sources
        assert all(str(s).startswith("urn:ddi:ca.example:") for s in sources)
        assert all(graph.value(s, DDI2SDMX.line) for s in sources)
    output = next(graph.subjects(RDF.type, PROV.Entity))  # any entity
    assert output is not None
    members = set(graph.objects(None, PROV.hadMember))
    assert set(dims) <= members


def test_codebook_items_are_traced_by_file_and_line(tmp_path: Path) -> None:
    """DDI-Codebook has no URNs: items are named by ID, with their line."""
    graph = _run(tmp_path, DATA / "ddi_codebook25.xml", physical_instance="F2025")
    concept = URIRef(
        "urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept="
        "ca.example:CS_HEALTH_SURVEY_2025(1.0.0).SEX"
    )
    ddi = graph.value(concept, PROV.wasDerivedFrom)
    assert str(ddi).endswith("ddi_Variable_V1")
    assert graph.value(ddi, DDI2SDMX.line) == Literal(21)


def test_merged_variables_all_count_as_sources(tmp_path: Path) -> None:
    """A component made from two DDI variables derives from both."""
    codes = (CodeSpec("1", Texts("Yes", None)),)
    survey = Survey(
        (CodeListSpec("cl-0", Texts("Answer", None), codes),),
        (
            VariableSpec("v-q1", "ANSWER", Texts("Answer", None), 0, "Code"),
            VariableSpec("v-q2", "ANSWER", Texts("Answer", None), 0, "Code"),
        ),
    )
    path = tmp_path / "merged.xml"
    path.write_bytes(write_fragment_instance(fragments(survey)))
    graph = _run(tmp_path, path)
    dim = next(graph.subjects(DDI2SDMX.sdmxType, Literal("Dimension")))
    sources = {str(s) for s in graph.objects(dim, PROV.wasDerivedFrom)}
    assert sources == {"urn:ddi:ca.example:v-q1:1", "urn:ddi:ca.example:v-q2:1"}


def test_activity_records_tool_settings_and_hashes(tmp_path: Path) -> None:
    """Tool version, settings (file names only) and two hashes per input."""
    from ddi2sdmx import __version__

    graph = _run(tmp_path, DATA / "series_two_waves.xml", physical_instance="pi-2024")
    activity = next(graph.subjects(DDI2SDMX.toolVersion, None))
    assert str(graph.value(activity, DDI2SDMX.toolVersion)) == __version__
    settings = json.loads(str(graph.value(activity, DDI2SDMX.settings)))
    assert settings["physical"] == "series_two_waves.xml"  # a name, not a path
    assert settings["physical_instance"] == "pi-2024"
    assert settings["format"] == "sdmx-ml-3.0"
    assert len(list(graph.objects(None, DDI2SDMX.blake3))) == 1
    assert len(list(graph.objects(None, DDI2SDMX.sha256))) == 1


@pytest.mark.parametrize("suffix", [".ttl", ".jsonld"])
def test_provenance_files_are_reproducible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, suffix: str
) -> None:
    """Same input and time: the same Turtle or JSON-LD bytes; JSON-LD
    holds the same graph."""
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1793102400")
    files = []
    for run in ("a", "b"):
        folder = tmp_path / run
        folder.mkdir()
        graph = _run(
            folder, DATA / "series_two_waves.xml", suffix, physical_instance="pi-2025"
        )
        files.append((folder / f"prov{suffix}").read_bytes())
    assert files[0] == files[1]
    if suffix == ".jsonld":
        nodes = json.loads(files[0])
        assert isinstance(nodes, list)
        assert nodes
        # Read back by another library (rdflib 7.6 warns on its own JSON-LD).
        reread = list(ox.parse(files[0], format=ox.RdfFormat.JSON_LD))
        assert len(reread) == len(graph)


def test_questions_trace_to_the_file_they_came_from(
    tmp_path: Path, lfs_xml_path: Path, irl_xml_path: Path
) -> None:
    """A concept described by a question derives from that QuestionItem.

    The questionnaire has the same file name as the DDI file, in another
    folder: the two stay separate sources.
    """
    questionnaire = tmp_path / "q" / "LFS.xml"
    questionnaire.parent.mkdir()
    questionnaire.write_bytes(irl_xml_path.read_bytes())
    result = convert(
        lfs_xml_path,
        questionnaire_path=questionnaire,
        output_prov=tmp_path / "prov.ttl",
    )
    graph = result.prov_graph
    assert graph is not None
    assert result.stats.n_questions_linked > 0
    sources = {
        str(s).rsplit("#", 1)[1] for s in graph.subjects(PROV.value, Literal("LFS.xml"))
    }
    assert sources == {"source_LFS", "source_LFS_2"}
    questions = set(graph.subjects(DDI2SDMX.ddiType, Literal("QuestionItem")))
    assert len(questions) == result.stats.n_questions_linked
    for question in questions:
        assert str(graph.value(question, DDI2SDMX.inFile)).endswith("#source_LFS_2")
        assert graph.value(question, DDI2SDMX.byteStart) is not None
        users = [
            graph.value(s, DDI2SDMX.sdmxType)
            for s in graph.subjects(PROV.wasDerivedFrom, question)
        ]
        assert users
        assert set(users) == {Literal("Concept")}
