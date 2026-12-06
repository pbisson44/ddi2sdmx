"""Labels and question text are read in the requested language."""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.parser.detect import build_ns
from ddi2sdmx.parser.document import parse_document
from ddi2sdmx.parser.text import (
    find_text,
    first_text,
    match_language,
    pick_language,
    text_variants,
)
from ddi2sdmx.transform.validate import validate_sdmx_bytes
from tests.helpers import found

BILINGUAL = """<?xml version="1.0" encoding="UTF-8"?>
<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"
    xmlns:lp="ddi:logicalproduct:3_3" xmlns:pi="ddi:physicalinstance:3_3"
    xmlns:d="ddi:datacollection:3_3" xmlns:c="ddi:conceptualcomponent:3_3">
<Fragment><pi:PhysicalInstance>
  <r:Agency>ca.statcan</r:Agency><r:ID>PI1</r:ID>
  <r:Citation><r:Title>
    <r:String xml:lang="en-CA">Labour Force Survey</r:String>
    <r:String xml:lang="fr-CA">Enquête sur la population active</r:String>
  </r:Title></r:Citation>
</pi:PhysicalInstance></Fragment>
<Fragment><lp:Category><r:ID>CAT_M</r:ID>
  <r:Label><r:Content xml:lang="en">Male</r:Content>
  <r:Content xml:lang="fr">Homme</r:Content></r:Label>
</lp:Category></Fragment>
<Fragment><lp:Category><r:ID>CAT_F</r:ID>
  <r:Label><r:Content xml:lang="en">Female</r:Content></r:Label>
  <r:Label><r:Content xml:lang="fr">Femme</r:Content></r:Label>
</lp:Category></Fragment>
<Fragment><lp:CodeList><r:ID>CL1</r:ID>
  <r:Label><r:Content xml:lang="en">Sex</r:Content>
  <r:Content xml:lang="fr">Sexe</r:Content></r:Label>
  <lp:Code><r:ID>C1</r:ID><r:CategoryReference><r:ID>CAT_M</r:ID>
  </r:CategoryReference><r:Value>1</r:Value></lp:Code>
  <lp:Code><r:ID>C2</r:ID><r:CategoryReference><r:ID>CAT_F</r:ID>
  </r:CategoryReference><r:Value>2</r:Value></lp:Code>
</lp:CodeList></Fragment>
<Fragment><d:QuestionItem><r:ID>Q1</r:ID>
  <d:QuestionText audienceLanguage="en"><d:LiteralText>
    <d:Text>What is your sex?</d:Text></d:LiteralText></d:QuestionText>
  <d:QuestionText audienceLanguage="fr"><d:LiteralText>
    <d:Text>Quel est votre sexe?</d:Text></d:LiteralText></d:QuestionText>
</d:QuestionItem></Fragment>
<Fragment><lp:Variable><r:ID>V1</r:ID>
  <lp:VariableName><r:String>SEX</r:String></lp:VariableName>
  <r:Label><r:Content xml:lang="en">Sex of respondent</r:Content>
  <r:Content xml:lang="fr">Sexe du répondant</r:Content></r:Label>
  <r:QuestionReference><r:ID>Q1</r:ID></r:QuestionReference>
  <lp:VariableRepresentation><r:CodeRepresentation>
    <r:CodeListReference><r:ID>CL1</r:ID></r:CodeListReference>
  </r:CodeRepresentation></lp:VariableRepresentation>
</lp:Variable></Fragment>
<Fragment><c:Concept><r:ID>CON1</r:ID>
  <r:Label><r:Content xml:lang="en">Age</r:Content>
  <r:Content xml:lang="fr">Âge</r:Content></r:Label>
  <r:Description><r:Content xml:lang="en">Age in years</r:Content>
  <r:Content xml:lang="fr">Âge en années</r:Content></r:Description>
</c:Concept></Fragment>
<Fragment><lp:Variable><r:ID>V2</r:ID>
  <lp:VariableName><r:String>AGE</r:String></lp:VariableName>
  <r:ConceptReference><r:ID>CON1</r:ID></r:ConceptReference>
  <lp:VariableRepresentation><r:NumericRepresentation/>
  </lp:VariableRepresentation>
</lp:Variable></Fragment>
</FragmentInstance>
"""

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


@pytest.fixture
def bilingual(tmp_path: Path) -> Path:
    p = tmp_path / "bilingual.xml"
    p.write_text(BILINGUAL, encoding="utf-8")
    return p


def _names(root: etree._Element, tag: str) -> list[str]:
    return [e.findtext(f"{COM}Name") or "" for e in root.iter(f"{STR}{tag}")]


