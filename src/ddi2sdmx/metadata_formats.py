"""The reference metadata in the forms registries take.

:func:`ddi2sdmx.metadata.build_reference_metadata` writes the metadata
structure and the report in SDMX-ML 3.0. Registries want other forms:

- **FMR** takes the structure in SDMX-ML 3.0, as written, and the report
  as an SDMX-JSON 2.0 metadata message: :func:`report_json`.
- **The .Stat Suite** takes an SDMX-ML 2.1 metadata structure
  (:func:`msd_ml21`), linked to the DSD by a ``METADATA`` annotation
  (:func:`link_dsd_to_msd`), and the report as .Stat's SDMX-CSV
  (:func:`report_dotstat_csv`). It holds one value per attribute, so
  repeated texts are joined with ``"; "``.

Each is written from :class:`~ddi2sdmx.metadata.ReferenceMetadata` and
the structure message of the same conversion, and says the same things
as the SDMX-ML 3.0 report.

---

Les métadonnées de référence sous les formes que prennent les registres :
le rapport en SDMX-JSON 2.0 pour FMR ; une structure SDMX-ML 2.1, une
annotation de la DSD et le rapport en SDMX-CSV pour la suite .Stat.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from lxml import etree

from ddi2sdmx import _json
from ddi2sdmx.backends.structure import TIME_PERIOD, Ref, localise
from ddi2sdmx.constants import SDMX21_NS, SDMX21_SCHEMA_LOCATION
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.metadata import (
    FIELDS,
    MSD_ID,
    MSD_LANGUAGES,
    MSD_NAMES,
    MSD_VERSION,
    SCHEME_ID,
    SCHEME_NAMES,
    MetadataField,
    attribute_ids,
    flow_ref,
    set_id,
    target_urn,
)

if TYPE_CHECKING:
    from ddi2sdmx.backends.structure import Localised, StructureMessage
    from ddi2sdmx.metadata import ReferenceMetadata
    from ddi2sdmx.model import Texts

__all__ = [
    "DOTSTAT_JOIN",
    "METADATA_ANNOTATION",
    "link_dsd_to_msd",
    "msd_ml21",
    "report_dotstat_csv",
    "report_json",
]

#: What joins the texts of an attribute that occurs more than once, for
#: the .Stat Suite, which holds one value per attribute.
DOTSTAT_JOIN = "; "

#: The type of the DSD annotation that names its metadata structure, as
#: the .Stat Suite reads it.
METADATA_ANNOTATION = "METADATA"

#: The schema the SDMX-JSON report follows, as its ``id`` names it.
_JSON_SCHEMA_ID = (
    "https://raw.githubusercontent.com/sdmx-twg/sdmx-json/master/"
    "metadata-message/tools/schemas/2.0.0/sdmx-json-metadata-schema.json"
)

_MES = SDMX21_NS["mes"]
_STR = SDMX21_NS["str"]
_COM = SDMX21_NS["com"]
_XSI = SDMX21_NS["xsi"]
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

#: IDs of the 2.1 metadata target, as the .Stat Suite expects them.
_TARGET_ID = "KEY_TARGET"
_REPORT_ID = "REPORT_STRUCTURE"


def report_json(meta: ReferenceMetadata, msg: StructureMessage) -> bytes | None:
    """The report as an SDMX-JSON 2.0 metadata message, for FMR.

    It holds one metadata set with the same attributes as the SDMX-ML 3.0
    report: a group holds its attributes and has no value, and each
    occurrence of an attribute is an object of its own. Language tags are
    written in lower case, as the SDMX-JSON schema requires.

    Args:
        meta: The reference metadata of the conversion.
        msg: The structure message of the same conversion.

    Returns:
        The message as UTF-8 bytes, or ``None`` when the report has no
        value: there is nothing to send.

    ---

    Le rapport en message de métadonnées SDMX-JSON 2.0, pour FMR ;
    ``None`` s'il n'a aucune valeur.
    """
    if not meta.n_values:
        return None
    attributes = [found for root in FIELDS for found in _json_attribute(root, meta)]
    metadata_set: dict[str, Any] = {
        "id": set_id(msg),
        "agencyID": msg.agency,
        "version": msg.version,
        **_json_names(meta.names),
        "metadataflow": flow_ref(msg).urn("Metadataflow"),
        "targets": [target_urn(msg)],
        "attributes": attributes,
    }
    message = {
        "meta": {
            "schema": _JSON_SCHEMA_ID,
            "id": f"{msg.message_id}_MD",
            "test": False,
            "prepared": _prepared(msg),
            "contentLanguages": list(dict.fromkeys(x.lower() for x in meta.langs)),
            "sender": {"id": msg.sender},
        },
        "data": {"metadataSets": [metadata_set]},
    }
    return _json.dumps(message, indent=True) + b"\n"


def msd_ml21(msg: StructureMessage) -> bytes:
    """The concept scheme and metadata structure in SDMX-ML 2.1.

    The attributes and concepts are those of the SDMX-ML 3.0 structure.
    SDMX 2.1 also needs a metadata target: ``KEY_TARGET``, a key of the
    Dataflow (``KeyDescriptorValuesTarget``), which the report structure
    ``REPORT_STRUCTURE`` uses. The metadataflow is left out: the .Stat
    Suite finds the structure through the DSD's annotation instead.

    Args:
        msg: The structure message of the conversion: its agency, header
            and preparation time are reused. Names are written in
            :data:`~ddi2sdmx.metadata.MSD_LANGUAGES`, whatever its languages,
            as in the SDMX-ML 3.0 structure.

    Returns:
        An SDMX-ML 2.1 structure message, as UTF-8 bytes.

    ---

    Le schéma de concepts et la structure de métadonnées en SDMX-ML 2.1,
    avec la cible de métadonnées qu'exige SDMX 2.1.
    """
    nsmap = {"mes": _MES, "str": _STR, "com": _COM, "xsi": _XSI}
    root = etree.Element(f"{{{_MES}}}Structure", nsmap=nsmap)
    root.set(f"{{{_XSI}}}schemaLocation", SDMX21_SCHEMA_LOCATION)
    header = _sub(root, _MES, "Header")
    _sub(header, _MES, "ID").text = f"{msg.message_id}_MSD"
    _sub(header, _MES, "Test").text = "false"
    _sub(header, _MES, "Prepared").text = _prepared(msg)
    _sub(header, _MES, "Sender").set("id", msg.sender)
    structures = _sub(root, _MES, "Structures")

    scheme = _maintainable(
        _sub(structures, _STR, "Concepts"), "ConceptScheme", SCHEME_ID, msg
    )
    _texts(scheme, "Name", localise(MSD_LANGUAGES, SCHEME_NAMES, ""))
    for root_field in FIELDS:
        for item in root_field.walk():
            concept = _sub(scheme, _STR, "Concept")
            concept.set("id", item.id)
            _texts(concept, "Name", localise(MSD_LANGUAGES, item.names, item.id))
            descriptions = localise(MSD_LANGUAGES, item.descriptions, "")
            _texts(concept, "Description", descriptions)

    msd = _maintainable(
        _sub(structures, _STR, "MetadataStructures"), "MetadataStructure", MSD_ID, msg
    )
    _texts(msd, "Name", localise(MSD_LANGUAGES, MSD_NAMES, ""))
    components = _sub(msd, _STR, "MetadataStructureComponents")
    target = _sub(components, _STR, "MetadataTarget")
    target.set("id", _TARGET_ID)
    key = _sub(target, _STR, "KeyDescriptorValuesTarget")
    key.set("id", "DIMENSION_DESCRIPTOR_VALUES_TARGET")
    text_format = _sub(_sub(key, _STR, "LocalRepresentation"), _STR, "TextFormat")
    text_format.set("textType", "KeyValues")
    report = _sub(components, _STR, "ReportStructure")
    report.set("id", _REPORT_ID)
    for root_field in FIELDS:
        _msd_attribute(report, root_field, msg.agency)
    used = _sub(report, _STR, "MetadataTarget")
    etree.SubElement(used, "Ref").set("id", _TARGET_ID)
    return _bytes(root)


def link_dsd_to_msd(sdmx21: bytes, urn: str) -> bytes:
    """Link the DSD of an SDMX-ML 2.1 message to a metadata structure.

    The .Stat Suite finds the metadata structure of a Dataflow through an
    annotation of its DSD, of type ``METADATA``, whose title is the
    structure's URN. Each DSD of the message gets one, in place of any it
    had; its other annotations, such as ``StudyURN``, are kept.

    Args:
        sdmx21: An SDMX-ML 2.1 structure message with a DSD.
        urn: The URN of the metadata structure, e.g. from
            :func:`ddi2sdmx.metadata.msd_urn`.

    Returns:
        The message with the annotation, as UTF-8 bytes.

    Raises:
        Ddi2SdmxError: If the message has no DSD.

    ---

    Relie la DSD d'un message SDMX-ML 2.1 à une structure de métadonnées
    par une annotation ``METADATA``.
    """
    from ddi2sdmx.transform.validate import parse_message

    root = parse_message(sdmx21)
    found = list(root.iter(f"{{{_STR}}}DataStructure"))
    if not found:
        raise Ddi2SdmxError(
            "The SDMX-ML 2.1 message has no DataStructure to link to the "
            "metadata structure."
        )
    for dsd in found:
        holder = dsd.find(f"{{{_COM}}}Annotations")
        if holder is None:
            holder = etree.Element(f"{{{_COM}}}Annotations")
            dsd.insert(0, holder)
        for old in holder.findall(f"{{{_COM}}}Annotation"):
            if old.findtext(f"{{{_COM}}}AnnotationType") == METADATA_ANNOTATION:
                holder.remove(old)
        annotation = _sub(holder, _COM, "Annotation")
        _sub(annotation, _COM, "AnnotationTitle").text = urn
        _sub(annotation, _COM, "AnnotationType").text = METADATA_ANNOTATION
    return _bytes(root)


def report_dotstat_csv(
    meta: ReferenceMetadata, msg: StructureMessage
) -> tuple[str, tuple[str, ...]]:
    r"""The report as the SDMX-CSV the .Stat Suite's Transfer service takes.

    One row documents the whole Dataflow: every dimension is ``~``, and
    the action is ``R``, which replaces the values the Dataflow had. Each
    attribute with a value has a column, named by its dotted ID
    (``CITATION.TITL``). A cell holds one text per language,
    ``en: "...",fr: "..."``, with ``"`` written ``\"``. The .Stat Suite
    holds one value per attribute, so the texts of an attribute that
    occurs more than once are joined with :data:`DOTSTAT_JOIN`.

    Args:
        meta: The reference metadata of the conversion.
        msg: The structure message of the same conversion.

    Returns:
        The CSV text, and the dotted IDs of the attributes whose texts
        were joined.

    Raises:
        Ddi2SdmxError: If the conversion wrote no Dataflow: the .Stat
            Suite attaches reference metadata to a Dataflow.

    ---

    Le rapport dans le SDMX-CSV que prend le service Transfer de la suite
    .Stat : une ligne pour tout le Dataflow, action ``R``.
    """
    if not msg.dataflow_id:
        raise Ddi2SdmxError(
            "The .Stat Suite attaches reference metadata to a Dataflow: "
            "convert with --dataflow (dataflow = true)."
        )
    dotted = attribute_ids()
    key = [comp.id for comp in msg.dimensions]
    if msg.time_dimension:
        key.append(TIME_PERIOD)
    header = ["STRUCTURE", "STRUCTURE_ID", "ACTION", *key]
    flow = Ref(msg.agency, msg.dataflow_id, msg.version)
    row = ["dataflow", f"{flow.agency}:{flow.id}({flow.version})", "R"]
    row += ["~"] * len(key)
    joined: list[str] = []
    for item in (f for root in FIELDS for f in root.walk()):
        found = meta.values.get(item.path)
        if item.presentational or not found:
            continue
        header.append(dotted[item.path])
        row.append(_dotstat_cell(found, meta.langs))
        if len(found) > 1:
            joined.append(dotted[item.path])
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerow(row)
    return out.getvalue(), tuple(joined)


def _dotstat_cell(found: list[Texts], langs: Sequence[str]) -> str:
    """One cell: each language's texts, joined, as ``lang: "text"``."""
    by_lang: dict[str, list[str]] = {}
    for texts in found:
        for lang, text in localise(langs, texts, ""):
            by_lang.setdefault(lang, []).append(text)
    return ",".join(
        f'{lang}: "{_escaped(DOTSTAT_JOIN.join(parts))}"'
        for lang, parts in by_lang.items()
    )


