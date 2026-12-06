"""Details of convert() and the structure plan that users rely on.

Most of these were found by mutation testing: each one pins down a
behaviour that could change without any other test noticing.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from unittest.mock import patch

import pytest
from lxml import etree
from rdflib.namespace import PROV

from ddi2sdmx import ConversionStats, convert
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import Code, CodeList, Variable
from ddi2sdmx.transform.sdmx_builder import (
    MANY_DIMENSIONS,
    build_sdmx_xml,
    plan_structure,
)
from tests.helpers import found, xml_syntax_error

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def test_demo_stats_are_exact(lfs_xml_path: Path, irl_xml_path: Path) -> None:
    """The bundled demo gives known numbers."""
    stats = convert(lfs_xml_path, irl_xml_path).stats
    assert (stats.n_variables, stats.n_codelists) == (5, 4)
    assert (stats.n_dimensions, stats.n_attributes) == (4, 1)
    assert (stats.n_questions_linked, stats.n_merged) == (3, 0)


def test_defaults_dsd_id_language_and_no_extras(
    tmp_path: Path, lfs_xml_path: Path
) -> None:
    """Without options: DSD ID from the file name, English, no Dataflow."""
    src = tmp_path / "my survey-2024.xml"
    src.write_bytes(lfs_xml_path.read_bytes())
    root = etree.fromstring(convert(src).sdmx_bytes)
    dsd = root.find(f".//{STR}DataStructure")
    assert dsd is not None
    assert dsd.get("id") == "MY_SURVEY-2024"
    assert dsd.get("version") == "1.0.0"
    assert {n.get(XML_LANG) for n in root.iter(f"{COM}Name")} == {"en"}
    assert root.find(f".//{STR}Dataflow") is None
    assert root.find(f".//{STR}TimeDimension") is None


def test_given_ids_keep_their_case(lfs_xml_path: Path) -> None:
    """A DSD or concept-scheme ID you choose is not uppercased."""
    root = etree.fromstring(convert(lfs_xml_path, dsd_id="lfs_dsd").sdmx_bytes)
    assert found(root.find(f".//{STR}DataStructure")).get("id") == "lfs_dsd"
    assert found(root.find(f".//{STR}ConceptScheme")).get("id") == "CS_lfs_dsd"
    var = Variable(id="v", name="V", label="V", codelist_ref="cl")
    cl = CodeList(id="cl", label="C", codes=[Code(value="1", label="One")])
    root = etree.fromstring(build_sdmx_xml([var], [cl], cs_id="my_cs"))
    assert found(root.find(f".//{STR}ConceptScheme")).get("id") == "my_cs"


def test_builder_defaults_and_header() -> None:
    """build_sdmx_xml defaults, and a header any registry accepts."""
    import re

    var = Variable(id="v", name="V", label="V", codelist_ref="cl")
    cl = CodeList(id="cl", label="C", codes=[Code(value="1", label="One")])
    root = etree.fromstring(build_sdmx_xml([var], [cl]))
    dsd = root.find(f".//{STR}DataStructure")
    assert dsd is not None
    assert (dsd.get("id"), dsd.get("agencyID"), dsd.get("version")) == (
        "DSD",
        "AGENCY",
        "1.0.0",
    )
    assert root.find(f".//{STR}TimeDimension") is None
    assert root.find(f".//{STR}Dataflow") is None
    assert {n.get(XML_LANG) for n in root.iter(f"{COM}Name")} == {"en"}

    mes = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message}"
    assert re.fullmatch(r"DDI2SDMX_[0-9A-F]{16}", found(root.findtext(f".//{mes}ID")))
    assert root.findtext(f".//{mes}Test") == "false"
    assert found(root.findtext(f".//{mes}Prepared")).endswith("Z")  # UTC
    sender = root.find(f".//{mes}Sender")
    assert sender is not None
    assert sender.get("id") == "AGENCY"
    root = etree.fromstring(build_sdmx_xml([var], [cl], agency_id="ie.cso"))
    assert found(root.find(f".//{mes}Sender")).get("id") == "ie_cso"


def test_study_urn_reaches_the_output(lfs_xml_path: Path) -> None:
    """convert(study_urn=...) is written as a DSD annotation."""
    root = etree.fromstring(
        convert(lfs_xml_path, study_urn="urn:ddi:ie.cso:lfs:9").sdmx_bytes
    )
    texts = [t.text for t in root.iter(f"{COM}AnnotationText")]
    assert texts == ["urn:ddi:ie.cso:lfs:9"]


def test_provenance_from_convert(
    tmp_path: Path, lfs_xml_path: Path, irl_xml_path: Path
) -> None:
    """convert() returns the graph and records both source files."""
    out = tmp_path / "prov.ttl"
    result = convert(lfs_xml_path, irl_xml_path, output_prov=out)
    assert result.prov_graph is not None
    values = {str(o) for o in result.prov_graph.objects(None, PROV.value)}
    assert {lfs_xml_path.name, irl_xml_path.name} <= values
    assert "Ireland_LabourSurvey.xml" in out.read_text(encoding="utf-8")
    assert convert(lfs_xml_path).prov_graph is None


def test_own_label_beats_concept_label(tmp_path: Path) -> None:
    """A variable's own label is kept; its Concept only fills gaps."""
    f = tmp_path / "x.xml"
    f.write_text(
        '<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"'
        ' xmlns:l="ddi:logicalproduct:3_3" xmlns:pi="ddi:physicalinstance:3_3"'
        ' xmlns:c="ddi:conceptualcomponent:3_3">'
        "<Fragment><pi:PhysicalInstance><r:ID>PI</r:ID></pi:PhysicalInstance></Fragment>"
        "<Fragment><c:Concept><r:ID>C1</r:ID>"
        "<r:Label><r:Content>Concept label</r:Content></r:Label>"
        "<r:Description><r:Content>Concept text</r:Content></r:Description>"
        "</c:Concept></Fragment>"
        "<Fragment><l:Variable><r:ID>V1</r:ID>"
        "<l:VariableName><r:String>V</r:String></l:VariableName>"
        "<r:Label><r:Content>Own label</r:Content></r:Label>"
        "<r:ConceptReference><r:ID>C1</r:ID></r:ConceptReference>"
        "</l:Variable></Fragment></FragmentInstance>",
        encoding="utf-8",
    )
    root = etree.fromstring(convert(f, time_dimension=True).sdmx_bytes)
    concept = root.find(f".//{STR}Concept[@id='V']")
    assert concept is not None
    assert concept.findtext(f"{COM}Name") == "Own label"
    assert concept.findtext(f"{COM}Description") == "Concept text"


