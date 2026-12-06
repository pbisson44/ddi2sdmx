"""SDMX output must be valid SDMX-ML 3.0 with unique, resolvable IDs."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import Code, CodeList, Variable
from ddi2sdmx.transform.id_utils import (
    UniqueIds,
    agency_id,
    cl_id,
    code_id,
    ncname_id,
    sender_id,
)
from ddi2sdmx.transform.sdmx_builder import build_sdmx_xml, plan_structure
from ddi2sdmx.transform.validate import (
    schema_errors,
    structure_errors,
    validate_sdmx_bytes,
)
from tests.helpers import found

STR = "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"
NS = {
    "str": STR,
    "mes": "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message",
}
SERIES_XML = Path(__file__).parents[1] / "demo" / "Ireland_LFS_Series.xml"


def _ids(root: etree._Element, xpath: str) -> list[str]:
    return [found(e.get("id")) for e in root.findall(xpath, NS)]


# ---------------------------------------------------------------------------
# Whole conversions
# ---------------------------------------------------------------------------


def test_demo_output_is_schema_valid(lfs_xml_path: Path, irl_xml_path: Path) -> None:
    """The bundled demo converts to schema-valid SDMX-ML 3.0."""
    result = convert(
        lfs_xml_path,
        irl_xml_path,
        agency_id="IE_CSO",
        study_urn="urn:ddi:ie.cso:lfs:1",
    )
    root = etree.fromstring(result.sdmx_bytes)
    assert schema_errors(root) == []
    assert structure_errors(root) == []
    validate_sdmx_bytes(result.sdmx_bytes)


def test_time_dimension_is_schema_valid(lfs_xml_path: Path) -> None:
    """time_dimension adds a valid TIME_PERIOD after the other dimensions."""
    result = convert(lfs_xml_path, time_dimension=True, validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    dim_list = root.find(".//str:DimensionList", NS)
    assert dim_list is not None
    assert etree.QName(dim_list[-1]).localname == "TimeDimension"
    assert dim_list[-1].get("id") == "TIME_PERIOD"
    assert result.stats.n_dimensions == 5


@pytest.mark.slow
@pytest.mark.skipif(not SERIES_XML.exists(), reason="demo series file not present")
def test_large_series_is_valid() -> None:
    """A real 9,000-variable DDI-L series converts to valid SDMX."""
    with (
        pytest.warns(UserWarning, match="became dimensions"),
        pytest.warns(UserWarning, match="22 waves"),
    ):
        result = convert(SERIES_XML, validate=True)
    assert result.stats.n_merged > 0
    assert "Merged variables" in str(result.stats)
    assert result.stats.n_dimensions < result.stats.n_variables


# ---------------------------------------------------------------------------
# Dimension selection
# ---------------------------------------------------------------------------


def test_chosen_dimensions(lfs_xml_path: Path) -> None:
    """Only the named variables become dimensions; names ignore case."""
    result = convert(lfs_xml_path, dimensions=["sex", "REGION"], validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    assert _ids(root, ".//str:Dimension") == ["SEX", "REGION"]
    # Coded variables that are not dimensions keep their codelist.
    attr_enums = root.findall(
        ".//str:Attribute/str:LocalRepresentation/str:Enumeration", NS
    )
    assert attr_enums
    assert result.stats.n_dimensions == 2


def test_unknown_dimension_raises(lfs_xml_path: Path) -> None:
    """A dimension name that matches no variable is an error."""
    with pytest.raises(Ddi2SdmxError, match="NOPE"):
        convert(lfs_xml_path, dimensions=["SEX", "NOPE"])


# ---------------------------------------------------------------------------
# IDs
# ---------------------------------------------------------------------------


def test_code_ids_keep_data_values() -> None:
    """Code IDs keep case and leading digits so they match the data."""
    assert code_id("1") == "1"
    assert code_id("male") == "male"
    assert code_id("1.5") == "1_5"
    assert code_id("") == "EMPTY"


def test_ncname_ids_start_with_letter() -> None:
    """Concept and component IDs always start with a letter."""
    assert ncname_id("123") == "X_123"
    assert ncname_id("_x") == "X"
    assert ncname_id("my dsd", upper=False) == "my_dsd"
    assert cl_id("123 list") == "CL_123_LIST"


def test_agency_and_sender_ids() -> None:
    """Agency IDs may nest with dots; the header Sender may not."""
    assert agency_id("ie.cso") == "ie.cso"
    assert agency_id("1 bad.ok") == "X_1_bad.ok"
    assert agency_id("") == "AGENCY"
    assert sender_id("ie.cso") == "ie_cso"
    assert sender_id("") == "AGENCY"


def test_unique_ids_suffix_and_reserve() -> None:
    """Clashing IDs get suffixes; reserved IDs are never handed out."""
    ids = UniqueIds(["OBS_VALUE"])
    assert "OBS_VALUE" in ids
    assert [ids.claim("A"), ids.claim("A"), ids.claim("OBS_VALUE")] == [
        "A",
        "A_2",
        "OBS_VALUE_2",
    ]
    # Further clashes keep counting up, without reusing or skipping numbers.
    assert [ids.claim("A"), ids.claim("A")] == ["A_3", "A_4"]


def test_empty_values_get_a_valid_placeholder_id() -> None:
    """Empty input still gives a valid, recognisable ID of each kind."""
    assert ncname_id("", upper=False) == "EMPTY"
    assert ncname_id("***", upper=False) == "EMPTY"
    assert cl_id("") == "CL_EMPTY"


def _codelist(ddi_id: str, label: str, values: list[str]) -> CodeList:
    return CodeList(
        id=ddi_id, label=label, codes=[Code(value=v, label=v) for v in values]
    )


def test_clashing_names_get_unique_ids_and_correct_codelists() -> None:
    """Different codelists with one name stay distinct and correctly linked."""
    codelists = [
        _codelist("cl-a", "Yes No", ["1", "2"]),
        _codelist("cl-b", "Yes No", ["Y", "N"]),
        _codelist("cl-c", "Yes No", ["1", "2"]),  # identical to cl-a
        _codelist("cl-unused", "Unused", ["9"]),
    ]
    variables = [
        Variable(id="v1", name="Q", label="Q", codelist_ref="cl-a"),
        Variable(id="v2", name="Q", label="Q", codelist_ref="cl-b"),
        Variable(id="v3", name="Q", label="Q", codelist_ref="cl-c"),
        Variable(
            id="v4", name="OBS VALUE", label="clash", representation_type="Numeric"
        ),
    ]
    plan = plan_structure(variables, codelists)
    assert [cl.id for cl in plan.codelists] == ["CL_YES_NO", "CL_YES_NO_2"]
    assert [(c.id, c.codelist_id) for c in plan.components] == [
        ("Q", "CL_YES_NO"),
        ("Q_2", "CL_YES_NO_2"),
        ("OBS_VALUE_2", None),
    ]
    assert plan.components[0].source_ids == ["v1", "v3"]
    assert plan.n_merged == 1

    xml = build_sdmx_xml(variables, codelists, plan=plan)
    root = etree.fromstring(xml)
    assert schema_errors(root) == []
    assert structure_errors(root) == []


def test_duplicate_code_values_get_unique_ids() -> None:
    """Two codes that clean to the same ID inside one codelist are separated."""
    codelists = [_codelist("cl", "Odd", ["a b", "a_b"])]
    variables = [Variable(id="v", name="V", label="V", codelist_ref="cl")]
    plan = plan_structure(variables, codelists)
    assert [cid for cid, _ in plan.codelists[0].codes] == ["a_b", "a_b_2"]


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------


def test_header_uses_real_time_and_given_id() -> None:
    """Prepared and the message ID come from the caller or the clock."""
    variables = [Variable(id="v", name="V", label="V", codelist_ref="cl")]
    codelists = [_codelist("cl", "C", ["1"])]
    when = datetime(2026, 5, 9, 12, 30, tzinfo=UTC)
    root = etree.fromstring(
        build_sdmx_xml(variables, codelists, prepared=when, message_id="M1")
    )
    assert root.findtext(".//mes:Prepared", namespaces=NS) == "2026-05-09T12:30:00Z"
    assert root.findtext(".//mes:ID", namespaces=NS) == "M1"

    # By default the ID fingerprints the content: same content, same ID.
    first = etree.fromstring(build_sdmx_xml(variables, codelists))
    second = etree.fromstring(build_sdmx_xml(variables, codelists))
    other = etree.fromstring(build_sdmx_xml(variables, codelists, dsd_id="OTHER"))
    first_id = first.findtext(".//mes:ID", namespaces=NS)
    assert first_id == second.findtext(".//mes:ID", namespaces=NS)
    assert first_id != other.findtext(".//mes:ID", namespaces=NS)


def test_no_dimensions_warns() -> None:
    """A DSD without dimensions cannot be valid, so a warning is raised."""
    variables = [Variable(id="v", name="V", label="V")]
    with pytest.warns(UserWarning, match="no dimensions"):
        plan_structure(variables, [])


# ---------------------------------------------------------------------------
# The validator itself
# ---------------------------------------------------------------------------


def test_validator_catches_duplicates_and_dangling_refs(lfs_xml_path: Path) -> None:
    """Hand-broken output is rejected with a clear message."""
    root = etree.fromstring(convert(lfs_xml_path).sdmx_bytes)
    concepts = root.findall(".//str:Concept", NS)
    concepts[1].set("id", found(concepts[0].get("id")))
    enum = root.find(".//str:Enumeration", NS)
    assert enum is not None
    enum.text = "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=X:NONE(1.0)"

    problems = structure_errors(root)
    assert any("appears 2 times" in p for p in problems)
    assert any("unresolved codelist" in p for p in problems)
    assert any("unresolved concept" in p for p in problems)
    with pytest.raises(Ddi2SdmxError, match="validation failed"):
        validate_sdmx_bytes(etree.tostring(root))


def test_validator_reports_schema_errors(lfs_xml_path: Path) -> None:
    """SDMX 2.1 constructs are rejected by the 3.0 schema."""
    root = etree.fromstring(convert(lfs_xml_path).sdmx_bytes)
    for cl in root.iter(f"{{{STR}}}Codelist"):
        cl.set("isFinal", "true")
    assert any("isFinal" in e for e in schema_errors(root))


def test_validator_rejects_malformed_xml() -> None:
    """Bytes that are not XML fail validation."""
    with pytest.raises(Ddi2SdmxError, match="not well-formed"):
        validate_sdmx_bytes(b"<oops")


def test_validator_reports_sdmx1_failure(
    lfs_xml_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When sdmx1 is installed and fails, its error is reported."""
    import sys
    import types

    def boom(*_args: object, **_kwargs: object) -> None:
        raise ValueError("sdmx1 says no")

    fake = types.ModuleType("sdmx")
    fake.read_sdmx = boom  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "sdmx", fake)
    with pytest.raises(Ddi2SdmxError, match="sdmx1 says no"):
        validate_sdmx_bytes(convert(lfs_xml_path).sdmx_bytes)


