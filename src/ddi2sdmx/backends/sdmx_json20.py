"""Write a structure message as SDMX-JSON 2.0.0 (the JSON format of SDMX 3.0).

The content is the same as the SDMX-ML 3.0 output. Each Name becomes
``name`` (the primary-language text) plus ``names`` (every language);
references are URNs. Language tags are written in lower case, as the
SDMX-JSON schema requires (``fr-CA`` becomes ``fr-ca``).

---

Écrit un message de structure en SDMX-JSON 2.0.0, le format JSON de
SDMX 3.0, avec le même contenu que la sortie SDMX-ML 3.0.
"""

from __future__ import annotations

from typing import Any

from ddi2sdmx import _json
from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Component,
    Localised,
    StructureMessage,
)

__all__: list[str] = []  # internal module: nothing here is public API

#: The schema this output follows, as its ``$id`` names it.
_SCHEMA_ID = (
    "https://raw.githubusercontent.com/sdmx-twg/sdmx-json/master/"
    "structure-message/tools/schemas/2.0.0/sdmx-json-structure-schema.json"
)


def render(msg: StructureMessage) -> bytes:
    """Return ``msg`` as an SDMX-JSON 2.0.0 structure message (UTF-8 bytes).

    ---

    Retourne ``msg`` sous forme de message de structure SDMX-JSON 2.0.0.
    """
    data: dict[str, Any] = {}
    if msg.codelists:
        data["codelists"] = [
            {
                **_maintainable(cl.id, cl.names, msg),
                "codes": [
                    {
                        "id": code.id,
                        **_names(code.names),
                        **({"parent": code.parent} if code.parent else {}),
                    }
                    for code in cl.codes
                ],
            }
            for cl in msg.codelists
        ]
    if msg.concepts:  # none when every concept is reused
        data["conceptSchemes"] = [
            {
                **_maintainable(msg.scheme_id, msg.scheme_names, msg),
                "concepts": [
                    {
                        "id": c.id,
                        **_names(c.names),
                        **_names(c.descriptions, "description"),
                    }
                    for c in msg.concepts
                ],
            }
        ]
    data["dataStructures"] = [_data_structure(msg)]
    if msg.dataflow_id:
        data["dataflows"] = [
            {
                **_maintainable(msg.dataflow_id, msg.dataflow_names, msg),
                "structure": msg.dsd_urn(),
            }
        ]

    message = {
        "meta": {
            "schema": _SCHEMA_ID,
            "id": msg.message_id,
            "test": False,
            "prepared": msg.prepared.isoformat(timespec="seconds").replace(
                "+00:00", "Z"
            ),
            "contentLanguages": list(dict.fromkeys(_lang(x) for x in msg.languages)),
            "sender": {"id": msg.sender},
        },
        "data": data,
    }
    return _json.dumps(message, indent=True) + b"\n"


def _data_structure(msg: StructureMessage) -> dict[str, Any]:
    dimension_list: dict[str, Any] = {
        "id": "DimensionDescriptor",
        "dimensions": [
            {
                "id": comp.id,
                "conceptIdentity": msg.concept_urn(comp.id),
                "localRepresentation": _representation(comp, msg),
            }
            for comp in msg.dimensions
        ],
    }
    if msg.time_dimension:
        dimension_list["timeDimension"] = {
            "id": TIME_PERIOD,
            "conceptIdentity": msg.concept_urn(TIME_PERIOD),
            "localRepresentation": {"format": {"dataType": "ObservationalTimePeriod"}},
        }
    components: dict[str, Any] = {"dimensionList": dimension_list}
    if msg.attributes:
        components["attributeList"] = {
            "id": "AttributeDescriptor",
            "attributes": [
                {
                    "id": comp.id,
                    "usage": "optional",
                    # Survey variables describe each unit: attach to observations.
                    "attributeRelationship": {"observation": {}},
                    "conceptIdentity": msg.concept_urn(comp.id),
                    "localRepresentation": _representation(comp, msg),
                }
                for comp in msg.attributes
            ],
        }
    components["measureList"] = {
        "id": "MeasureDescriptor",
        "measures": [{"id": OBS_VALUE, "conceptIdentity": msg.concept_urn(OBS_VALUE)}],
    }

    dsd = _maintainable(msg.dsd_id, msg.dsd_names, msg)
    if msg.study_urn:
        dsd["annotations"] = [
            {
                "type": "StudyURN",
                **_names(((msg.languages[0], msg.study_urn),), "text"),
            }
        ]
    dsd["dataStructureComponents"] = components
    return dsd


def _maintainable(
    artefact_id: str, names: Localised, msg: StructureMessage
) -> dict[str, Any]:
    return {
        "id": artefact_id,
        "version": msg.version,
        "agencyID": msg.agency,
        **_names(names),
    }


def _names(texts: Localised, key: str = "name") -> dict[str, Any]:
    """``{key: primary text, key + "s": {lang: text}}``, or nothing."""
    if not texts:
        return {}
    return {key: texts[0][1], f"{key}s": {_lang(lang): text for lang, text in texts}}


def _lang(tag: str) -> str:
    return tag.lower()


def _representation(comp: Component, msg: StructureMessage) -> dict[str, Any]:
    if comp.codelist:
        return {"enumeration": msg.codelist_urn(comp.codelist)}
    return {"format": {"dataType": comp.text_type or "String"}}