# ---------------------------------------------------------------------------
# plan_structure
# ---------------------------------------------------------------------------


def _coded(n: int) -> tuple[list[Variable], list[CodeList]]:
    cl = CodeList(id="cl", label="C", codes=[Code(value="1", label="One")])
    return [
        Variable(id=f"v{i}", name=f"V{i}", label=f"V{i}", codelist_ref="cl")
        for i in range(n)
    ], [cl]


def test_dimension_names_with_spaces_match() -> None:
    """--dimension accepts a DDI-L name with spaces, in any case."""
    var = Variable(id="v", name="Employment Status", label="E", codelist_ref="cl")
    other = Variable(id="w", name="Sex", label="S", codelist_ref="cl")
    _, cls = _coded(0)
    plan = plan_structure([var, other], cls, ["employment status"])
    assert [c.id for c in plan.dimensions] == ["EMPLOYMENT_STATUS"]


def test_same_name_different_type_stays_separate() -> None:
    """Uncoded variables share a name but not a type: two components."""
    a = Variable(id="a", name="X", label="X", representation_type="Numeric")
    b = Variable(id="b", name="X", label="X", representation_type="Text")
    c = Variable(id="c", name="X", label="X", representation_type="Numeric")
    plan = plan_structure([a, b, c], [], time_dimension=True)
    assert [(p.id, p.source_ids) for p in plan.components] == [
        ("X", ["a", "c"]),
        ("X_2", ["b"]),
    ]


def test_time_period_name_is_reserved_only_with_time_dimension() -> None:
    """A variable called TIME_PERIOD is renamed only when the time dimension is on."""
    var = Variable(id="t", name="TIME_PERIOD", label="T", codelist_ref="cl")
    _, cls = _coded(0)
    with_time = plan_structure([var], cls, time_dimension=True)
    without = plan_structure([var], cls)
    assert with_time.components[0].id == "TIME_PERIOD_2"
    assert without.components[0].id == "TIME_PERIOD"