# ---------------------------------------------------------------------------
# Each validator rule, checked on its own (found by mutation testing)
# ---------------------------------------------------------------------------


def _valid_root(lfs_xml_path: Path) -> etree._Element:
    root = etree.fromstring(
        convert(lfs_xml_path, dataflow=True, time_dimension=True).sdmx_bytes
    )
    assert structure_errors(root) == []
    return root


@pytest.mark.parametrize(
    "kind", ["ConceptScheme", "Codelist", "DataStructure", "Dataflow"]
)
def test_validator_catches_repeated_artefact(lfs_xml_path: Path, kind: str) -> None:
    """The same maintainable artefact twice in one message is reported."""
    root = _valid_root(lfs_xml_path)
    artefact = root.find(f".//{{{STR}}}{kind}")
    assert artefact is not None
    parent = artefact.getparent()
    assert parent is not None
    parent.append(etree.fromstring(etree.tostring(artefact)))
    assert any(f"duplicate {kind}" in e for e in structure_errors(root))


def test_validator_catches_duplicate_code(lfs_xml_path: Path) -> None:
    """Two codes with one ID in a codelist are reported."""
    root = _valid_root(lfs_xml_path)
    codes = root.findall(f".//{{{STR}}}Codelist/{{{STR}}}Code")
    codes[1].set("id", found(codes[0].get("id")))
    problems = structure_errors(root)
    assert any(p.startswith("Codelist ") and "appears 2 times" in p for p in problems)


