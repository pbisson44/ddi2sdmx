"""DDI-Codebook 2.5 files convert like DDI-L ones."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends import FRONTENDS, read_document
from ddi2sdmx.inspection import inspect_file
from ddi2sdmx.parser.detect import detect_ddi_version, detect_format
from tests.helpers import found

DATA = Path(__file__).parent / "data"
CODEBOOK = DATA / "ddi_codebook25.xml"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def test_detect_format() -> None:
    """detect_format names the front end; detect_ddi_version explains."""
    assert detect_format(CODEBOOK) == ("ddi-codebook", "2.5")
    assert detect_format(DATA / "ddi31_instance.xml") == ("ddi-lifecycle", "3.1")
    with pytest.raises(
        Ddi2SdmxError, match=re.escape("DDI-Codebook 2.5, not DDI-Lifecycle")
    ):
        detect_ddi_version(CODEBOOK)
    assert set(FRONTENDS) == {"ddi-lifecycle", "ddi-codebook"}


def test_other_codebook_versions_are_named(tmp_path: Path) -> None:
    """A DDI-Codebook version other than 2.5 gets a clear message."""
    f = tmp_path / "cb21.xml"
    f.write_text('<codeBook xmlns="ddi:codebook:2_1"/>', encoding="utf-8")
    with pytest.raises(Ddi2SdmxError, match=re.escape("other than 2.5")):
        detect_format(f)


def test_codebook_is_read_into_the_shared_model() -> None:
    """Variables, codes, questions and waves come from var, catgry, qstn
    and fileDscr."""
    fmt, doc = read_document(CODEBOOK, "en")
    assert str(fmt) == "DDI-Codebook 2.5"
    assert [(v.name, v.representation_type) for v in doc.variables] == [
        ("SEX", "Code"),
        ("AGE", "Numeric"),
        ("REGION", "Code"),
        ("COMMENT", "Text"),
        ("VISIT_DATE", "DateTime"),
    ]
    sex = doc.variables[0]
    assert sex.labels == {"en": "Sex of respondent", "fr": "Sexe du répondant"}
    codes = doc.codelists[0].codes
    assert [(c.value, c.labels) for c in codes] == [
        ("1", {"en": "Male", "fr": "Homme"}),
        ("2", {"en": "Female", "fr": "Femme"}),
        ("9", {"en": "Not stated"}),  # missing-value codes are data values too
    ]
    assert doc.questions["V1"].texts["fr"] == "Quel est votre sexe?"
    assert [(pi.id, pi.label, pi.agency) for pi in doc.physical_instances] == [
        ("F2024", "Health survey 2024", "ca.example"),
        ("F2025", "Health survey 2025", "ca.example"),
    ]
    assert [v.name for v in doc.variables_of(doc.physical_instances[0])] == [
        "SEX",
        "AGE",
        "COMMENT",
    ]


def test_codebook_converts_to_a_bilingual_dsd() -> None:
    """One wave becomes a valid DSD with French names and question text."""
    result = convert(
        CODEBOOK, physical_instance="F2025", lang=["en", "fr"], validate=True
    )
    assert result.stats.input_format == "DDI-Codebook"
    assert result.stats.ddi_version == "2.5"
    assert result.stats.n_questions_linked == 1
    assert "Input          : DDI-Codebook 2.5" in str(result.stats)
    root = etree.fromstring(result.sdmx_bytes)
    assert [d.get("id") for d in root.iter(f"{STR}Dimension")] == ["SEX", "REGION"]
    types = {
        a.get("id"): found(a.find(f".//{STR}TextFormat")).get("textType")
        for a in root.iter(f"{STR}Attribute")
    }
    assert types == {"AGE": "Decimal", "VISIT_DATE": "DateTime"}
    sex = next(c for c in root.iter(f"{STR}Concept") if c.get("id") == "SEX")
    assert {n.get(LANG): n.text for n in sex.findall(f"{COM}Description")} == {
        "en": "What is your sex?",
        "fr": "Quel est votre sexe?",
    }
    dsd = next(root.iter(f"{STR}DataStructure"))
    assert dsd.get("agencyID") == "ca.example"
    assert dsd.get("id") == "HEALTH_SURVEY_2025"


def test_codebook_without_files_is_one_wave(tmp_path: Path) -> None:
    """With no fileDscr, every variable belongs to one wave named after
    the study, and untagged text takes the codeBook language."""
    f = tmp_path / "small.xml"
    f.write_text(
        '<codeBook xmlns="ddi:codebook:2_5" xml:lang="fr">'
        "<stdyDscr><citation><titlStmt><titl>Petite étude</titl>"
        "</titlStmt></citation></stdyDscr>"
        '<dataDscr><var name="Q1"><labl>Question un</labl>'
        "<catgry><catValu>1</catValu><labl>Oui</labl></catgry>"
        "<catgry><labl>no value</labl></catgry></var></dataDscr></codeBook>",
        encoding="utf-8",
    )
    _fmt, doc = read_document(f)
    assert [(pi.id, pi.label) for pi in doc.physical_instances] == [
        ("codebook", "Petite étude")
    ]
    assert doc.variables[0].id == "Q1"
    assert doc.variables[0].labels == {"fr": "Question un"}
    assert [c.value for c in doc.codelists[0].codes] == ["1"]
    result = convert(f, lang="fr", validate=True)
    assert result.stats.n_dimensions == 1


def test_inspect_shows_codebook_waves() -> None:
    """inspect works on DDI-Codebook files too."""
    info = inspect_file(CODEBOOK)
    assert (info.input_format, info.ddi_version) == ("DDI-Codebook", "2.5")
    assert [w.id for w in info.waves] == ["F2024", "F2025"]


def test_codebook_languages_and_lines(tmp_path: Path) -> None:
    """lang picks the label language; parTitl gives the title's
    translation; lines are recorded for provenance."""
    f = tmp_path / "bilingual.xml"
    f.write_text(
        '<codeBook xmlns="ddi:codebook:2_5" xml:lang="en">\n'
        "<stdyDscr><citation><titlStmt><titl>Health</titl>"
        '<parTitl xml:lang="fr">Santé</parTitl>'
        '<IDNo agency="ca.example">X</IDNo></titlStmt></citation></stdyDscr>\n'
        "<dataDscr>\n"
        '<var ID="V1" name="SEX"><labl>Sex</labl><labl xml:lang="fr">Sexe</labl>\n'
        "<catgry><catValu>1</catValu><labl>Male</labl>"
        '<labl xml:lang="fr">Homme</labl></catgry></var>\n'
        "</dataDscr></codeBook>",
        encoding="utf-8",
    )
    _fmt, doc = read_document(f, "fr")
    wave = doc.physical_instances[0]
    assert (wave.label, wave.labels) == ("Santé", {"en": "Health", "fr": "Santé"})
    assert wave.agency == "ca.example"
    var = doc.variables[0]
    assert var.label == "Sexe"
    assert var.line == 4
    codelist = doc.codelists[0]
    assert codelist.label == "Sexe"
    assert codelist.line == 4
    assert codelist.codes[0].label == "Homme"
    assert codelist.codes[0].line == 5
