"""A second SDMX-ML 3.0 writer, driven by the official schema.

:func:`message_dict` lays a :class:`StructureMessage` out as plain data
(xmlschema's convention: ``@`` for attributes, ``$`` for text, prefixed
element names); :func:`render_generated` hands it to ``xmlschema``, which
writes the XML from the bundled SDMX-ML 3.0 XSD and refuses anything the
schema does not allow. No code is shared with
:func:`~ddi2sdmx.backends.sdmx_ml30.render`.

:func:`cross_check` reads both writers' output back through the schema
and lists where they differ. Two writers built separately that agree on
every message are good evidence that both follow the schema; tests run
it on every fixture and on generated messages.

Install with ``pip install 'ddi2sdmx[crosscheck]'``.

---

Un second rédacteur SDMX-ML 3.0, piloté par le schéma officiel, et une
vérification croisée des deux rédacteurs.
"""

from __future__ import annotations

from functools import cache
from typing import Any

from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Component,
    Localised,
    StructureMessage,
)
from ddi2sdmx.constants import SDMX_NS, SDMX_SCHEMA_LOCATION
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = ["cross_check", "message_dict", "render_generated"]

_NAMESPACES = {k: SDMX_NS[k] for k in ("mes", "str", "com", "xsi")}
_LANG = "@{http://www.w3.org/XML/1998/namespace}lang"


@cache
def official_schema() -> Any:  # noqa: ANN401 - xmlschema has no type stubs
    try:
        import xmlschema
    except ImportError:
        raise Ddi2SdmxError(
            "The cross-check needs xmlschema: pip install 'ddi2sdmx[crosscheck]'."
        ) from None
    from importlib.resources import files

    xsd = files("ddi2sdmx").joinpath("schemas", "sdmx_ml30", "SDMXMessage.xsd")
    # The official XSD has one restriction xmlschema judges too loose
    # (GroupDimensionBaseType); lax keeps building the rest of it.
    return xmlschema.XMLSchema(str(xsd), validation="lax")


def _texts(texts: Localised) -> list[dict[str, str]]:
    return [{_LANG: lang, "$": text} for lang, text in texts]


def _maintainable(artefact_id: str, msg: StructureMessage) -> dict[str, Any]:
    return {"@id": artefact_id, "@agencyID": msg.agency, "@version": msg.version}


def _representation(comp: Component, msg: StructureMessage) -> dict[str, Any]:
    if comp.codelist:
        return {"str:Enumeration": msg.codelist_urn(comp.codelist)}
    return {"str:TextFormat": {"@textType": comp.text_type or "String"}}


def _codelists(msg: StructureMessage) -> dict[str, Any]:
    lists = []
    for cl in msg.codelists:
        codes = []
        for code in cl.codes:
            entry: dict[str, Any] = {"@id": code.id, "com:Name": _texts(code.names)}
            if code.parent:
                entry["str:Parent"] = code.parent
            codes.append(entry)
        lists.append(
            {
                **_maintainable(cl.id, msg),
                "com:Name": _texts(cl.names),
                "str:Code": codes,
            }
        )
    return {"str:Codelist": lists}


def _concepts(msg: StructureMessage) -> dict[str, Any]:
    concepts = []
    for concept in msg.concepts:
        entry: dict[str, Any] = {"@id": concept.id, "com:Name": _texts(concept.names)}
        if concept.descriptions:
            entry["com:Description"] = _texts(concept.descriptions)
        concepts.append(entry)
    scheme = {
        **_maintainable(msg.scheme_id, msg),
        "com:Name": _texts(msg.scheme_names),
        "str:Concept": concepts,
    }
    return {"str:ConceptScheme": [scheme]}


def _components(msg: StructureMessage) -> dict[str, Any]:
    dims: dict[str, Any] = {
        "@id": "DimensionDescriptor",
        "str:Dimension": [
            {
                "@id": comp.id,
                "@position": position,
                "str:ConceptIdentity": msg.concept_urn(comp.id),
                "str:LocalRepresentation": _representation(comp, msg),
            }
            for position, comp in enumerate(msg.dimensions, start=1)
        ],
    }
    if msg.time_dimension:
        dims["str:TimeDimension"] = {
            "@id": TIME_PERIOD,
            "str:ConceptIdentity": msg.concept_urn(TIME_PERIOD),
            "str:LocalRepresentation": {
                "str:TextFormat": {"@textType": "ObservationalTimePeriod"}
            },
        }
    components: dict[str, Any] = {"str:DimensionList": dims}
    if msg.attributes:
        components["str:AttributeList"] = {
            "@id": "AttributeDescriptor",
            "str:Attribute": [
                {
                    "@id": comp.id,
                    "@usage": "optional",
                    "str:ConceptIdentity": msg.concept_urn(comp.id),
                    "str:LocalRepresentation": _representation(comp, msg),
                    "str:AttributeRelationship": {"str:Observation": None},
                }
                for comp in msg.attributes
            ],
        }
    components["str:MeasureList"] = {
        "@id": "MeasureDescriptor",
        "str:Measure": [
            {"@id": OBS_VALUE, "str:ConceptIdentity": msg.concept_urn(OBS_VALUE)}
        ],
    }
    return components


