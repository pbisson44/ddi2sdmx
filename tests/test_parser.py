"""Tests for the ddi2sdmx parser layer."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import Code, CodeList
from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.fragments import elem_id, iter_objects, local_name, namespace_of
from ddi2sdmx.parser.physical import (
    parse_all_physical_instances,
    parse_data_relationships,
    parse_physical_instance,
)
from ddi2sdmx.parser.question import parse_questionnaire
from ddi2sdmx.parser.variable import (
    parse_categories,
    parse_codelists,
    parse_concepts,
    parse_variables,
    resolve_code_labels,
)
from tests.helpers import ddi33_file

DATA = Path(__file__).parent / "data"


_OPEN = (
    '<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"'
    ' xmlns:l="ddi:logicalproduct:3_3" xmlns:pi="ddi:physicalinstance:3_3">'
)


def _write(tmp_path: Path, body: str) -> Path:
    f = tmp_path / "in.xml"
    f.write_text(_OPEN + body + "</FragmentInstance>", encoding="utf-8")
    return f


def test_parse_variables_count(lfs_xml_path: Path) -> None:
    """The LFS file has exactly 5 variables."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    assert len(variables) == 5


def test_parse_codelists_count(lfs_xml_path: Path) -> None:
    """The LFS file has exactly 4 codelists."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    codelists = parse_codelists(lfs_xml_path, ns)
    assert len(codelists) == 4


def test_variable_has_label(lfs_xml_path: Path) -> None:
    """Every variable must have a non-empty label."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    for var in variables:
        assert var.label, f"Variable {var.id} has no label"


def test_codelist_has_codes(lfs_xml_path: Path) -> None:
    """Every codelist must contain at least one code."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    codelists = parse_codelists(lfs_xml_path, ns)
    for cl in codelists:
        assert cl.codes, f"Codelist {cl.id} has no codes"


def test_parse_physical_instance(lfs_xml_path: Path) -> None:
    """parse_physical_instance must return a PhysicalInstance."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    pi = parse_physical_instance(lfs_xml_path, ns)
    assert pi.id
    assert pi.label


def test_parse_questionnaire(irl_xml_path: Path) -> None:
    """The questionnaire file has 3 question items."""
    ns = build_ns(detect_ddi_version(irl_xml_path))
    questions = parse_questionnaire(irl_xml_path, ns)
    assert len(questions) == 3


def test_questionnaire_text_not_empty(irl_xml_path: Path) -> None:
    """Every question must have non-empty text."""
    ns = build_ns(detect_ddi_version(irl_xml_path))
    questions = parse_questionnaire(irl_xml_path, ns)
    for q_id, q in questions.items():
        assert q.text, f"Question {q_id} has no text"


def test_variable_codelist_ref(lfs_xml_path: Path) -> None:
    """The employment status variable must link to a codelist."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    empstat = next((v for v in variables if "EMPSTAT" in v.id), None)
    assert empstat is not None
    assert empstat.codelist_ref is not None


def test_physical_instance_agency(lfs_xml_path: Path) -> None:
    """parse_physical_instance must populate the agency field from r:Agency."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    pi = parse_physical_instance(lfs_xml_path, ns)
    assert pi.agency == "ie.cso"


def test_parse_categories_empty_when_no_fragments(lfs_xml_path: Path) -> None:
    """parse_categories returns an empty dict for files with no Category fragments."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    cats = parse_categories(lfs_xml_path, ns)
    assert isinstance(cats, dict)


def test_parse_concepts_empty_when_no_fragments(lfs_xml_path: Path) -> None:
    """parse_concepts returns an empty dict for files with no Concept fragments."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    concepts = parse_concepts(lfs_xml_path, ns)
    assert isinstance(concepts, dict)


