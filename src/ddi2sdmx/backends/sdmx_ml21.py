"""Write a structure message as SDMX-ML 2.1, for registries not yet on 3.0.

The content is the same as the 3.0 output; only the layout differs:

- references are ``Ref`` elements with ``agencyID``, ``id`` and
  ``version`` (or the concept scheme for a concept) instead of URNs;
- concept schemes sit in ``Concepts``, and Dataflows come before
  Codelists, as the 2.1 schema orders them;
- the measure is the ``PrimaryMeasure`` ``OBS_VALUE``;
- attributes have ``assignmentStatus="Conditional"`` and are attached
  to the primary measure (the 2.1 way to attach to the observation).

---

Écrit un message de structure en SDMX-ML 2.1, pour les registres qui ne
sont pas encore en 3.0. Le contenu est le même qu'en 3.0.
"""

from __future__ import annotations

from lxml import etree

from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Component,
    Localised,
    StructureMessage,
)
from ddi2sdmx.constants import SDMX21_NS, SDMX21_SCHEMA_LOCATION

__all__: list[str] = []  # internal module: nothing here is public API

_MES = SDMX21_NS["mes"]
_STR = SDMX21_NS["str"]
_COM = SDMX21_NS["com"]
_XSI = SDMX21_NS["xsi"]
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def render(msg: StructureMessage) -> bytes:
    """Return ``msg`` as an SDMX-ML 2.1 structure message (UTF-8 bytes).

    ---

    Retourne ``msg`` sous forme de message de structure SDMX-ML 2.1.
    """
    nsmap = {"mes": _MES, "str": _STR, "com": _COM, "xsi": _XSI}
    root = etree.Element(f"{{{_MES}}}Structure", nsmap=nsmap)
    root.set(f"{{{_XSI}}}schemaLocation", SDMX21_SCHEMA_LOCATION)

    header = _sub(root, _MES, "Header")
    _sub(header, _MES, "ID").text = msg.message_id
    _sub(header, _MES, "Test").text = "false"
    _sub(header, _MES, "Prepared").text = msg.prepared.isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")
    _sub(header, _MES, "Sender").set("id", msg.sender)

    structures = _sub(root, _MES, "Structures")
    if msg.dataflow_id:
        _dataflow(_sub(structures, _STR, "Dataflows"), msg.dataflow_id, msg)
    if msg.codelists:
        _codelists(_sub(structures, _STR, "Codelists"), msg)
    if msg.concepts:  # none when every concept is reused
        _concepts(_sub(structures, _STR, "Concepts"), msg)
    _data_structure(_sub(structures, _STR, "DataStructures"), msg)

    result: bytes = etree.tostring(
        root, pretty_print=True, xml_declaration=True, encoding="UTF-8"
    )
    return result


def _dataflow(
    container: etree._Element, dataflow_id: str, msg: StructureMessage
) -> None:
    df_elem = _maintainable(container, "Dataflow", dataflow_id, msg)
    _texts(df_elem, "Name", msg.dataflow_names)
    _ref(
        _sub(df_elem, _STR, "Structure"),
        id=msg.dsd_id,
        agencyID=msg.agency,
        version=msg.version,
        **{"class": "DataStructure", "package": "datastructure"},
    )


def _codelists(container: etree._Element, msg: StructureMessage) -> None:
    for cl in msg.codelists:
        cl_elem = _maintainable(container, "Codelist", cl.id, msg)
        _texts(cl_elem, "Name", cl.names)
        for code in cl.codes:
            code_elem = _sub(cl_elem, _STR, "Code")
            code_elem.set("id", code.id)
            _texts(code_elem, "Name", code.names)
            if code.parent:
                _ref(_sub(code_elem, _STR, "Parent"), id=code.parent)


def _concepts(container: etree._Element, msg: StructureMessage) -> None:
    cs_elem = _maintainable(container, "ConceptScheme", msg.scheme_id, msg)
    _texts(cs_elem, "Name", msg.scheme_names)
    for concept in msg.concepts:
        c_elem = _sub(cs_elem, _STR, "Concept")
        c_elem.set("id", concept.id)
        _texts(c_elem, "Name", concept.names)
        _texts(c_elem, "Description", concept.descriptions)