def message_dict(msg: StructureMessage) -> dict[str, Any]:
    """``msg`` as the data the SDMX-ML 3.0 schema encodes.

    ---

    ``msg`` sous forme de données que le schéma SDMX-ML 3.0 encode.
    """
    dsd: dict[str, Any] = _maintainable(msg.dsd_id, msg)
    if msg.study_urn:
        dsd["com:Annotations"] = {
            "com:Annotation": [
                {
                    "com:AnnotationType": "StudyURN",
                    "com:AnnotationText": _texts(((msg.languages[0], msg.study_urn),)),
                }
            ]
        }
    dsd["com:Name"] = _texts(msg.dsd_names)
    dsd["str:DataStructureComponents"] = _components(msg)

    structures: dict[str, Any] = {}
    if msg.codelists:
        structures["str:Codelists"] = _codelists(msg)
    if msg.concepts:  # none when every concept is reused
        structures["str:ConceptSchemes"] = _concepts(msg)
    structures["str:DataStructures"] = {"str:DataStructure": [dsd]}
    if msg.dataflow_id:
        structures["str:Dataflows"] = {
            "str:Dataflow": [
                {
                    **_maintainable(msg.dataflow_id, msg),
                    "com:Name": _texts(msg.dataflow_names),
                    "str:Structure": msg.dsd_urn(),
                }
            ]
        }
    prepared = msg.prepared.isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "@xsi:schemaLocation": SDMX_SCHEMA_LOCATION,
        "mes:Header": {
            "mes:ID": msg.message_id,
            "mes:Test": False,
            "mes:Prepared": prepared,
            "mes:Sender": {"@id": msg.sender},
        },
        "mes:Structures": structures,
    }


def render_generated(msg: StructureMessage) -> bytes:
    """Write ``msg`` as SDMX-ML 3.0 through the official schema.

    Raises:
        Ddi2SdmxError: If the schema refuses the message, or xmlschema is
            not installed.

    ---

    Écrit ``msg`` en SDMX-ML 3.0 au moyen du schéma officiel.
    """
    import xmlschema

    schema = official_schema()
    try:
        elem = schema.encode(
            message_dict(msg), path="mes:Structure", namespaces=_NAMESPACES
        )
    except xmlschema.XMLSchemaValidationError as exc:
        raise Ddi2SdmxError(
            f"The SDMX-ML 3.0 schema refuses the message: {exc.reason}"
        ) from exc
    text = str(xmlschema.etree_tostring(elem, namespaces=_NAMESPACES))
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + text.encode()


def _decoded(data: bytes) -> Any:  # noqa: ANN401
    return official_schema().to_dict(data.decode(), namespaces=_NAMESPACES)


def _differences(a: Any, b: Any, path: str, out: list[str]) -> None:  # noqa: ANN401
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                side = "main writer" if key not in a else "generated writer"
                out.append(f"{path}/{key}: missing from the {side}'s output")
            else:
                _differences(a[key], b[key], f"{path}/{key}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: {len(a)} items against {len(b)}")
        for i, (x, y) in enumerate(zip(a, b, strict=False)):
            _differences(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: {a!r} against {b!r}")


def cross_check(msg: StructureMessage, data: bytes | None = None) -> list[str]:
    """Where the main writer and the schema-driven writer disagree on ``msg``.

    Args:
        msg: The message.
        data: The main writer's output, if already rendered.

    Returns:
        One line per difference; empty when they agree.

    ---

    Où les deux rédacteurs SDMX-ML 3.0 diffèrent pour ``msg`` ; vide
    s'ils concordent.
    """
    from ddi2sdmx.backends.sdmx_ml30 import render

    main = _decoded(data if data is not None else render(msg))
    generated = _decoded(render_generated(msg))
    found: list[str] = []
    _differences(main, generated, "", found)
    return found