def test_code_labels_not_uuid(lfs_xml_path: Path) -> None:
    """Code labels must not look like raw UUIDs (8-4-4-4-12 hex)."""
    import re

    uuid_re = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        re.IGNORECASE,
    )
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    cats = parse_categories(lfs_xml_path, ns)
    codelists = parse_codelists(lfs_xml_path, ns, cats)
    for cl in codelists:
        for code in cl.codes:
            assert not uuid_re.match(code.label), (
                f"Code {code.value!r} in {cl.id!r} has a UUID label: {code.label!r}"
            )


def test_parse_categories_with_category_fragments(tmp_path: Path) -> None:
    """parse_categories returns labels and names when Category fragments are present."""
    ddi = textwrap.dedent("""\
        <?xml version="1.0" encoding="UTF-8"?>
        <FragmentInstance xmlns="ddi:instance:3_3"
            xmlns:r="ddi:reusable:3_3"
            xmlns:lp="ddi:logicalproduct:3_3">
          <Fragment>
            <lp:Category isUniversallyUnique="true">
              <r:ID>cat-abc-123</r:ID>
              <lp:CategoryName>
                <r:String xml:lang="en">CAT_A</r:String>
              </lp:CategoryName>
              <r:Label><r:Content xml:lang="en">Category Alpha</r:Content></r:Label>
            </lp:Category>
          </Fragment>
          <Fragment>
            <lp:Category isUniversallyUnique="true">
              <r:ID>cat-def-456</r:ID>
              <r:Label><r:Content xml:lang="en">Category Beta</r:Content></r:Label>
            </lp:Category>
          </Fragment>
        </FragmentInstance>
    """)
    p = tmp_path / "cats.xml"
    p.write_text(ddi, encoding="utf-8")
    ns = build_ns(detect_ddi_version(p))
    cats = parse_categories(p, ns)
    assert len(cats) == 2
    assert cats["cat-abc-123"] == ("CAT_A", "Category Alpha")
    assert cats["cat-def-456"] == ("", "Category Beta")


def test_parse_codelists_resolves_category_labels(tmp_path: Path) -> None:
    """Code labels must be resolved from Category fragments, not raw UUIDs."""
    ddi = textwrap.dedent("""\
        <?xml version="1.0" encoding="UTF-8"?>
        <FragmentInstance xmlns="ddi:instance:3_3"
            xmlns:r="ddi:reusable:3_3"
            xmlns:lp="ddi:logicalproduct:3_3">
          <Fragment>
            <lp:Category isUniversallyUnique="true">
              <r:ID>uuid-employed</r:ID>
              <lp:CategoryName><r:String xml:lang="en">EMP</r:String></lp:CategoryName>
              <r:Label><r:Content xml:lang="en">Employed</r:Content></r:Label>
            </lp:Category>
          </Fragment>
          <Fragment>
            <lp:CodeList isUniversallyUnique="true">
              <r:ID>CL_STATUS</r:ID>
              <r:CodeListName><r:String xml:lang="en">Status</r:String></r:CodeListName>
              <lp:Code codeValue="1">
                <r:CategoryReference><r:ID>uuid-employed</r:ID></r:CategoryReference>
              </lp:Code>
            </lp:CodeList>
          </Fragment>
        </FragmentInstance>
    """)
    p = tmp_path / "cl.xml"
    p.write_text(ddi, encoding="utf-8")
    ns = build_ns(detect_ddi_version(p))
    cats = parse_categories(p, ns)
    codelists = parse_codelists(p, ns, cats)
    assert len(codelists) == 1
    code = codelists[0].codes[0]
    assert code.label == "Employed"
    assert code.sdmx_name == "EMP"