@pytest.mark.parametrize(
    ("lang", "concepts", "codes", "question", "dsd"),
    [
        (
            "en",
            ["Sex of respondent", "Age", "Observation value"],
            ["Male", "Female"],
            "What is your sex?",
            "Labour Force Survey",
        ),
        (
            "fr",
            ["Sexe du répondant", "Âge", "Valeur de l'observation"],
            ["Homme", "Femme"],
            "Quel est votre sexe?",
            "Enquête sur la population active",
        ),
    ],
)
def test_convert_reads_requested_language(
    bilingual: Path,
    lang: str,
    concepts: list[str],
    codes: list[str],
    question: str,
    dsd: str,
) -> None:
    """--lang picks the matching text and tags it with that language."""
    result = convert(bilingual, lang=lang)
    validate_sdmx_bytes(result.sdmx_bytes)
    root = etree.fromstring(result.sdmx_bytes)

    assert _names(root, "Concept") == concepts
    assert _names(root, "Code") == codes
    assert _names(root, "DataStructure") == [dsd]
    descriptions = [e.text for e in root.iter(f"{COM}Description")]
    assert descriptions[0] == question
    assert descriptions[1] == ("Âge en années" if lang == "fr" else "Age in years")
    assert {e.get(XML_LANG) for e in root.iter(f"{COM}Name")} == {lang}
    # Questions in the same file are linked without a questionnaire.
    assert result.stats.n_questions_linked == 1
    # The agency comes from the PhysicalInstance.
    assert found(root.find(f".//{STR}DataStructure")).get("agencyID") == "ca.statcan"


def test_parse_document_without_lang_takes_first(bilingual: Path) -> None:
    """With no language, the first text is used, as before."""
    doc = parse_document(bilingual, build_ns("3.3"))
    assert doc.variables[0].label == "Sex of respondent"
    assert [c.label for c in doc.codelists[0].codes] == ["Male", "Female"]


def test_pick_language_matching_order() -> None:
    """Exact match beats primary-language match, which beats first."""
    variants = [("en-IE", "colour"), ("en-US", "color"), ("fr", "couleur")]
    assert pick_language(variants, "en-US") == "color"
    assert pick_language(variants, "EN") == "colour"
    assert pick_language(variants, "fr-CA") == "couleur"
    assert pick_language(variants, "de") == "colour"
    assert pick_language(variants, None) == "colour"
    assert pick_language([], "en") == ""


def test_primary_language_match_beats_file_order() -> None:
    """A same-language match wins over the first text, whatever the order."""
    variants = [("fr", "couleur"), ("en-IE", "colour")]
    assert pick_language(variants, "en") == "colour"
    assert pick_language(variants, "EN-us") == "colour"


def test_match_language_exact_regional_tag_wins() -> None:
    """An exact regional match beats an earlier text in the same language."""
    texts = {"en-US": "color", "en-IE": "colour"}
    assert match_language(texts, "en-IE") == "colour"
    assert match_language(texts, "EN-ie") == "colour"
    assert match_language(texts, "en") == "color"


def test_match_language_regional_request_finds_plain_language() -> None:
    """Asking for fr-CA finds plain fr text, and never another language."""
    assert match_language({"en": "Sex", "fr": "Sexe"}, "fr-CA") == "Sexe"
    assert match_language({"en": "Sex"}, "fr-CA") is None
    assert match_language({"en": "Sex"}, "") is None


def test_untagged_text_has_no_language() -> None:
    """Text without xml:lang is reported with an empty language tag."""
    elem = etree.fromstring(
        '<r:Label xmlns:r="ddi:reusable:3_3"><r:Content>Age</r:Content></r:Label>'
    )
    assert text_variants(elem, "ddi:reusable:3_3") == [("", "Age")]
    assert first_text({}) == ""


def test_untagged_labels_take_the_primary_language(lfs_xml_path: Path) -> None:
    """Untagged DDI-L labels are written under the first requested language."""
    root = etree.fromstring(convert(lfs_xml_path, lang=["fr", "en"]).sdmx_bytes)
    region = root.find(f".//{STR}Concept[@id='REGION']")
    assert region is not None
    assert [n.get(XML_LANG) for n in region.findall(f"{COM}Name")] == ["fr"]


def test_find_text_reads_ddi31_direct_text() -> None:
    """DDI-L 3.1 style labels hold text and xml:lang on the element."""
    elem = etree.fromstring(
        '<v xmlns:r="ddi:reusable:3_1">'
        '<r:Label xml:lang="en">Age</r:Label>'
        '<r:Label xml:lang="fr">Âge</r:Label>'
        "<r:Label/>"
        "</v>"
    )
    tag = "{ddi:reusable:3_1}Label"
    assert find_text(elem, tag, "ddi:reusable:3_1", "fr") == "Âge"
    assert find_text(elem, tag, "ddi:reusable:3_1") == "Age"


DATA = Path(__file__).parent / "data"


