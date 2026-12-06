"""The reference metadata in the forms registries take.

FMR gets the report as SDMX-JSON 2.0; the .Stat Suite gets an SDMX-ML 2.1
metadata structure, a DSD annotation that links it, and the report as
.Stat's SDMX-CSV. Each must validate and say what the SDMX-ML 3.0 report
says.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import json
import warnings
from pathlib import Path
from typing import Any

import pytest
from lxml import etree

from ddi2sdmx import ConversionResult, convert
from ddi2sdmx.backends import sdmx_ml21
from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.constants import SDMX21_NS
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.metadata import (
    FIELDS,
    MSD_LANGUAGES,
    MSD_VERSION,
    MetadataField,
    ReferenceMetadata,
    attribute_ids,
    msd_urn,
)
from ddi2sdmx.metadata_formats import (
    DOTSTAT_JOIN,
    link_dsd_to_msd,
    msd_ml21,
    report_dotstat_csv,
    report_json,
)
from ddi2sdmx.transform.validate import (
    metadata_json_errors,
    parse_message,
    schema_errors,
)

DATA = Path(__file__).parent / "data"
STUDY_L = DATA / "study33_instance.xml"
STR = "{" + SDMX21_NS["str"] + "}"
COM = "{" + SDMX21_NS["com"] + "}"
TITL = "stdyDscr/citation/titlStmt/titl"


def _converted(**kwargs: object) -> tuple[ReferenceMetadata, StructureMessage]:
    """The DDI-L study in English and French, with a Dataflow."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result: ConversionResult = convert(
            STUDY_L,
            lang=["en", "fr"],
            dataflow=True,
            metadata=True,
            **kwargs,  # type: ignore[arg-type]
        )
    assert result.metadata is not None
    assert result.structure is not None
    return result.metadata, result.structure


# --- SDMX-JSON, for FMR -------------------------------------------------------


def test_the_json_report_is_schema_valid() -> None:
    meta, msg = _converted()
    data = report_json(meta, msg)
    assert data is not None
    assert metadata_json_errors(data) == []


def test_the_json_report_names_its_flow_and_target() -> None:
    meta, msg = _converted()
    data = report_json(meta, msg)
    assert data is not None
    (found,) = json.loads(data)["data"]["metadataSets"]
    assert found["id"] == "MDS_DF_STUDY33_INSTANCE"
    assert found["metadataflow"].endswith(
        "Metadataflow=ca.example:MDF_DF_STUDY33_INSTANCE(1.0.0)"
    )
    assert found["targets"] == [
        "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow="
        "ca.example:DF_STUDY33_INSTANCE(1.0.0)"
    ]
    assert found["names"]["fr"] == "Enquête sur les voyages des résidents"


def test_the_json_report_nests_as_the_structure() -> None:
    """Groups hold attributes and no value; each occurrence is an object."""
    meta, msg = _converted()
    data = report_json(meta, msg)
    assert data is not None
    attributes = json.loads(data)["data"]["metadataSets"][0]["attributes"]
    groups = {group["id"]: group for group in attributes}
    assert [g["id"] for g in attributes] == [
        f.id for f in FIELDS if any(f.path in p for p in meta.values)
    ]
    assert all("value" not in group for group in attributes)
    citation = groups["CITATION"]["attributes"]
    titles = [a for a in citation if a["id"] == "TITL"]
    assert titles == [
        {
            "id": "TITL",
            "value": {
                "en": "Travel Survey of Residents",
                "fr": "Enquête sur les voyages des résidents",
            },
        }
    ]
    authors = [a for a in citation if a["id"] == "AUTH_ENTY"]
    assert len(authors) == len(meta.values["stdyDscr/citation/rspStmt/AuthEnty"]) == 2


def test_json_language_tags_are_lower_case() -> None:
    meta, msg = _converted()
    meta = dataclasses.replace(
        meta,
        values={TITL: [{"en": "Travel", "fr-CA": "Voyages"}]},
        langs=("en", "fr-CA"),
        names=(("en", "Travel"), ("fr-CA", "Voyages")),
    )
    data = report_json(meta, msg)
    assert data is not None
    message = json.loads(data)
    assert message["meta"]["contentLanguages"] == ["en", "fr-ca"]
    (found,) = message["data"]["metadataSets"]
    assert found["names"] == {"en": "Travel", "fr-ca": "Voyages"}
    assert found["attributes"][0]["attributes"][0]["value"] == {
        "en": "Travel",
        "fr-ca": "Voyages",
    }
    assert metadata_json_errors(data) == []