def test_parse_concepts_finds_fragments(tmp_path: Path) -> None:
    """parse_concepts returns Concept objects when cc-namespace fragments exist."""
    ddi = textwrap.dedent("""\
        <?xml version="1.0" encoding="UTF-8"?>
        <FragmentInstance xmlns="ddi:instance:3_3"
            xmlns:r="ddi:reusable:3_3"
            xmlns:cc="ddi:conceptualcomponent:3_3">
          <Fragment>
            <cc:Concept isUniversallyUnique="true">
              <r:ID>con-001</r:ID>
              <cc:ConceptName>
                <r:String xml:lang="en">Household</r:String>
              </cc:ConceptName>
              <r:Label><r:Content xml:lang="en">Resident</r:Content></r:Label>
              <r:Description>
                <r:Content xml:lang="en">A person resident in the household.</r:Content>
              </r:Description>
            </cc:Concept>
          </Fragment>
        </FragmentInstance>
    """)
    p = tmp_path / "concepts.xml"
    p.write_text(ddi, encoding="utf-8")
    ns = build_ns(detect_ddi_version(p))
    concepts = parse_concepts(p, ns)
    assert "con-001" in concepts
    c = concepts["con-001"]
    assert c.name == "Household"
    assert c.label == "Resident"
    assert c.description == "A person resident in the household."


def test_every_object_in_a_scheme_inherits_its_agency(tmp_path: Path) -> None:
    """Each Variable in a scheme gets the scheme's agency, not only the first.

    Releasing parsed objects once dropped the scheme's r:Agency along with
    the first Variable, so later ones fell back to an outer agency.
    """
    from ddi2sdmx.frontends import read_document

    path = tmp_path / "agency.xml"
    path.write_text(
        '<ddi:DDIInstance xmlns:ddi="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"'
        ' xmlns:l="ddi:logicalproduct:3_3" xmlns:s="ddi:studyunit:3_3">'
        "<s:StudyUnit><r:Agency>top</r:Agency><r:ID>su</r:ID>"
        "<l:LogicalProduct><r:ID>lp</r:ID>"
        "<l:VariableScheme><r:Agency>vs</r:Agency><r:ID>scheme</r:ID>"
        + "".join(
            f"<l:Variable><r:ID>v{i}</r:ID><l:VariableName><r:String>V{i}"
            "</r:String></l:VariableName></l:Variable>"
            for i in range(3)
        )
        + "</l:VariableScheme></l:LogicalProduct></s:StudyUnit></ddi:DDIInstance>",
        encoding="utf-8",
    )
    _fmt, doc = read_document(path)
    assert [v.urn for v in doc.variables] == [f"urn:ddi:vs:v{i}:1" for i in range(3)]


def test_elem_id_from_child_element() -> None:
    """elem_id finds the ID in a <r:ID> child element when no id attribute."""
    r_ns = "ddi:reusable:3_3"
    elem = etree.fromstring(
        f'<Variable xmlns:r="{r_ns}"><r:ID>CHILD_ID</r:ID></Variable>'
    )
    assert elem_id(elem, r_ns) == "CHILD_ID"


def test_elem_id_missing_returns_empty() -> None:
    """elem_id returns empty string when neither attribute nor child ID exists."""
    r_ns = "ddi:reusable:3_3"
    elem = etree.fromstring("<Variable/>")
    assert elem_id(elem, r_ns) == ""


def test_local_name_without_namespace() -> None:
    """local_name returns the tag as-is when it has no Clark-notation namespace."""
    assert local_name("Fragment") == "Fragment"


def test_namespace_without_namespace() -> None:
    """namespace_of returns empty string for a tag with no namespace."""
    assert namespace_of("Fragment") == ""


def test_parse_all_physical_instances_no_pi_raises(tmp_path: Path) -> None:
    """parse_all_physical_instances raises Ddi2SdmxError when no PI found."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:Variable id="V1" agency="A" version="1.0">'
        "<lp:VariableName><r:String>Age</r:String></lp:VariableName>"
        "</lp:Variable>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    with pytest.raises(Ddi2SdmxError) as exc_info:
        parse_all_physical_instances(f, ns)
    assert "PhysicalInstance" in exc_info.value.message


def test_parse_data_relationships_finds_nested(lfs_xml_path: Path) -> None:
    """parse_data_relationships also finds DRs nested in a PhysicalInstance."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    result = parse_data_relationships(lfs_xml_path, ns)
    assert list(result) == ["DR_LFS_MAIN"]
    assert "V_SEX" in result["DR_LFS_MAIN"].variable_refs


