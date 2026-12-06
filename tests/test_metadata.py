"""A DDI-Codebook study documentation becomes SDMX reference metadata.

Section 4.3 of the UNECE report on DDI and SDMX interoperability (2026)
carries ``docDscr`` and ``stdyDscr`` into SDMX as a metadata structure and
a metadata report. These tests pin the structure ddi2sdmx writes (its own,
from the DDI-Codebook 2.5 schema), the report, and the conformance check
of the report's section 4.3.5.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import warnings
from pathlib import Path

import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import ConversionResult, convert
from ddi2sdmx.cli import main
from ddi2sdmx.config import load_config
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends import read_document
from ddi2sdmx.metadata import (
    FIELDS,
    MSD_ID,
    MSD_VERSION,
    SCHEME_ID,
    STUDY_PATHS,
    build_reference_metadata,
    conformance_errors,
)
from ddi2sdmx.model import StudyText, decode_document, encode_document
from ddi2sdmx.transform.validate import parse_message, schema_errors

DATA = Path(__file__).parent / "data"
STUDY = DATA / "ddi_codebook25_study.xml"
STUDY_L = DATA / "study33_instance.xml"
LFS = Path(__file__).parents[1] / "src" / "ddi2sdmx" / "examples" / "lfs" / "LFS.xml"
MES = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message}"
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
MD = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/metadata/generic}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
UNMAPPED = ("stdyDscr/citation/prodStmt/software", "stdyDscr/method/notes")


def _convert(**kwargs: object) -> ConversionResult:
    """Convert the study fixture in English and French, warnings muted."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return convert(STUDY, lang=["en", "fr"], **kwargs)  # type: ignore[arg-type]


