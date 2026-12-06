"""Read SDMX-ML 3.0 written by ddi2sdmx back into a message.

This checks that writing loses nothing.

:func:`read` is the inverse of :func:`~ddi2sdmx.backends.sdmx_ml30.render`.
Two things a message holds are not written, so they cannot come back:

- the *requested* languages: only the languages texts are written in
  are (the primary one first when a study URN annotation shows it);
- the *local* name of a reused codelist: the file names only the
  codelist reused, so the reader calls it by its reference key.

:func:`normal_form` puts a message in the same terms. The round trip
then is exact: ``read(render(m)) == normal_form(m)`` for every message,
and ``render(normal_form(m)) == render(m)``: the normal form writes the
very same bytes, so nothing it drops was ever in the output.
``tests/test_roundtrip.py`` checks both on every fixture and on
generated surveys, with and without reuse.

---

Relire le SDMX-ML 3.0 écrit par ddi2sdmx, pour vérifier que l'écriture
ne perd rien : ``read(render(m)) == normal_form(m)``.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime

from lxml import etree

from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Code,
    Codelist,
    Component,
    Concept,
    Localised,
    Ref,
    StructureMessage,
)
from ddi2sdmx.constants import SDMX_NS
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = ["normal_form", "read"]

_MES = f"{{{SDMX_NS['mes']}}}"
_STR = f"{{{SDMX_NS['str']}}}"
_COM = f"{{{SDMX_NS['com']}}}"
_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)


def _texts(elem: etree._Element, tag: str) -> Localised:
    return tuple(
        (str(e.get(_LANG)), e.text or "") for e in elem.findall(f"{_COM}{tag}")
    )


def _one(parent: etree._Element, path: str) -> etree._Element:
    found = parent.find(path)
    if found is None:
        raise Ddi2SdmxError(f"Not an SDMX-ML 3.0 message from ddi2sdmx: no {path}.")
    return found


def read(data: bytes) -> StructureMessage:
    """The message an SDMX-ML 3.0 structure file written by ddi2sdmx holds.

    Raises:
        Ddi2SdmxError: If ``data`` is not such a file.

    ---

    Le message que contient un fichier SDMX-ML 3.0 écrit par ddi2sdmx.
    """
    try:
        root = etree.fromstring(data, _PARSER)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(f"Not well-formed XML: {exc}") from exc
    header = _one(root, f"{_MES}Header")
    structures = _one(root, f"{_MES}Structures")
    scheme = _one(structures, f"{_STR}ConceptSchemes/{_STR}ConceptScheme")
    dsd = _one(structures, f"{_STR}DataStructures/{_STR}DataStructure")
    agency, version = str(dsd.get("agencyID")), str(dsd.get("version"))
    scheme_id = str(scheme.get("id"))

    codelists = tuple(
        Codelist(
            str(cl.get("id")),
            _texts(cl, "Name"),
            tuple(
                Code(
                    str(code.get("id")),
                    _texts(code, "Name"),
                    code.findtext(f"{_STR}Parent"),
                )
                for code in cl.findall(f"{_STR}Code")
            ),
        )
        for cl in structures.iterfind(f"{_STR}Codelists/{_STR}Codelist")
    )
    local_lists = {cl.id for cl in codelists}
    concept_refs: list[tuple[str, Ref]] = []
    codelist_refs: dict[str, Ref] = {}

    def concept_of(elem: etree._Element, comp_id: str) -> None:
        _, ref = Ref.from_urn(_one(elem, f"{_STR}ConceptIdentity").text or "")
        if ref != Ref(agency, scheme_id, version, comp_id):
            concept_refs.append((comp_id, ref))

    def component(elem: etree._Element) -> Component:
        comp_id = str(elem.get("id"))
        concept_of(elem, comp_id)
        rep = _one(elem, f"{_STR}LocalRepresentation")
        enum = rep.find(f"{_STR}Enumeration")
        if enum is None:
            text = _one(rep, f"{_STR}TextFormat").get("textType")
            return Component(comp_id, None, text)
        _, ref = Ref.from_urn(enum.text or "")
        if ref.agency == agency and ref.version == version and ref.id in local_lists:
            return Component(comp_id, ref.id, None)
        codelist_refs.setdefault(ref.key, ref)
        return Component(comp_id, ref.key, None)

    dim_list = _one(dsd, f"{_STR}DataStructureComponents/{_STR}DimensionList")
    dimensions = tuple(component(d) for d in dim_list.findall(f"{_STR}Dimension"))
    time = dim_list.find(f"{_STR}TimeDimension")
    if time is not None:
        concept_of(time, TIME_PERIOD)
    attributes = tuple(
        component(a)
        for a in dsd.iterfind(
            f"{_STR}DataStructureComponents/{_STR}AttributeList/{_STR}Attribute"
        )
    )
    measure = _one(
        dsd, f"{_STR}DataStructureComponents/{_STR}MeasureList/{_STR}Measure"
    )
    concept_of(measure, OBS_VALUE)

    annotation = dsd.find(f"{_COM}Annotations/{_COM}Annotation")
    study_urn, primary = None, None
    if annotation is not None:
        texts = _texts(annotation, "AnnotationText")
        primary, study_urn = texts[0]
    dataflow = structures.find(f"{_STR}Dataflows/{_STR}Dataflow")

    body = StructureMessage(
        message_id=header.findtext(f"{_MES}ID") or "",
        prepared=datetime.fromisoformat(
            (header.findtext(f"{_MES}Prepared") or "").replace("Z", "+00:00")
        ),
        sender=str(_one(header, f"{_MES}Sender").get("id")),
        languages=(),
        agency=agency,
        version=version,
        codelists=codelists,
        scheme_id=scheme_id,
        scheme_names=_texts(scheme, "Name"),
        concepts=tuple(
            Concept(str(c.get("id")), _texts(c, "Name"), _texts(c, "Description"))
            for c in scheme.findall(f"{_STR}Concept")
        ),
        dsd_id=str(dsd.get("id")),
        dsd_names=_texts(dsd, "Name"),
        study_urn=study_urn,
        dimensions=dimensions,
        time_dimension=time is not None,
        attributes=attributes,
        dataflow_id=dataflow.get("id") if dataflow is not None else None,
        dataflow_names=_texts(dataflow, "Name") if dataflow is not None else (),
        concept_refs=tuple(concept_refs),
        codelist_refs=tuple(codelist_refs.items()),
    )
    return replace(body, languages=_carried(body, primary))


def _all_texts(msg: StructureMessage) -> Iterator[Localised]:
    """Every text of the message, in the order the writer writes them."""
    for cl in msg.codelists:
        yield cl.names
        for code in cl.codes:
            yield code.names
    yield msg.scheme_names
    for concept in msg.concepts:
        yield concept.names
        yield concept.descriptions
    yield msg.dsd_names
    yield msg.dataflow_names


def _carried(msg: StructureMessage, primary: str | None) -> tuple[str, ...]:
    """The languages the written texts carry, in order of first use.

    The language of the study URN annotation, when there is one, comes first.
    """
    seen: dict[str, None] = {primary: None} if primary else {}
    for texts in _all_texts(msg):
        for lang, _ in texts:
            seen.setdefault(lang, None)
    return tuple(seen)


def normal_form(msg: StructureMessage) -> StructureMessage:
    """``msg`` as :func:`read` gives it back.

    That is: only the languages written, reused codelists named by their
    reference key, the references in the order the writer meets them, and
    the time to the second.

    ---

    ``msg`` tel que :func:`read` le rend.
    """
    local = dict(msg.codelist_refs)

    def rename(comp: Component) -> Component:
        if comp.codelist in local:
            return replace(comp, codelist=local[comp.codelist].key)
        return comp

    dimensions = tuple(rename(c) for c in msg.dimensions)
    attributes = tuple(rename(c) for c in msg.attributes)
    codelist_refs: dict[str, Ref] = {}
    for comp in (*dimensions, *attributes):
        if comp.codelist is not None and comp.codelist in {
            r.key for r in local.values()
        }:
            ref = next(r for r in local.values() if r.key == comp.codelist)
            codelist_refs.setdefault(ref.key, ref)
    order = [c.id for c in dimensions]
    if msg.time_dimension:
        order.append(TIME_PERIOD)
    order += [c.id for c in attributes] + [OBS_VALUE]
    concepts = dict(msg.concept_refs)
    concept_refs = tuple((name, concepts[name]) for name in order if name in concepts)
    body = replace(
        msg,
        prepared=msg.prepared.replace(microsecond=0),
        dimensions=dimensions,
        attributes=attributes,
        codelist_refs=tuple(codelist_refs.items()),
        concept_refs=concept_refs,
    )
    primary = msg.languages[0] if msg.study_urn and msg.languages else None
    return replace(body, languages=_carried(body, primary))