def test_parse_questionnaire_skips_non_question_fragments(tmp_path: Path) -> None:
    """parse_questionnaire ignores Variable and other non-QuestionItem fragments."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:Variable id="V1" agency="A" version="1.0">'
        "<lp:VariableName><r:String>Age</r:String></lp:VariableName>"
        "</lp:Variable>"
        "</Fragment>"
        "<Fragment>"
        '<dc:QuestionItem id="Q1" agency="A" version="1.0">'
        "<dc:QuestionText><dc:LiteralText>"
        "<dc:Text>How old are you?</dc:Text>"
        "</dc:LiteralText></dc:QuestionText>"
        "</dc:QuestionItem>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    questions = parse_questionnaire(f, ns)
    assert "Q1" in questions
    assert "V1" not in questions


def test_parse_questionnaire_skips_question_without_id(tmp_path: Path) -> None:
    """parse_questionnaire skips QuestionItems with no id attribute."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        "<dc:QuestionItem>"  # no id
        "<dc:QuestionText><dc:LiteralText>"
        "<dc:Text>No ID?</dc:Text>"
        "</dc:LiteralText></dc:QuestionText>"
        "</dc:QuestionItem>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    assert parse_questionnaire(f, ns) == {}


def test_parse_questionnaire_filters_needed_ids(irl_xml_path: Path) -> None:
    """parse_questionnaire with needed_q_ids returns only the requested questions."""
    ns = build_ns(detect_ddi_version(irl_xml_path))
    all_q = parse_questionnaire(irl_xml_path, ns)
    if len(all_q) < 2:
        pytest.skip("need ≥2 questions to test filtering")
    first_id = next(iter(all_q))
    filtered = parse_questionnaire(irl_xml_path, ns, needed_q_ids={first_id})
    assert first_id in filtered
    assert len(filtered) == 1


def test_extract_question_text_r_ns_literal_text(tmp_path: Path) -> None:
    """_extract_question_text uses r:LiteralText fallback inside QuestionText."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<dc:QuestionItem id="Q1" agency="A" version="1.0">'
        "<dc:QuestionText>"
        "<r:LiteralText>"  # r: instead of dc: LiteralText
        "<dc:Text>What is your job?</dc:Text>"
        "</r:LiteralText>"
        "</dc:QuestionText>"
        "</dc:QuestionItem>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    questions = parse_questionnaire(f, ns)
    assert questions["Q1"].text == "What is your job?"


def test_extract_question_text_r_ns_text_elem(tmp_path: Path) -> None:
    """_extract_question_text uses r:Text fallback inside LiteralText."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<dc:QuestionItem id="Q1" agency="A" version="1.0">'
        "<dc:QuestionText>"
        "<dc:LiteralText>"
        "<r:Text>r-ns text content</r:Text>"  # r: instead of dc: Text
        "</dc:LiteralText>"
        "</dc:QuestionText>"
        "</dc:QuestionItem>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    questions = parse_questionnaire(f, ns)
    assert questions["Q1"].text == "r-ns text content"


def test_extract_question_text_fallback_r_text(tmp_path: Path) -> None:
    """_extract_question_text falls back to any r:Text when no QuestionText."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<dc:QuestionItem id="Q1" agency="A" version="1.0">'
        "<r:Text>Fallback text</r:Text>"
        "</dc:QuestionItem>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    questions = parse_questionnaire(f, ns)
    assert questions["Q1"].text == "Fallback text"


def test_extract_question_text_returns_empty(tmp_path: Path) -> None:
    """_extract_question_text returns '' when no text content is found."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<dc:QuestionItem id="Q1" agency="A" version="1.0">'
        "</dc:QuestionItem>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    questions = parse_questionnaire(f, ns)
    assert questions["Q1"].text == ""