def _data_structure(container: etree._Element, msg: StructureMessage) -> None:
    dsd_elem = _maintainable(container, "DataStructure", msg.dsd_id, msg)
    if msg.study_urn:
        ann = _sub(_sub(dsd_elem, _COM, "Annotations"), _COM, "Annotation")
        _sub(ann, _COM, "AnnotationType").text = "StudyURN"
        _texts(ann, "AnnotationText", ((msg.languages[0], msg.study_urn),))
    _texts(dsd_elem, "Name", msg.dsd_names)
    components = _sub(dsd_elem, _STR, "DataStructureComponents")
    _dimensions(components, msg)
    if msg.attributes:
        _attributes(components, msg)
    measure_list = _sub(components, _STR, "MeasureList")
    measure_list.set("id", "MeasureDescriptor")
    measure = _sub(measure_list, _STR, "PrimaryMeasure")
    measure.set("id", OBS_VALUE)
    _concept_identity(measure, OBS_VALUE, msg)


def _dimensions(components: etree._Element, msg: StructureMessage) -> None:
    dim_list = _sub(components, _STR, "DimensionList")
    dim_list.set("id", "DimensionDescriptor")
    position = 0
    for position, comp in enumerate(msg.dimensions, start=1):
        dim = _sub(dim_list, _STR, "Dimension")
        dim.set("id", comp.id)
        dim.set("position", str(position))
        _concept_identity(dim, comp.id, msg)
        _representation(dim, comp, msg)
    if msg.time_dimension:
        time_dim = _sub(dim_list, _STR, "TimeDimension")
        time_dim.set("id", TIME_PERIOD)
        time_dim.set("position", str(position + 1))
        _concept_identity(time_dim, TIME_PERIOD, msg)
        rep = _sub(time_dim, _STR, "LocalRepresentation")
        _sub(rep, _STR, "TextFormat").set("textType", "ObservationalTimePeriod")


def _attributes(components: etree._Element, msg: StructureMessage) -> None:
    attr_list = _sub(components, _STR, "AttributeList")
    attr_list.set("id", "AttributeDescriptor")
    for comp in msg.attributes:
        attr = _sub(attr_list, _STR, "Attribute")
        attr.set("id", comp.id)
        attr.set("assignmentStatus", "Conditional")
        _concept_identity(attr, comp.id, msg)
        _representation(attr, comp, msg)
        relationship = _sub(attr, _STR, "AttributeRelationship")
        _ref(_sub(relationship, _STR, "PrimaryMeasure"), id=OBS_VALUE)


def _sub(parent: etree._Element, ns: str, tag: str) -> etree._Element:
    return etree.SubElement(parent, f"{{{ns}}}{tag}")


def _ref(parent: etree._Element, **attrs: str) -> None:
    """Append an (unqualified) 2.1 ``Ref`` element."""
    ref = etree.SubElement(parent, "Ref")
    for key, value in attrs.items():
        ref.set(key, value)


def _maintainable(
    parent: etree._Element, tag: str, artefact_id: str, msg: StructureMessage
) -> etree._Element:
    elem = _sub(parent, _STR, tag)
    elem.set("id", artefact_id)
    elem.set("agencyID", msg.agency)
    elem.set("version", msg.version)
    elem.set("isFinal", "false")
    return elem


def _texts(parent: etree._Element, tag: str, texts: Localised) -> None:
    for lang, text in texts:
        elem = _sub(parent, _COM, tag)
        elem.set(_XML_LANG, lang)
        elem.text = text


def _concept_identity(
    parent: etree._Element, concept_id: str, msg: StructureMessage
) -> None:
    target = msg.concept_target(concept_id)
    _ref(
        _sub(parent, _STR, "ConceptIdentity"),
        id=target.item or concept_id,
        maintainableParentID=target.id,
        maintainableParentVersion=target.version,
        agencyID=target.agency,
        **{"class": "Concept", "package": "conceptscheme"},
    )


def _representation(
    parent: etree._Element, comp: Component, msg: StructureMessage
) -> None:
    rep = _sub(parent, _STR, "LocalRepresentation")
    if comp.codelist:
        target = msg.codelist_target(comp.codelist)
        _ref(
            _sub(rep, _STR, "Enumeration"),
            id=target.id,
            agencyID=target.agency,
            version=target.version,
            **{"class": "Codelist", "package": "codelist"},
        )
    else:
        _sub(rep, _STR, "TextFormat").set("textType", comp.text_type or "String")