@pytest.mark.parametrize("tag", ["Dimension", "TimeDimension", "Attribute", "Measure"])
def test_validator_catches_duplicate_component(lfs_xml_path: Path, tag: str) -> None:
    """Any component reusing another component's ID is reported."""
    root = _valid_root(lfs_xml_path)
    first_dim = root.find(f".//{{{STR}}}Dimension")
    target = root.findall(f".//{{{STR}}}{tag}")[-1]
    assert first_dim is not None
    assert target is not first_dim
    target.set("id", found(first_dim.get("id")))
    problems = structure_errors(root)
    assert any("component: id" in p for p in problems)


def test_validator_message_lists_ten_problems_then_counts(lfs_xml_path: Path) -> None:
    """A long list of problems shows the first ten and says how many more."""
    root = _valid_root(lfs_xml_path)
    for ref in root.iter(f"{{{STR}}}ConceptIdentity"):
        ref.text = "urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=X:Y(1).Z"
    for ref in root.iter(f"{{{STR}}}Enumeration"):
        ref.text = "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=X:Y(1)"
    n = len(structure_errors(root))
    assert n > 10
    with pytest.raises(Ddi2SdmxError) as exc_info:
        validate_sdmx_bytes(etree.tostring(root))
    message = exc_info.value.message
    assert message.count("unresolved") == 10
    assert message.endswith(f"... and {n - 10} more")


def test_validate_sdmx_success(lfs_xml_path: Path, tmp_path: Path) -> None:
    """validate_sdmx returns quietly for a valid SDMX file."""
    from ddi2sdmx.transform.validate import validate_sdmx

    out = tmp_path / "valid.xml"
    convert(lfs_xml_path, output_sdmx=out)
    validate_sdmx(out)