def test_variable_without_id_is_skipped(tmp_path: Path) -> None:
    """Variables with no id attribute and no r:ID child are silently skipped."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        "<lp:Variable>"  # no id
        "<lp:VariableName><r:String>Age</r:String></lp:VariableName>"
        "</lp:Variable>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    assert parse_variables(f, ns) == []


def test_variable_r_ns_variable_name(tmp_path: Path) -> None:
    """Variables using r:VariableName (instead of lp:VariableName) are parsed."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:Variable id="V1" agency="A" version="1.0">'
        "<r:VariableName><r:String>RegionCode</r:String></r:VariableName>"
        "</lp:Variable>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    variables = parse_variables(f, ns)
    assert variables[0].name == "RegionCode"


def test_variable_label_from_r_label_content(tmp_path: Path) -> None:
    """Variables use r:Label/r:Content for label when present."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:Variable id="V2" agency="A" version="1.0">'
        "<lp:VariableName><r:String>SEX</r:String></lp:VariableName>"
        "<r:Label><r:Content>Sex of respondent</r:Content></r:Label>"
        "</lp:Variable>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    variables = parse_variables(f, ns)
    assert variables[0].label == "Sex of respondent"


def test_variable_datetime_representation(tmp_path: Path) -> None:
    """Variables with DateTimeRepresentation get representation_type 'DateTime'."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:Variable id="V3" agency="A" version="1.0">'
        "<lp:VariableName><r:String>INTERVIEW_DATE</r:String></lp:VariableName>"
        "<lp:VariableRepresentation>"
        "<r:DateTimeRepresentation/>"
        "</lp:VariableRepresentation>"
        "</lp:Variable>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    variables = parse_variables(f, ns)
    assert variables[0].representation_type == "DateTime"


def test_codelist_without_id_is_skipped(tmp_path: Path) -> None:
    """CodeLists with no id are silently skipped."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        "<lp:CodeList>"  # no id
        '<lp:Code codeValue="1"><r:CategoryReference><r:ID>CAT1</r:ID>'
        "</r:CategoryReference></lp:Code>"
        "</lp:CodeList>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    assert parse_codelists(f, ns) == []


def test_codelist_label_from_citation(tmp_path: Path) -> None:
    """CodeLists fall back to r:Citation/r:Title/r:String for their label."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:CodeList id="CL1" agency="A" version="1.0">'
        "<r:Citation>"
        "<r:Title><r:String>Sex Codelist</r:String></r:Title>"
        "</r:Citation>"
        '<lp:Code codeValue="1"><r:CategoryReference><r:ID>CAT1</r:ID>'
        "</r:CategoryReference></lp:Code>"
        "</lp:CodeList>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    cls = parse_codelists(f, ns)
    assert cls[0].label == "Sex Codelist"


def test_codelist_label_from_codelist_name(tmp_path: Path) -> None:
    """CodeLists fall back to r:CodeListName/r:String for their label."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:CodeList id="CL2" agency="A" version="1.0">'
        "<r:CodeListName><r:String>Region Names</r:String></r:CodeListName>"
        '<lp:Code codeValue="IE"><r:CategoryReference><r:ID>CAT_IE</r:ID>'
        "</r:CategoryReference></lp:Code>"
        "</lp:CodeList>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    cls = parse_codelists(f, ns)
    assert cls[0].label == "Region Names"


def test_code_value_from_r_value_child(tmp_path: Path) -> None:
    """Code value is read from r:Value child element when codeValue attribute absent."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:CodeList id="CL3" agency="A" version="1.0">'
        "<lp:Code>"  # no codeValue attribute
        "<r:Value>M</r:Value>"
        "<r:CategoryReference><r:ID>CAT_M</r:ID></r:CategoryReference>"
        "</lp:Code>"
        "</lp:CodeList>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    cls = parse_codelists(f, ns)
    assert cls[0].codes[0].value == "M"