def test_no_values_give_no_json_report() -> None:
    meta, msg = _converted()
    assert report_json(dataclasses.replace(meta, n_values=0, values={}), msg) is None


def test_a_set_with_no_name_still_has_one() -> None:
    meta, msg = _converted()
    data = report_json(dataclasses.replace(meta, names=()), msg)
    assert data is not None
    assert json.loads(data)["data"]["metadataSets"][0]["name"] == ""
    assert metadata_json_errors(data) == []


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        (b"{", "not valid JSON"),
        (b"{}", "(root): 'meta' is a required property"),
        (
            b'{"meta": {"id": "X", "prepared": "2026", "sender": {"id": "S"}},'
            b' "data": {"metadataSets": [{"id": "S"}]}}',
            "data/metadataSets/0",
        ),
    ],
)
def test_json_errors_are_found(data: bytes, problem: str) -> None:
    assert any(problem in found for found in metadata_json_errors(data))


# --- SDMX-ML 2.1 structure, for the .Stat Suite -------------------------------


def test_the_21_structure_is_schema_valid() -> None:
    _, msg = _converted()
    data = msd_ml21(msg)
    assert schema_errors(parse_message(data), "sdmx_ml21") == []


#: One attribute: its ID, maxOccurs, whether it is presentational, its children.
Node = tuple[str, str, bool, list[Any]]


def _tree(elem: etree._Element) -> list[Node]:
    return [
        (
            child.get("id", ""),
            child.get("maxOccurs", "1"),
            child.get("isPresentational") == "true",
            _tree(child),
        )
        for child in elem
        if child.tag == f"{STR}MetadataAttribute"
    ]


def _fields(items: tuple[MetadataField, ...]) -> list[Node]:
    return [
        (
            f.id,
            "unbounded" if f.repeatable else "1",
            f.presentational,
            _fields(f.children),
        )
        for f in items
    ]


def test_the_21_structure_is_the_same_tree() -> None:
    """The attributes, their nesting and repeats are those of FIELDS."""
    _, msg = _converted()
    root = parse_message(msd_ml21(msg))
    (report,) = root.iter(f"{STR}ReportStructure")
    assert _tree(report) == _fields(FIELDS)
    concepts = [c.get("id") for c in root.iter(f"{STR}Concept")]
    assert concepts == [f.id for root_field in FIELDS for f in root_field.walk()]
    (msd,) = root.iter(f"{STR}MetadataStructure")
    assert (msd.get("id"), msd.get("version")) == ("DDI_C_MSD", MSD_VERSION)


def test_the_21_structure_has_a_key_target() -> None:
    """The report structure uses a target on the Dataflow's key."""
    _, msg = _converted()
    root = parse_message(msd_ml21(msg))
    (target,) = root.iter(f"{STR}KeyDescriptorValuesTarget")
    assert target.getparent().get("id") == "KEY_TARGET"  # type: ignore[union-attr]
    (used,) = root.iter(f"{STR}ReportStructure")
    assert used[-1].tag == f"{STR}MetadataTarget"
    assert used[-1][0].get("id") == "KEY_TARGET"
    names = {
        n.get("{http://www.w3.org/XML/1998/namespace}lang")
        for n in root.iter(f"{COM}Name")
    }
    assert names == set(MSD_LANGUAGES)  # whatever the conversion's languages


# --- The DSD annotation -------------------------------------------------------


def _annotations(data: bytes) -> list[tuple[str | None, str | None]]:
    root = parse_message(data)
    (dsd,) = root.iter(f"{STR}DataStructure")
    assert dsd[0].tag == f"{COM}Annotations"
    return [
        (a.findtext(f"{COM}AnnotationType"), a.findtext(f"{COM}AnnotationTitle"))
        for a in dsd[0]
    ]


def test_the_dsd_names_its_metadata_structure() -> None:
    _, msg = _converted()
    urn = msd_urn(msg.agency)
    data = link_dsd_to_msd(sdmx_ml21.render(msg), urn)
    assert schema_errors(parse_message(data), "sdmx_ml21") == []
    assert _annotations(data) == [("METADATA", urn)]


def test_the_link_keeps_other_annotations_and_is_not_repeated() -> None:
    _, msg = _converted()
    msg = dataclasses.replace(msg, study_urn="urn:ddi:ca.example:su-travel:1")
    urn = msd_urn(msg.agency)
    once = link_dsd_to_msd(sdmx_ml21.render(msg), "urn:old")
    twice = link_dsd_to_msd(once, urn)
    assert schema_errors(parse_message(twice), "sdmx_ml21") == []
    assert [kind for kind, _ in _annotations(twice)] == ["StudyURN", "METADATA"]
    assert _annotations(twice)[1] == ("METADATA", urn)