def _names_by_lang(elem: etree._Element) -> dict[str, str]:
    return {found(n.get(XML_LANG)): n.text or "" for n in elem.findall(f"{COM}Name")}


def test_bilingual_output_writes_both_languages() -> None:
    """--lang en --lang fr gives every item an English and a French name."""
    result = convert(DATA / "ddi33_instance.xml", lang=["en", "fr"], validate=True)
    root = etree.fromstring(result.sdmx_bytes)

    prov = root.find(f".//{STR}Concept[@id='PROV']")
    assert prov is not None
    assert _names_by_lang(prov) == {
        "en": "Province of residence",
        "fr": "Province de résidence",
    }
    descriptions = {d.get(XML_LANG): d.text for d in prov.findall(f"{COM}Description")}
    assert descriptions == {
        "en": "In which province do you live?",
        "fr": "Dans quelle province habitez-vous?",
    }
    code = root.find(f".//{STR}Code[@id='12']")
    assert code is not None
    assert _names_by_lang(code) == {"en": "Nova Scotia", "fr": "Nouvelle-Écosse"}
    obs = root.find(f".//{STR}Concept[@id='OBS_VALUE']")
    assert obs is not None
    assert _names_by_lang(obs) == {
        "en": "Observation value",
        "fr": "Valeur de l'observation",
    }
    dsd = root.find(f".//{STR}DataStructure")
    assert dsd is not None
    assert _names_by_lang(dsd)["fr"] == "Enquête exemple sur la santé 2025"


def test_missing_translation_is_not_faked() -> None:
    """Without French text, an item gets an English name only."""
    root = etree.fromstring(
        convert(DATA / "ddi31_instance.xml", lang=["en", "fr"]).sdmx_bytes
    )
    geo = root.find(f".//{STR}Codelist[@id='CL_PROVINCE']")
    assert geo is not None
    assert _names_by_lang(geo) == {"en": "Province"}
    age = root.find(f".//{STR}Concept[@id='AGE']")
    assert age is not None
    assert _names_by_lang(age) == {"en": "Age in years"}


def test_language_order_and_honest_fallback() -> None:
    """Names follow the requested order; untranslated text keeps its language."""
    root = etree.fromstring(
        convert(DATA / "ddi31_instance.xml", lang=["fr", "en"]).sdmx_bytes
    )
    prov = root.find(f".//{STR}Concept[@id='PROV']")
    assert prov is not None
    assert [n.get(XML_LANG) for n in prov.findall(f"{COM}Name")] == ["fr", "en"]
    geo = root.find(f".//{STR}Codelist[@id='CL_PROVINCE']")
    assert geo is not None
    assert _names_by_lang(geo) == {"en": "Province"}

    # No requested language exists: the item still gets its English name,
    # tagged "en", and the output stays valid SDMX.
    result = convert(DATA / "ddi31_instance.xml", lang="de", validate=True)
    root = etree.fromstring(result.sdmx_bytes)
    geo = root.find(f".//{STR}Codelist[@id='CL_PROVINCE']")
    assert geo is not None
    assert _names_by_lang(geo) == {"en": "Province"}


def test_standalone_parsers_honour_lang(bilingual: Path) -> None:
    """Each public parse_* function reads labels in the requested language."""
    from ddi2sdmx.parser.physical import parse_physical_instance
    from ddi2sdmx.parser.variable import (
        parse_categories,
        parse_codelists,
        parse_concepts,
        parse_variables,
    )

    ns = build_ns("3.3")
    assert parse_variables(bilingual, ns, "fr")[0].label == "Sexe du répondant"
    assert parse_categories(bilingual, ns, "fr")["CAT_M"] == ("", "Homme")
    assert parse_codelists(bilingual, ns, lang="fr")[0].label == "Sexe"
    assert parse_concepts(bilingual, ns, "fr")["CON1"].label == "Âge"
    assert parse_concepts(bilingual, ns, "fr")["CON1"].description == "Âge en années"
    pi = parse_physical_instance(bilingual, ns, "fr")
    assert pi.label == "Enquête sur la population active"
    assert pi.agency == "ca.statcan"


def test_names_from_a_concept_are_bilingual(bilingual: Path) -> None:
    """A variable named only by its Concept gets the Concept's languages."""
    root = etree.fromstring(convert(bilingual, lang=["en", "fr"]).sdmx_bytes)
    age = root.find(f".//{STR}Concept[@id='AGE']")
    assert age is not None
    assert {n.get(XML_LANG): n.text for n in age.findall(f"{COM}Name")} == {
        "en": "Age",
        "fr": "Âge",
    }
    assert {d.get(XML_LANG): d.text for d in age.findall(f"{COM}Description")} == {
        "en": "Age in years",
        "fr": "Âge en années",
    }
