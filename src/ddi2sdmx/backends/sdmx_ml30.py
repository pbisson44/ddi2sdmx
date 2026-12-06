"""Write a structure message as SDMX-ML 3.0.

References are URNs in element text; attributes are attached to the
observation with ``AttributeRelationship/Observation`` and
``usage="optional"``.

---

Écrit un message de structure en SDMX-ML 3.0.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from functools import partial
from typing import TYPE_CHECKING, BinaryIO

from lxml import etree

from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Codelist,
    Component,
    Localised,
    StructureMessage,
)
from ddi2sdmx.constants import SDMX_NS, SDMX_SCHEMA_LOCATION

if TYPE_CHECKING:
    # lxml spells its element type with an underscore; this is its public name.
    from lxml.etree import _Element as Element

__all__ = ["render", "render_stream"]

_MES = SDMX_NS["mes"]
_STR = SDMX_NS["str"]
_COM = SDMX_NS["com"]
_XSI = SDMX_NS["xsi"]
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_NSMAP = {"mes": _MES, "str": _STR, "com": _COM, "xsi": _XSI}


def render(msg: StructureMessage) -> bytes:
    """Return ``msg`` as an SDMX-ML 3.0 structure message (UTF-8 bytes).

    ---

    Retourne ``msg`` sous forme de message de structure SDMX-ML 3.0.
    """
    root = etree.Element(f"{{{_MES}}}Structure", nsmap=_NSMAP)
    root.set(f"{{{_XSI}}}schemaLocation", SDMX_SCHEMA_LOCATION)
    root.append(_header(msg))
    structures = _sub(root, _MES, "Structures")
    for tag, builders in _sections(msg):
        container = _sub(structures, _STR, tag)
        for build in builders:
            build(container)
    result: bytes = etree.tostring(
        root, pretty_print=True, xml_declaration=True, encoding="UTF-8"
    )
    return result


def render_stream(msg: StructureMessage, out: BinaryIO) -> None:
    """Write ``msg`` to ``out`` one artefact at a time.

    Only one artefact (one codelist, say) is held in memory as a tree at
    a time. The result has the same canonical form as :func:`render`
    (:func:`ddi2sdmx.canonical.canonical`); it differs only in layout
    and in repeated namespace declarations.

    ---

    Écrit ``msg`` dans ``out`` un artefact à la fois.
    """
    with etree.xmlfile(out, encoding="UTF-8") as xf:
        xf.write_declaration()
        attrs = {f"{{{_XSI}}}schemaLocation": SDMX_SCHEMA_LOCATION}
        with xf.element(f"{{{_MES}}}Structure", attrs, nsmap=_NSMAP):
            xf.write("\n  ", _header(msg), pretty_print=True)
            with xf.element(f"{{{_MES}}}Structures"):
                for tag, builders in _sections(msg):
                    with xf.element(f"{{{_STR}}}{tag}"):
                        for build in builders:
                            holder = etree.Element(f"{{{_STR}}}{tag}", nsmap=_NSMAP)
                            build(holder)
                            xf.write(holder[0], pretty_print=True)


def _header(msg: StructureMessage) -> etree._Element:
    header = etree.Element(f"{{{_MES}}}Header", nsmap=_NSMAP)
    _sub(header, _MES, "ID").text = msg.message_id
    _sub(header, _MES, "Test").text = "false"
    _sub(header, _MES, "Prepared").text = _time(msg)
    _sub(header, _MES, "Sender").set("id", msg.sender)
    return header


_Builder = Callable[["Element"], None]


def _sections(msg: StructureMessage) -> Iterator[tuple[str, list[_Builder]]]:
    """Each container of ``Structures``, with a builder per artefact in it."""
    if msg.codelists:
        yield "Codelists", [partial(_codelist, cl=cl, msg=msg) for cl in msg.codelists]
    if msg.concepts:  # none when every concept is reused
        yield "ConceptSchemes", [partial(_concept_scheme, msg=msg)]
    yield "DataStructures", [partial(_data_structure, msg=msg)]
    if msg.dataflow_id:
        yield "Dataflows", [partial(_dataflow, msg=msg)]


def _codelist(container: etree._Element, cl: Codelist, msg: StructureMessage) -> None:
    cl_elem = _maintainable(container, "Codelist", cl.id, msg)
    _texts(cl_elem, "Name", cl.names)
    for code in cl.codes:
        code_elem = _sub(cl_elem, _STR, "Code")
        code_elem.set("id", code.id)
        _texts(code_elem, "Name", code.names)
        if code.parent:
            _sub(code_elem, _STR, "Parent").text = code.parent


def _concept_scheme(container: etree._Element, msg: StructureMessage) -> None:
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
    dim_list = _sub(components, _STR, "DimensionList")
    dim_list.set("id", "DimensionDescriptor")
    for position, comp in enumerate(msg.dimensions, start=1):
        dim = _sub(dim_list, _STR, "Dimension")
        dim.set("id", comp.id)
        dim.set("position", str(position))
        _sub(dim, _STR, "ConceptIdentity").text = msg.concept_urn(comp.id)
        _representation(dim, comp, msg)
    if msg.time_dimension:
        time_dim = _sub(dim_list, _STR, "TimeDimension")
        time_dim.set("id", TIME_PERIOD)
        _sub(time_dim, _STR, "ConceptIdentity").text = msg.concept_urn(TIME_PERIOD)
        rep = _sub(time_dim, _STR, "LocalRepresentation")
        _sub(rep, _STR, "TextFormat").set("textType", "ObservationalTimePeriod")

    if msg.attributes:
        attr_list = _sub(components, _STR, "AttributeList")
        attr_list.set("id", "AttributeDescriptor")
        for comp in msg.attributes:
            attr = _sub(attr_list, _STR, "Attribute")
            attr.set("id", comp.id)
            attr.set("usage", "optional")
            _sub(attr, _STR, "ConceptIdentity").text = msg.concept_urn(comp.id)
            _representation(attr, comp, msg)
            # Survey variables describe each unit: attach to observations.
            _sub(_sub(attr, _STR, "AttributeRelationship"), _STR, "Observation")

    measure_list = _sub(components, _STR, "MeasureList")
    measure_list.set("id", "MeasureDescriptor")
    measure = _sub(measure_list, _STR, "Measure")
    measure.set("id", OBS_VALUE)
    _sub(measure, _STR, "ConceptIdentity").text = msg.concept_urn(OBS_VALUE)


def _dataflow(container: etree._Element, msg: StructureMessage) -> None:
    if msg.dataflow_id is None:  # pragma: no cover - only built when there is one
        return
    df_elem = _maintainable(container, "Dataflow", msg.dataflow_id, msg)
    _texts(df_elem, "Name", msg.dataflow_names)
    _sub(df_elem, _STR, "Structure").text = msg.dsd_urn()


def _sub(parent: etree._Element, ns: str, tag: str) -> etree._Element:
    return etree.SubElement(parent, f"{{{ns}}}{tag}")


def _time(msg: StructureMessage) -> str:
    return msg.prepared.isoformat(timespec="seconds").replace("+00:00", "Z")


def _maintainable(
    parent: etree._Element, tag: str, artefact_id: str, msg: StructureMessage
) -> etree._Element:
    elem = _sub(parent, _STR, tag)
    elem.set("id", artefact_id)
    elem.set("agencyID", msg.agency)
    elem.set("version", msg.version)
    return elem


def _texts(parent: etree._Element, tag: str, texts: Localised) -> None:
    for lang, text in texts:
        elem = _sub(parent, _COM, tag)
        elem.set(_XML_LANG, lang)
        elem.text = text


def _representation(
    parent: etree._Element, comp: Component, msg: StructureMessage
) -> None:
    rep = _sub(parent, _STR, "LocalRepresentation")
    if comp.codelist:
        _sub(rep, _STR, "Enumeration").text = msg.codelist_urn(comp.codelist)
    else:
        _sub(rep, _STR, "TextFormat").set("textType", comp.text_type or "String")