def _escaped(text: str) -> str:
    r"""``text`` with each ``"`` written ``\"``, as .Stat cells need."""
    return text.replace('"', '\\"')


def _json_attribute(item: MetadataField, meta: ReferenceMetadata) -> list[Any]:
    """``item`` as SDMX-JSON attributes: one per occurrence, or a group."""
    if item.presentational:
        kids = [
            found for child in item.children for found in _json_attribute(child, meta)
        ]
        return [{"id": item.id, "attributes": kids}] if kids else []
    return [
        {
            "id": item.id,
            "value": {
                lang.lower(): text for lang, text in localise(meta.langs, texts, "")
            },
        }
        for texts in meta.values.get(item.path, [])
    ]


def _json_names(names: Localised) -> dict[str, Any]:
    """``name`` (the main language's) and ``names`` (every language)."""
    if not names:
        return {"name": ""}
    return {"name": names[0][1], "names": {lang.lower(): text for lang, text in names}}


def _msd_attribute(parent: etree._Element, item: MetadataField, agency: str) -> None:
    elem = _sub(parent, _STR, "MetadataAttribute")
    elem.set("id", item.id)
    elem.set("minOccurs", "0")
    elem.set("maxOccurs", "unbounded" if item.repeatable else "1")
    if item.presentational:
        elem.set("isPresentational", "true")
    ref = etree.SubElement(_sub(elem, _STR, "ConceptIdentity"), "Ref")
    ref.set("id", item.id)
    ref.set("maintainableParentID", SCHEME_ID)
    ref.set("maintainableParentVersion", MSD_VERSION)
    ref.set("agencyID", agency)
    ref.set("class", "Concept")
    ref.set("package", "conceptscheme")
    if not item.presentational:
        text_format = _sub(_sub(elem, _STR, "LocalRepresentation"), _STR, "TextFormat")
        text_format.set("textType", "String")
        text_format.set("isMultiLingual", "true")
    for child in item.children:
        _msd_attribute(elem, child, agency)


def _maintainable(
    parent: etree._Element, tag: str, artefact_id: str, msg: StructureMessage
) -> etree._Element:
    """A maintainable artefact of ``msg``'s agency, at :data:`MSD_VERSION`."""
    elem = _sub(parent, _STR, tag)
    elem.set("id", artefact_id)
    elem.set("agencyID", msg.agency)
    elem.set("version", MSD_VERSION)
    elem.set("isFinal", "false")
    return elem


def _prepared(msg: StructureMessage) -> str:
    return msg.prepared.isoformat(timespec="seconds").replace("+00:00", "Z")


def _texts(parent: etree._Element, tag: str, texts: Localised) -> None:
    for lang, text in texts:
        elem = _sub(parent, _COM, tag)
        elem.set(_XML_LANG, lang)
        elem.text = text


def _sub(parent: etree._Element, ns: str, tag: str) -> etree._Element:
    return etree.SubElement(parent, f"{{{ns}}}{tag}")


def _bytes(root: etree._Element) -> bytes:
    result: bytes = etree.tostring(
        root, pretty_print=True, xml_declaration=True, encoding="UTF-8"
    )
    return result