def test_code_without_value_is_skipped(tmp_path: Path) -> None:
    """Code elements with no value (attribute or child) are silently skipped."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:CodeList id="CL4" agency="A" version="1.0">'
        "<lp:Code>"  # no value anywhere
        "<r:CategoryReference><r:ID>CAT_X</r:ID></r:CategoryReference>"
        "</lp:Code>"
        "</lp:CodeList>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    cls = parse_codelists(f, ns)
    assert cls[0].codes == []


def test_parse_all_physical_instances_success(lfs_xml_path: Path) -> None:
    """parse_all_physical_instances returns instances when PIs are present."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    instances = parse_all_physical_instances(lfs_xml_path, ns)
    assert len(instances) >= 1
    assert instances[0].id


def test_parse_data_relationships_with_fragments(tmp_path: Path) -> None:
    """parse_data_relationships returns dict when DR fragments are present."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:DataRelationship id="DR1" agency="A" version="1.0">'
        "<r:VariableReference>"
        "<r:Agency>A</r:Agency><r:ID>V1</r:ID><r:Version>1.0</r:Version>"
        "</r:VariableReference>"
        "</lp:DataRelationship>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    result = parse_data_relationships(f, ns)
    assert "DR1" in result
    assert len(result["DR1"].variable_refs) == 1


def test_codelist_label_from_r_label_content(tmp_path: Path) -> None:
    """CodeLists read label from r:Label/r:Content when present."""
    f = ddi33_file(
        tmp_path,
        "<Fragment>"
        '<lp:CodeList id="CL5" agency="A" version="1.0">'
        "<r:Label><r:Content>Direct label</r:Content></r:Label>"
        '<lp:Code codeValue="1"><r:CategoryReference><r:ID>CAT1</r:ID>'
        "</r:CategoryReference></lp:Code>"
        "</lp:CodeList>"
        "</Fragment>",
    )
    ns = build_ns("3.3")
    cls = parse_codelists(f, ns)
    assert cls[0].label == "Direct label"


def test_deeply_nested_xml_is_refused(tmp_path: Path) -> None:
    """Nesting past the safe limit is an error, not a slow parse."""
    deep = "<l:Note>" * 1000 + "x" + "</l:Note>" * 1000
    f = _write(
        tmp_path, f"<Fragment><l:Variable><r:ID>V</r:ID>{deep}</l:Variable></Fragment>"
    )
    with pytest.raises(Ddi2SdmxError, match="valid XML"):
        parse_variables(f, build_ns("3.3"))


def test_wave_with_nested_data_relationship(lfs_xml_path: Path) -> None:
    """A PhysicalInstance listing variables inline still selects them."""
    result = convert(lfs_xml_path, physical_instance="PI_LFS_2020", validate=True)
    assert result.stats.n_variables == 5


def test_parse_all_physical_instances_reads_label_and_agency() -> None:
    """Each wave's title, agency and DataRelationship IDs are read."""
    waves = parse_all_physical_instances(
        DATA / "series_two_waves.xml", build_ns("3.3"), "fr"
    )
    assert [(w.id, w.label, w.dr_ref_ids) for w in waves] == [
        ("pi-2024", "Enquête 2024", ["dr-2024"]),
        ("pi-2025", "Enquête 2025", ["dr-2025"]),
    ]
    assert waves[0].labels == {"en": "Survey 2024", "fr": "Enquête 2024"}


