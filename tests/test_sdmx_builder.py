"""Tests for ddi2sdmx.transform.sdmx_builder."""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.variable import parse_codelists, parse_variables
from ddi2sdmx.transform.sdmx_builder import build_sdmx_xml


def _build_lfs_xml(lfs_xml_path: Path) -> bytes:
    """Helper: parse LFS and build SDMX XML."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    codelists = parse_codelists(lfs_xml_path, ns)
    return build_sdmx_xml(
        variables=variables,
        codelists=codelists,
        agency_id="IE_CSO",
        dsd_id="DSD_LFS",
    )


def test_output_is_valid_xml(lfs_xml_path: Path) -> None:
    """build_sdmx_xml must return parseable XML bytes."""
    xml_bytes = _build_lfs_xml(lfs_xml_path)
    root = etree.fromstring(xml_bytes)
    assert root is not None


def test_output_contains_codelist(lfs_xml_path: Path) -> None:
    """Output XML must contain at least one Codelist element."""
    xml_bytes = _build_lfs_xml(lfs_xml_path)
    root = etree.fromstring(xml_bytes)
    ns = {"str": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"}
    codelists = root.findall(".//str:Codelist", ns)
    assert len(codelists) > 0


def test_output_contains_data_structure(lfs_xml_path: Path) -> None:
    """Output XML must contain a DataStructure element."""
    xml_bytes = _build_lfs_xml(lfs_xml_path)
    root = etree.fromstring(xml_bytes)
    ns = {"str": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"}
    ds = root.find(".//str:DataStructure", ns)
    assert ds is not None


def test_output_contains_concept_scheme(lfs_xml_path: Path) -> None:
    """Output XML must contain a ConceptScheme element."""
    xml_bytes = _build_lfs_xml(lfs_xml_path)
    root = etree.fromstring(xml_bytes)
    ns = {"str": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"}
    cs = root.find(".//str:ConceptScheme", ns)
    assert cs is not None


def test_study_urn_annotation(lfs_xml_path: Path) -> None:
    """When study_urn is given, the DSD must contain an annotation."""
    ns_map = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns_map)
    codelists = parse_codelists(lfs_xml_path, ns_map)
    xml_bytes = build_sdmx_xml(
        variables=variables,
        codelists=codelists,
        study_urn="urn:ddi:ie.cso:lfs:2020",
    )
    root = etree.fromstring(xml_bytes)
    ns = {"com": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common"}
    ann_texts = root.findall(".//com:AnnotationText", ns)
    urns = [a.text for a in ann_texts if a.text and "urn:ddi" in a.text]
    assert urns


def test_sdmx1_roundtrip(lfs_xml_path: Path, tmp_path: Path) -> None:
    """If sdmx1 is installed, the output must pass sdmx.read_sdmx()."""
    sdmx = pytest.importorskip("sdmx")
    xml_bytes = _build_lfs_xml(lfs_xml_path)
    out = tmp_path / "test.xml"
    out.write_bytes(xml_bytes)
    # sdmx.read_sdmx raises on failure; success means valid. Given a path it
    # leaves the file open, so hand it one we close.
    with out.open("rb") as fh:
        sdmx.read_sdmx(fh, format="XML")


def test_dsd_name_parameter(lfs_xml_path: Path) -> None:
    """dsd_name must appear as the DSD Name element text."""
    ns_map = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns_map)
    codelists = parse_codelists(lfs_xml_path, ns_map)
    xml_bytes = build_sdmx_xml(
        variables=variables,
        codelists=codelists,
        dsd_id="DSD_LFS",
        dsd_name="Ireland Labour Force Survey 2020",
    )
    root = etree.fromstring(xml_bytes)
    ns = {
        "str": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure",
        "com": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common",
    }
    dsd = root.find(".//str:DataStructure", ns)
    assert dsd is not None
    name_elem = dsd.find("com:Name", ns)
    assert name_elem is not None
    assert name_elem.text == "Ireland Labour Force Survey 2020"


def test_concept_description_emitted(lfs_xml_path: Path) -> None:
    """A variable with question_text must produce a com:Description in the concept."""
    from ddi2sdmx.model import Variable

    var_with_question = Variable(
        id="V_TEST",
        name="TEST",
        label="Test Variable",
        question_text="Are you currently employed?",
    )
    with pytest.warns(UserWarning, match="no dimensions"):
        xml_bytes = build_sdmx_xml(
            variables=[var_with_question],
            codelists=[],
            dsd_id="DSD_TEST",
        )
    root = etree.fromstring(xml_bytes)
    ns = {"com": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common"}
    descriptions = root.findall(".//com:Description", ns)
    texts = [d.text for d in descriptions if d.text]
    assert any("currently employed" in t for t in texts)


def test_concept_description_from_concept_ref(lfs_xml_path: Path) -> None:
    """A variable with concept_description must produce a com:Description."""
    from ddi2sdmx.model import Variable

    var_with_concept = Variable(
        id="V_HH",
        name="HH",
        label="Household",
        concept_description="A person considered a member of the household.",
    )
    with pytest.warns(UserWarning, match="no dimensions"):
        xml_bytes = build_sdmx_xml(
            variables=[var_with_concept],
            codelists=[],
            dsd_id="DSD_TEST",
        )
    root = etree.fromstring(xml_bytes)
    ns = {"com": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common"}
    descriptions = root.findall(".//com:Description", ns)
    texts = [d.text for d in descriptions if d.text]
    assert any("member of the household" in t for t in texts)


def test_code_id_is_the_code_value_not_the_category_name(lfs_xml_path: Path) -> None:
    """A code's SDMX ID is its value, the key value the data holds.

    The Category name is the name of what the code means, so it does not
    become the ID (UNECE, 2026, Towards practical interoperability of SDMX
    and DDI, table 5: ``catValu`` gives the key value).
    """
    from ddi2sdmx.model import Code, CodeList, Variable

    cl = CodeList(
        id="CL_EDLEVEL",
        label="Education Level",
        codes=[
            Code(value="1", label="Primary or below", sdmx_name="PRIMARY"),
            Code(value="2", label="Lower secondary", sdmx_name=""),
        ],
    )
    var = Variable(
        id="V1", name="EDLEVEL", label="Education", codelist_ref="CL_EDLEVEL"
    )
    xml_bytes = build_sdmx_xml(
        variables=[var],
        codelists=[cl],
        dsd_id="DSD_TEST",
    )
    root = etree.fromstring(xml_bytes)
    ns = {"str": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"}
    codes = root.findall(".//str:Code", ns)
    ids = {c.get("id") for c in codes}
    assert ids == {"1", "2"}