def _metadata(**kwargs: object) -> tuple[bytes, bytes]:
    """The structure and report written for the study fixture."""
    result = _convert(output_msd=None, **kwargs)
    assert result.structure is not None
    doc = read_document(STUDY)[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        built = build_reference_metadata(doc, result.structure, ["en", "fr"])
    return built.structure, built.report


def _occurrences(report: bytes, attr_id: str) -> list[dict[str, str]]:
    """Each occurrence of ``attr_id`` in the report, as texts by language."""
    root = etree.fromstring(report)
    return [
        {t.get(LANG, ""): t.text or "" for t in found.findall(f"{COM}Text")}
        for found in root.iter(f"{MD}Attribute")
        if found.get("id") == attr_id
    ]


def _attribute_ids(structure: bytes) -> list[str | None]:
    """The metadata attribute IDs of a structure, in document order."""
    root = etree.fromstring(structure)
    return [found.get("id") for found in root.iter(f"{STR}MetadataAttribute")]


def _attribute(structure: bytes, attr_id: str) -> etree._Element:
    root = etree.fromstring(structure)
    for found in root.iter(f"{STR}MetadataAttribute"):
        if found.get("id") == attr_id:
            return found
    raise AssertionError(f"{attr_id} is not in the structure")


# --- Reading ---------------------------------------------------------------


def test_reader_collects_the_study_texts() -> None:
    """Each documentation element gives one text, with its language."""
    doc = read_document(STUDY)[1]
    found = {(t.path, t.lang, t.text) for t in doc.study}
    assert ("stdyDscr/citation/titlStmt/titl", "en", "Travel Survey of Residents") in (
        found
    )
    assert ("stdyDscr/stdyInfo/subject/keyword", "fr", "voyage") in found
    # A date element with no text gives its date, after its event if any.
    assert ("docDscr/citation/prodStmt/prodDate", "en", "2025-07-15") in found
    assert ("stdyDscr/stdyInfo/sumDscr/timePrd", "en", "start: 2025-01-01") in found
    # Empty elements give nothing; unmapped ones are kept to be listed.
    assert all(t.text for t in doc.study)
    assert {p for p, _, _ in found} - STUDY_PATHS == set(UNMAPPED)
    assert len(doc.study) == 58


def test_study_texts_survive_the_json_round_trip() -> None:
    """The sandbox and the cache send the study texts too."""
    doc = read_document(STUDY)[1]
    back = decode_document(json.loads(encode_document(doc)))
    assert back.study == doc.study
    assert back.study[0] == StudyText(
        "docDscr/citation/titlStmt/titl", "en", "Codebook of the Travel Survey", 9
    )


def test_a_file_without_documentation_reads_none() -> None:
    """DDI-L files have no study texts."""
    assert read_document(LFS)[1].study == []


# --- The metadata structure ------------------------------------------------


def test_both_messages_are_schema_valid() -> None:
    """The structure and the report pass the official SDMX-ML 3.0 schema."""
    structure, report = _metadata(dataflow=True)
    assert schema_errors(parse_message(structure)) == []
    assert schema_errors(parse_message(report)) == []
    assert conformance_errors(structure, report) == []


def test_structure_follows_the_nesting_of_ddi() -> None:
    """Groups are presentational; repeatable elements are unbounded."""
    structure, _ = _metadata()
    root = etree.fromstring(structure)
    msd = root.find(f".//{STR}MetadataStructure")
    assert msd is not None
    assert msd.get("id") == MSD_ID
    attr_list = msd.find(f".//{STR}MetadataAttributeList")
    assert attr_list is not None
    assert [a.get("id") for a in attr_list] == [
        "DOC_CITATION",
        "CITATION",
        "STDY_INFO",
        "METHOD",
        "DATA_ACCS",
    ]
    citation = _attribute(structure, "CITATION")
    assert citation.get("isPresentational") == "true"
    assert citation.find(f"{STR}LocalRepresentation") is None
    # Two levels, as the .Stat Suite shows them: groups hold no group.
    for group in attr_list:
        assert all(not child.findall(f"{STR}MetadataAttribute") for child in group)
    title = _attribute(structure, "TITL")
    assert title.get("maxOccurs") == "1"
    assert title.get("isPresentational") is None
    text_format = title.find(f"{STR}LocalRepresentation/{STR}TextFormat")
    assert text_format is not None
    assert text_format.get("isMultiLingual") == "true"
    assert _attribute(structure, "KEYWORD").get("maxOccurs") == "unbounded"
    every = list(root.iter(f"{STR}MetadataAttribute"))
    assert {a.get("minOccurs") for a in every} == {"0"}
    assert len(every) == sum(len(list(f.walk())) for f in FIELDS)


def test_concepts_are_named_in_both_languages() -> None:
    """Each attribute has a concept, named in English and French."""
    structure, _ = _metadata()
    root = etree.fromstring(structure)
    concepts = {c.get("id"): c for c in root.iter(f"{STR}Concept")}
    assert len(concepts) == len(list(root.iter(f"{STR}MetadataAttribute")))
    names = {n.get(LANG): n.text for n in concepts["ABSTRACT"].findall(f"{COM}Name")}
    assert names == {"en": "Abstract", "fr": "Résumé"}
    description = concepts["ABSTRACT"].find(f"{COM}Description")
    assert description is not None
    assert description.text == "DDI-Codebook: stdyDscr/stdyInfo/abstract"


@pytest.mark.parametrize(
    ("dataflow", "target"),
    [
        (
            True,
            "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow="
            "ca.example:DF_DDI_CODEBOOK25_STUDY(1.0.0)",
        ),
        (
            False,
            "urn:sdmx:org.sdmx.infomodel.datastructure.DataStructure="
            "ca.example:DDI_CODEBOOK25_STUDY(1.0.0)",
        ),
    ],
)
def test_target_is_the_dataflow_or_the_dsd(dataflow: bool, target: str) -> None:
    """The metadataflow and the metadata set aim at the Dataflow, else the DSD."""
    structure, report = _metadata(dataflow=dataflow)
    flow = etree.fromstring(structure).find(f".//{STR}Metadataflow")
    assert flow is not None
    assert flow.findtext(f"{STR}Target") == target
    assert flow.findtext(f"{STR}Structure", "").endswith(
        "MetadataStructure=ca.example:DDI_C_MSD(1.0.0)"
    )
    metadata_set = etree.fromstring(report).find(f"{MES}MetadataSet")
    assert metadata_set is not None
    assert metadata_set.findtext(f"{MD}Target") == target
    names = {n.get(LANG): n.text for n in metadata_set.findall(f"{COM}Name")}
    assert names == {"en": "Travel Survey of Residents"}


def test_the_msd_keeps_its_own_version() -> None:
    """The MSD and its concepts stay at MSD_VERSION; the metadataflow and
    the set follow the DSD's version."""
    structure, report = _metadata(artefact_version="2.3.0")
    root = etree.fromstring(structure)
    versions = {
        tag: [e.get("version") for e in root.iter(f"{STR}{tag}")]
        for tag in ("ConceptScheme", "MetadataStructure", "Metadataflow")
    }
    assert versions == {
        "ConceptScheme": [MSD_VERSION],
        "MetadataStructure": [MSD_VERSION],
        "Metadataflow": ["2.3.0"],
    }
    concept = root.find(f".//{STR}MetadataAttribute/{STR}ConceptIdentity")
    assert concept is not None
    assert f"{SCHEME_ID}({MSD_VERSION})." in (concept.text or "")
    metadata_set = etree.fromstring(report).find(f"{MES}MetadataSet")
    assert metadata_set is not None
    assert metadata_set.get("version") == "2.3.0"


#: sha256 of the canonical concept scheme and metadata structure. A change
#: to FIELDS, to a concept name or to the way they are written changes it:
#: a registry holding DDI_C_MSD 1.0.0 would then refuse the new one.
MSD_FINGERPRINT = "e43492417b0e57e6f06833615fa89b861f7ddfad132d04009978382090649f38"


def test_the_msd_is_fixed_for_its_version() -> None:
    """The same MSD_VERSION always means the same structure."""
    structure, _report = _metadata()
    root = etree.fromstring(structure)
    parts = [
        etree.tostring(e, method="c14n")
        for tag in ("ConceptSchemes", "MetadataStructures")
        for e in root.iter(f"{STR}{tag}")
    ]
    assert len(parts) == 2
    digest = hashlib.sha256(b"".join(parts)).hexdigest()
    assert digest == MSD_FINGERPRINT, (
        "FIELDS changed: raise MSD_VERSION and update the fingerprint"
    )


# --- The report ------------------------------------------------------------


def test_translations_make_one_occurrence() -> None:
    """A text in another language right after is a translation."""
    _, report = _metadata()
    assert _occurrences(report, "KEYWORD") == [
        {"en": "travel", "fr": "voyage"},
        {"en": "tourism", "fr": "tourisme"},
    ]
    assert _occurrences(report, "ABSTRACT") == [
        {
            "en": "The survey counts the trips that residents take, and what they "
            "spend.",
            "fr": "L'enquête compte les voyages des résidents et leurs dépenses.",
        }
    ]
    assert _occurrences(report, "AUTH_ENTY") == [
        {"en": "Tourism Statistics Division"},
        {"en": "Survey Methods Division"},
    ]
    assert _occurrences(report, "TIME_PRD") == [
        {"en": "start: 2025-01-01"},
        {"en": "end: 2025-12-31"},
    ]


def test_report_nests_as_the_structure() -> None:
    """Values sit under their groups; empty groups are left out."""
    _, report = _metadata()
    root = etree.fromstring(report)
    metadata_set = root.find(f"{MES}MetadataSet")
    assert metadata_set is not None
    tops = [a.get("id") for a in metadata_set.findall(f"{MD}Attribute")]
    assert tops == ["DOC_CITATION", "CITATION", "STDY_INFO", "METHOD", "DATA_ACCS"]
    assert _occurrences(report, "DATA_APPR") == []  # empty in the file
    assert all(
        a.find(f"{COM}Text") is None
        for a in root.iter(f"{MD}Attribute")
        if a.get("id") in ("DOC_CITATION", "CITATION", "METHOD")
    )


def test_languages_follow_the_request() -> None:
    """Only the requested languages are written, falling back to the file's."""
    result = _convert()
    assert result.structure is not None
    doc = read_document(STUDY)[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        french = build_reference_metadata(doc, result.structure, ["fr"])
    assert _occurrences(french.report, "KEYWORD") == [
        {"fr": "voyage"},
        {"fr": "tourisme"},
    ]
    # No French title in the file: the English one, labelled English.
    assert _occurrences(french.report, "TITL") == [{"en": "Travel Survey of Residents"}]


def test_unmapped_texts_are_listed_and_warned() -> None:
    """Texts the structure has no attribute for are named, not lost silently."""
    result = _convert()
    assert result.structure is not None
    doc = read_document(STUDY)[1]
    with pytest.warns(UserWarning, match="no attribute for 2 kinds of study text"):
        built = build_reference_metadata(doc, result.structure, ["en"])
    assert built.unmapped == UNMAPPED
    assert built.n_values == 51


def test_a_second_title_is_left_out() -> None:
    """DDI lets ``titl`` occur once: later ones are listed, not reported."""
    result = _convert()
    assert result.structure is not None
    doc = read_document(STUDY)[1]
    extra = StudyText("stdyDscr/citation/titlStmt/titl", "en", "Another title", 0)
    doc = dataclasses.replace(doc, study=[*doc.study, extra])
    with pytest.warns(UserWarning, match=r"titl \(after the first\)"):
        built = build_reference_metadata(doc, result.structure, ["en"])
    assert _occurrences(built.report, "TITL") == [{"en": "Travel Survey of Residents"}]
    assert built.unmapped[-1] == "stdyDscr/citation/titlStmt/titl (after the first)"
    assert conformance_errors(built.structure, built.report) == []


def test_many_unmapped_texts_are_counted() -> None:
    """The warning names the first eight kinds and counts the rest."""
    result = _convert()
    assert result.structure is not None
    doc = read_document(STUDY)[1]
    extra = [StudyText(f"stdyDscr/other{i}", "en", "x", 0) for i in range(9)]
    doc = dataclasses.replace(doc, study=extra)
    with pytest.warns(UserWarning, match=r"stdyDscr/other7 and 1 more\."):
        built = build_reference_metadata(doc, result.structure, ["en"])
    assert built.n_values == 0


def test_no_documentation_gives_an_empty_set() -> None:
    """Without study texts the set holds no target and no attribute."""
    result = _convert()
    assert result.structure is not None
    doc = dataclasses.replace(read_document(STUDY)[1], study=[])
    built = build_reference_metadata(doc, result.structure, ["en"])
    metadata_set = etree.fromstring(built.report).find(f"{MES}MetadataSet")
    assert metadata_set is not None
    assert [c.tag for c in metadata_set] == [f"{COM}Name"]
    assert schema_errors(parse_message(built.report)) == []
    assert (built.n_values, built.unmapped) == (0, ())


# --- Conformance -----------------------------------------------------------


def _broken(report: bytes, edit: str) -> bytes:
    """``report`` changed in one way that breaks a conformance rule."""
    root = etree.fromstring(report)
    metadata_set = root.find(f"{MES}MetadataSet")
    assert metadata_set is not None
    title = next(a for a in root.iter(f"{MD}Attribute") if a.get("id") == "TITL")
    if edit == "unknown":
        etree.SubElement(metadata_set, f"{MD}Attribute", id="NOT_THERE")
    elif edit == "moved":
        metadata_set.append(title)
    elif edit == "twice":
        parent = title.getparent()
        assert parent is not None
        parent.append(etree.fromstring(etree.tostring(title)))
    else:  # a value on a group
        group = next(a for a in root.iter(f"{MD}Attribute") if a.get("id") == "METHOD")
        etree.SubElement(group, f"{COM}Text").text = "x"
    return etree.tostring(root)


@pytest.mark.parametrize(
    ("edit", "problem"),
    [
        ("unknown", "NOT_THERE is not in the metadata structure."),
        (
            "moved",
            "TITL is under the metadata set, but the structure puts it under CITATION.",
        ),
        ("twice", "TITL occurs 2 times under CITATION; its maxOccurs is 1."),
        ("value", "METHOD is presentational but carries a value."),
    ],
)
def test_conformance_finds_each_broken_rule(edit: str, problem: str) -> None:
    """Each rule of section 4.3.5 is checked."""
    structure, report = _metadata()
    assert problem in conformance_errors(structure, _broken(report, edit))


def test_conformance_finds_a_repeated_id() -> None:
    """Attribute IDs must be unique in the structure."""
    structure, report = _metadata()
    root = etree.fromstring(structure)
    _attribute(structure, "KEYWORD")  # exists
    for found in root.iter(f"{STR}MetadataAttribute"):
        if found.get("id") == "TOPC_CLAS":
            found.set("id", "KEYWORD")
    problems = conformance_errors(etree.tostring(root), report)
    assert "The structure defines KEYWORD more than once." in problems


# --- convert, the command line and the config -----------------------------


def test_convert_writes_both_files(tmp_path: Path) -> None:
    """convert writes the two messages and keeps them on the result."""
    msd, report = tmp_path / "msd.xml", tmp_path / "md.xml"
    result = _convert(
        output_msd=msd, output_metadata=report, dataflow=True, validate=True
    )
    assert result.metadata is not None
    assert msd.read_bytes() == result.metadata.structure
    assert report.read_bytes() == result.metadata.report
    assert result.stats.n_metadata == 51
    assert "Metadata values: 51" in str(result.stats)


def test_convert_writes_one_file_if_asked(tmp_path: Path) -> None:
    """Either output can be asked for alone."""
    report = tmp_path / "md.xml"
    result = _convert(output_metadata=report)
    assert report.exists()
    assert list(tmp_path.iterdir()) == [report]
    assert result.metadata is not None


def test_no_metadata_unless_asked() -> None:
    """Without an output, no metadata is built and the summary is unchanged."""
    result = _convert(validate=True)
    assert result.metadata is None
    assert result.stats.n_metadata is None
    assert "Metadata" not in str(result.stats)


def test_ddi_lifecycle_gives_reference_metadata(tmp_path: Path) -> None:
    """A DDI-L study gives the same structure and a conforming report."""
    msd, report = tmp_path / "msd.xml", tmp_path / "md.xml"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = convert(
            STUDY_L,
            lang=["en", "fr"],
            output_msd=msd,
            output_metadata=report,
            validate=True,
        )
    assert result.metadata is not None
    assert result.metadata.source == "StudyUnit ca.example:su-travel"
    assert _attribute_ids(msd.read_bytes()) == _attribute_ids(_metadata()[0])
    assert conformance_errors(msd.read_bytes(), report.read_bytes()) == []
    assert _occurrences(report.read_bytes(), "TITL") == [
        {
            "en": "Travel Survey of Residents",
            "fr": "Enquête sur les voyages des résidents",
        }
    ]
    assert _occurrences(report.read_bytes(), "DOC_TITL")[0]["en"] == (
        "Documentation of the Travel Survey"
    )
    assert "StudyUnit/Purpose" in result.metadata.unmapped


def test_metadata_without_files() -> None:
    """metadata=True builds it with no output file."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = convert(STUDY_L, metadata=True)
    assert result.metadata is not None
    assert result.stats.n_metadata == result.metadata.n_values > 50


def test_two_outputs_cannot_share_a_file(tmp_path: Path) -> None:
    """Each output needs its own file."""
    out = tmp_path / "same.xml"
    with pytest.raises(Ddi2SdmxError, match=r"Refused to write .*same\.xml twice"):
        convert(STUDY, output_msd=out, output_metadata=out)
    assert not out.exists()


def test_cli_writes_reference_metadata(tmp_path: Path) -> None:
    """--output-msd and --output-metadata on the command line."""
    msd, report = tmp_path / "msd.xml", tmp_path / "md.xml"
    result = CliRunner().invoke(
        main,
        [
            "convert",
            "--physical",
            str(STUDY),
            "--lang",
            "en",
            "--lang",
            "fr",
            "--output-sdmx",
            str(tmp_path / "dsd.xml"),
            "--output-msd",
            str(msd),
            "--output-metadata",
            str(report),
            "--validate",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Metadata values: 51" in result.output
    assert "no attribute for 2 kinds of study text" in result.output
    assert schema_errors(parse_message(report.read_bytes())) == []


def test_cli_writes_ddi_lifecycle_metadata(tmp_path: Path) -> None:
    """From DDI-L, the CLI writes both files and warns of unmapped texts."""
    msd, report = tmp_path / "msd.xml", tmp_path / "md.xml"
    result = CliRunner().invoke(
        main,
        [
            "convert",
            "--physical",
            str(STUDY_L),
            "--output-msd",
            str(msd),
            "--output-metadata",
            str(report),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "StudyUnit/Purpose" in result.stderr
    assert "Metadata values:" in result.output
    assert conformance_errors(msd.read_bytes(), report.read_bytes()) == []


def test_cli_warns_of_a_file_with_no_study(tmp_path: Path) -> None:
    """A DDI-L file with no StudyUnit gives an empty report, and says so."""
    result = CliRunner().invoke(
        main,
        [
            "convert",
            "--physical",
            str(LFS),
            "--output-metadata",
            str(tmp_path / "md.xml"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "LFS.xml has no StudyUnit or Group: the metadata report is empty." in (
        result.stderr
    )


def test_config_keys_name_the_outputs(tmp_path: Path) -> None:
    """output_msd and output_metadata in a config are relative to it."""
    config = tmp_path / "study.toml"
    config.write_text(
        f'physical = "{STUDY.as_posix()}"\n'
        'output_sdmx = "dsd.xml"\n'
        'output_msd = "msd.xml"\n'
        'output_metadata = "md.xml"\n',
        encoding="utf-8",
    )
    settings = load_config(config)
    assert settings["output_msd"] == tmp_path / "msd.xml"
    result = CliRunner().invoke(main, ["convert", "--config", str(config)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "msd.xml").exists()
    assert (tmp_path / "md.xml").exists()


def test_store_record_writes_no_metadata(tmp_path: Path) -> None:
    """Commands that only look at a conversion write none of its outputs."""
    config = tmp_path / "study.toml"
    config.write_text(
        f'physical = "{STUDY.as_posix()}"\noutput_metadata = "md.xml"\n',
        encoding="utf-8",
    )
    result = CliRunner().invoke(
        main,
        [
            "store",
            "record",
            "--db",
            str(tmp_path / "s.db"),
            "--config",
            str(config),
            "--subject",
            "EX:TRAVEL",
            "--valid-from",
            "2026-01-01",
        ],
    )
    assert result.exit_code == 0, result.output
    assert not (tmp_path / "md.xml").exists()


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_guide_lists_every_attribute(lang: str) -> None:
    """The guide's table of attributes is the structure's, in order."""
    page = Path(__file__).parents[1] / "docs" / lang / "guide" / "reference-metadata.md"
    rows = re.findall(r"^    \| (?:&nbsp;)*\**`(\w+)`", page.read_text("utf-8"), re.M)
    every = [item for root in FIELDS for item in root.walk()]
    assert rows == [item.id for item in every]
    text = page.read_text("utf-8")
    for item in every:
        assert f"| `{item.path}` | {item.names[lang]} |" in text, item.id