def test_a_message_without_a_dsd_cannot_be_linked() -> None:
    _, msg = _converted()
    data = msd_ml21(msg)
    with pytest.raises(Ddi2SdmxError, match="has no DataStructure"):
        link_dsd_to_msd(data, msd_urn(msg.agency))


# --- .Stat SDMX-CSV -----------------------------------------------------------


def _rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text)))


def test_the_csv_documents_the_whole_dataflow() -> None:
    meta, msg = _converted()
    text, _ = report_dotstat_csv(meta, msg)
    (row,) = _rows(text)
    header = text.splitlines()[0].split(",")
    dotted = attribute_ids()
    assert header[:4] == ["STRUCTURE", "STRUCTURE_ID", "ACTION", "DEST"]
    assert header[4:] == [dotted[p] for p in dotted if p in meta.values]
    assert row["STRUCTURE"] == "dataflow"
    assert row["STRUCTURE_ID"] == "ca.example:DF_STUDY33_INSTANCE(1.0.0)"
    assert row["ACTION"] == "R"
    assert row["DEST"] == "~"
    assert row["CITATION.TITL"] == (
        'en: "Travel Survey of Residents",fr: "Enquête sur les voyages des résidents"'
    )


def test_repeated_texts_are_joined_and_named() -> None:
    meta, msg = _converted()
    text, joined = report_dotstat_csv(meta, msg)
    (row,) = _rows(text)
    authors = meta.values["stdyDscr/citation/rspStmt/AuthEnty"]
    assert "CITATION.AUTH_ENTY" in joined
    assert "CITATION.TITL" not in joined
    english = DOTSTAT_JOIN.join(a["en"] for a in authors)
    assert row["CITATION.AUTH_ENTY"].startswith(f'en: "{english}",fr: "')


def test_quotes_in_a_text_are_escaped() -> None:
    """A ``"`` in a text is ``\\"`` in the cell, and the CSV reads back."""
    meta, msg = _converted()
    meta = dataclasses.replace(meta, values={TITL: [{"en": 'The "Travel" Survey'}]})
    text, _ = report_dotstat_csv(meta, msg)
    assert '""' in text  # the CSV doubles the quotes of the cell
    (row,) = _rows(text)
    assert row["CITATION.TITL"] == 'en: "The \\"Travel\\" Survey"'


def test_a_time_dimension_has_its_column() -> None:
    meta, msg = _converted()
    text, _ = report_dotstat_csv(meta, dataclasses.replace(msg, time_dimension=True))
    (row,) = _rows(text)
    assert row["TIME_PERIOD"] == "~"


def test_the_csv_needs_a_dataflow() -> None:
    meta, msg = _converted()
    with pytest.raises(Ddi2SdmxError, match=r"convert with --dataflow"):
        report_dotstat_csv(meta, dataclasses.replace(msg, dataflow_id=None))


# --- What the formats share ----------------------------------------------------


def test_every_value_is_in_every_format() -> None:
    """The JSON and the CSV carry the values of the SDMX-ML 3.0 report."""
    meta, msg = _converted()
    data = report_json(meta, msg)
    assert data is not None
    leaves = [
        leaf
        for group in json.loads(data)["data"]["metadataSets"][0]["attributes"]
        for leaf in group["attributes"]
    ]
    assert len(leaves) == meta.n_values
    text, _ = report_dotstat_csv(meta, msg)
    (row,) = _rows(text)
    assert len(row) - 4 == len(meta.values)


def test_the_metadata_structure_does_not_follow_the_languages() -> None:
    """DDI_C_MSD 1.0.0 is the same whatever --lang; the metadataflow follows it."""

    def artefacts(lang: list[str]) -> dict[str, bytes]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = convert(STUDY_L, lang=lang, dataflow=True, metadata=True)
        assert result.metadata is not None
        root = parse_message(result.metadata.structure)
        return {
            tag: etree.tostring(elem, method="c14n")
            for tag in ("ConceptScheme", "MetadataStructure", "Metadataflow")
            for elem in root.iter(f"{{*}}{tag}")
        }

    french, both = artefacts(["fr"]), artefacts(["en", "fr"])
    assert french["ConceptScheme"] == both["ConceptScheme"]
    assert french["MetadataStructure"] == both["MetadataStructure"]
    assert french["Metadataflow"] != both["Metadataflow"]