def test_many_dimensions_warning_threshold() -> None:
    """The warning starts above MANY_DIMENSIONS and never when dimensions are chosen."""
    at_limit, cls = _coded(MANY_DIMENSIONS)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        plan_structure(at_limit, cls)
    over, cls = _coded(MANY_DIMENSIONS + 1)
    with pytest.warns(UserWarning, match=f"{MANY_DIMENSIONS + 1} coded variables"):
        plan_structure(over, cls)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        plan_structure(over, cls, [v.name for v in over])


def test_conversion_stats_str_with_quarters() -> None:
    """__str__ includes a Quarters line when quarters are populated."""
    stats = ConversionStats(
        n_variables=2,
        n_codelists=1,
        n_dimensions=1,
        n_attributes=1,
        n_questions_linked=0,
        ddi_version="3.3",
        quarters=["Q1 2020", "Q2 2020"],
    )
    text = str(stats)
    assert "Q1 2020" in text
    assert "Q2 2020" in text


def test_convert_generic_exception_in_detect(lfs_xml_path: Path) -> None:
    """A non-Ddi2SdmxError from format detection is wrapped."""
    with (
        patch(
            "ddi2sdmx.frontends.detect_format",
            side_effect=RuntimeError("unexpected"),
        ),
        pytest.raises(Ddi2SdmxError) as exc_info,
    ):
        convert(lfs_xml_path)
    assert "valid XML" in exc_info.value.message


def test_convert_xml_syntax_error_in_parse_document(
    lfs_xml_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An XMLSyntaxError while parsing is wrapped as Ddi2SdmxError."""
    monkeypatch.setenv("DDI2SDMX_CORE", "off")  # the Python reader is patched
    with (
        patch(
            "ddi2sdmx.frontends.ddi_lifecycle.parse_document",
            side_effect=xml_syntax_error(),
        ),
        pytest.raises(Ddi2SdmxError) as exc_info,
    ):
        convert(lfs_xml_path)
    assert "valid XML" in exc_info.value.message


def test_convert_questionnaire_not_found(lfs_xml_path: Path, tmp_path: Path) -> None:
    """A missing questionnaire_path raises Ddi2SdmxError."""
    missing = tmp_path / "no_questionnaire.xml"
    with pytest.raises(Ddi2SdmxError) as exc_info:
        convert(lfs_xml_path, questionnaire_path=missing)
    assert "File not found" in exc_info.value.message


def test_convert_questionnaire_xml_syntax_error(
    lfs_xml_path: Path, irl_xml_path: Path
) -> None:
    """An XMLSyntaxError from parse_questionnaire is wrapped as Ddi2SdmxError."""
    with (
        patch(
            "ddi2sdmx.parser.question.parse_questionnaire",
            side_effect=xml_syntax_error(),
        ),
        pytest.raises(Ddi2SdmxError) as exc_info,
    ):
        convert(lfs_xml_path, questionnaire_path=irl_xml_path)
    assert "valid XML" in exc_info.value.message


def test_convert_populates_quarters(
    lfs_xml_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """convert() records quarters found in labels as YYYY-Qn."""
    monkeypatch.setenv("DDI2SDMX_CORE", "off")  # the Python reader is patched
    from ddi2sdmx.model import DdiDocument, PhysicalInstance, Variable

    fake_doc = DdiDocument(
        physical_instances=[PhysicalInstance(id="PI", label="PI")],
        variables=[
            Variable(id="V1", name="V1", label="Employment Status Q1 2020"),
            Variable(id="V2", name="V2", label="Employment 2020 q1"),
            Variable(id="V3", name="V3", label="Hours 2021Q4"),
        ],
    )
    with (
        patch("ddi2sdmx.frontends.ddi_lifecycle.parse_document", return_value=fake_doc),
        pytest.warns(UserWarning, match="no dimensions"),
    ):
        result = convert(lfs_xml_path)
    assert result.stats.quarters == ["2020-Q1", "2021-Q4"]


def test_convert_validate_checks_output_bytes(
    lfs_xml_path: Path, tmp_path: Path
) -> None:
    """With validate=True, the written output is checked in its format."""
    out = tmp_path / "out.xml"
    with patch("ddi2sdmx.backends.validate_output") as mock_val:
        result = convert(lfs_xml_path, output_sdmx=out, validate=True)
    mock_val.assert_called_once_with(result.sdmx_bytes, "sdmx-ml-3.0", frozenset())
    assert out.read_bytes() == result.sdmx_bytes