def test_data_relationship_lists_each_variable_once(tmp_path: Path) -> None:
    """Repeated variable references in a DataRelationship are kept once, in order."""
    ref = "<l:VariableUsedReference><r:ID>{}</r:ID></l:VariableUsedReference>"
    f = _write(
        tmp_path,
        "<Fragment><l:DataRelationship><r:ID>DR</r:ID>"
        + "".join(ref.format(v) for v in ("A", "B", "A", "C", "B"))
        + "</l:DataRelationship></Fragment>",
    )
    drs = parse_data_relationships(f, build_ns("3.3"))
    assert drs["DR"].variable_refs == ["A", "B", "C"]


def test_unknown_category_does_not_stop_later_codes() -> None:
    """A code whose Category is missing keeps its label; the next still resolves."""
    cl = CodeList(
        id="cl",
        label="L",
        codes=[
            Code(value="1", label="cat-missing", category_ref="cat-missing"),
            Code(value="2", label="cat-2", category_ref="cat-2"),
        ],
    )
    resolve_code_labels([cl], {"cat-2": ("TWO", "Two")}, {"cat-2": {"en": "Two"}})
    assert [(c.label, c.sdmx_name, c.labels) for c in cl.codes] == [
        ("cat-missing", "", {}),
        ("Two", "TWO", {"en": "Two"}),
    ]


def test_code_without_value_is_skipped_not_fatal(tmp_path: Path) -> None:
    """A code with no value is dropped; the codes after it are kept."""
    f = _write(
        tmp_path,
        "<Fragment><l:CodeList><r:ID>CL</r:ID>"
        "<l:Code><r:ID>c0</r:ID></l:Code>"
        "<l:Code><r:ID>c1</r:ID><r:Value>1</r:Value></l:Code>"
        "<l:Code><r:ID>c2</r:ID><r:Value>2</r:Value></l:Code>"
        "</l:CodeList></Fragment>",
    )
    cl = parse_codelists(f, build_ns("3.3"))[0]
    assert [(c.value, c.label, c.parent) for c in cl.codes] == [
        ("1", "1", ""),
        ("2", "2", ""),
    ]


def test_references_with_empty_id_are_ignored(tmp_path: Path) -> None:
    """An empty r:ID in a reference means no reference, not a crash."""
    f = _write(
        tmp_path,
        "<Fragment><l:Variable><r:ID>V</r:ID>"
        "<l:VariableName><r:String>V</r:String></l:VariableName>"
        "<r:CodeListReference><r:ID></r:ID></r:CodeListReference>"
        "<r:QuestionReference><r:ID/></r:QuestionReference>"
        "</l:Variable></Fragment>"
        "<Fragment><l:CodeList><r:ID>CL</r:ID>"
        "<l:Code><r:CategoryReference><r:ID/></r:CategoryReference>"
        "<r:Value>1</r:Value></l:Code></l:CodeList></Fragment>",
    )
    var = parse_variables(f, build_ns("3.3"))[0]
    assert (var.codelist_ref, var.question_ref) == (None, None)
    assert var.representation_type == "Text"
    code = parse_codelists(f, build_ns("3.3"))[0].codes[0]
    assert (code.category_ref, code.label) == ("", "1")


def test_iter_objects_frees_what_it_has_yielded() -> None:
    """Processed objects are emptied and dropped, so memory stays flat."""
    seen = []
    parents: list[object] = []
    for _type, elem in iter_objects(
        DATA / "ddi33_instance.xml", build_ns("3.3"), {"Variable", "Category"}
    ):
        parent = elem.getparent()
        assert parent is not None
        if parent in parents:
            # Only the previous object is left before this one, already
            # emptied, and the scheme's r:Agency, which later objects
            # inherit; everything else earlier in the scheme is gone.
            before = list(parent)[: parent.index(elem)]
            kept = [b for b in before if etree.QName(b).localname != "Agency"]
            assert kept == [before[-1]]
            assert len(before[-1]) == 0
        parents.append(parent)
        seen.append(elem)
    assert len(seen) == 8
    assert all(len(e) == 0 for e in seen)
