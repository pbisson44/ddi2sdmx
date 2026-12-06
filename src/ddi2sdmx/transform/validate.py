"""Check that an SDMX-ML 3.0 structure message is valid.

Validation has three layers:

1. **XML Schema.** The message is checked against the official
   SDMX-ML 3.0.0 XSD files bundled in ``ddi2sdmx/schemas/sdmx_ml30``.
   This needs only ``lxml``.
2. **Structure rules the schema cannot express.** IDs must be unique
   within their scope, and every ``ConceptIdentity`` and
   ``Enumeration`` reference must point at a concept or codelist in
   the same message.
3. **sdmx1 (optional).** If the ``sdmx1`` package is installed
   (``pip install 'ddi2sdmx[validate]'``), the message must also load
   with ``sdmx.read_sdmx()``.

---

Vérifie qu'un message de structure SDMX-ML 3.0 est valide : schéma XML
officiel, règles de structure (IDs uniques, références résolues) et,
si installé, lecture par ``sdmx1``.
"""

from __future__ import annotations

import io
import json
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any

from lxml import etree

from ddi2sdmx.backends.structure import urn_prefix
from ddi2sdmx.constants import SDMX_NS
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__: list[str] = []  # internal module: nothing here is public API

_STR = SDMX_NS["str"]
_MAX_REPORTED = 10

#: Parser for messages being checked: no entities, no DTD, no network.
_SAFE_PARSER = etree.XMLParser(
    resolve_entities=False, no_network=True, huge_tree=False, load_dtd=False
)

_CONCEPT_URN = urn_prefix("Concept")
_CODELIST_URN = urn_prefix("Codelist")
_DSD_URN = urn_prefix("DataStructure")


@lru_cache(maxsize=2)
def _schema(folder: str = "sdmx_ml30") -> etree.XMLSchema:
    """Load a bundled SDMX-ML message schema once."""
    xsd = files("ddi2sdmx").joinpath("schemas", folder, "SDMXMessage.xsd")
    return etree.XMLSchema(etree.parse(str(xsd), _SAFE_PARSER))


@lru_cache(maxsize=2)
def _json_validator(
    name: str = "sdmx-json-structure-schema.json",
) -> Any:  # noqa: ANN401 - jsonschema has no type stubs
    """Load a bundled SDMX-JSON 2.0 schema once."""
    import jsonschema

    path = files("ddi2sdmx").joinpath("schemas", "sdmx_json20", name)
    schema = json.loads(path.read_text(encoding="utf-8"))
    cls = jsonschema.validators.validator_for(schema, jsonschema.Draft202012Validator)
    return cls(schema)


def _json_schema_problems(message: object, name: str) -> list[str]:
    """One sentence per JSON Schema error, by path in the message."""
    return [
        f"{'/'.join(str(p) for p in err.absolute_path) or '(root)'}: {err.message}"
        for err in sorted(
            _json_validator(name).iter_errors(message), key=lambda e: list(e.path)
        )
    ]


def metadata_json_errors(data: bytes) -> list[str]:
    """Return the schema errors of an SDMX-JSON 2.0 metadata message.

    Checks the bundled SDMX-JSON 2.0.0 metadata JSON Schema.

    ---

    Retourne les erreurs de schéma d'un message de métadonnées
    SDMX-JSON 2.0.
    """
    try:
        message = json.loads(data)
    except ValueError as exc:
        return [f"not valid JSON: {exc}"]
    return _json_schema_problems(message, "sdmx-json-metadata-schema.json")


def schema_errors(root: etree._Element, folder: str = "sdmx_ml30") -> list[str]:
    """Return XML Schema errors for an SDMX-ML message.

    Args:
        root: The parsed message root element.
        folder: Bundled schema to use: ``"sdmx_ml30"`` (default) or
            ``"sdmx_ml21"``.

    Returns:
        One string per error, ``"line N: message"``. Empty if valid.

    ---

    Retourne les erreurs de schéma XML d'un message SDMX-ML 3.0.
    """
    schema = _schema(folder)
    if schema.validate(root):
        return []
    log = schema.error_log
    return [f"line {e.line}: {e.message}" for e in log]  # type: ignore[attr-defined]


@dataclass(slots=True)
class Artefacts:
    """What a structure message defines and references, in any format.

    Keys are ``agency:id(version)``; concept keys add ``.conceptID``.
    Each reference keeps the text to show in an error message.

    ---

    Ce qu'un message de structure définit et référence, quel que soit
    son format.
    """

    schemes: list[tuple[str, list[str]]] = field(default_factory=list)
    codelists: list[tuple[str, list[str]]] = field(default_factory=list)
    dsds: list[tuple[str, list[str]]] = field(default_factory=list)
    dataflows: list[tuple[str, str]] = field(default_factory=list)
    concept_refs: list[tuple[str, str]] = field(default_factory=list)
    codelist_refs: list[tuple[str, str]] = field(default_factory=list)


def artefact_errors(
    found: Artefacts, external: frozenset[str] = frozenset()
) -> list[str]:
    """Return the SDMX rule errors in ``found``.

    IDs must be unique within each concept scheme, codelist and data
    structure, maintainable artefacts must not repeat, and every concept,
    codelist and Dataflow-to-DSD reference must resolve in the message,
    unless it is one of the ``external`` keys (reused artefacts).

    ---

    Retourne les erreurs de règles SDMX : IDs en double et références
    non résolues.
    """
    errors: list[str] = []

    def dups(label: str, ids: list[str]) -> None:
        for dup_id, n in Counter(ids).items():
            if n > 1:
                errors.append(f"{label}: id '{dup_id}' appears {n} times")

    for kind, keys in (
        ("ConceptScheme", [k for k, _ in found.schemes]),
        ("Codelist", [k for k, _ in found.codelists]),
        ("DataStructure", [k for k, _ in found.dsds]),
        ("Dataflow", [k for k, _ in found.dataflows]),
    ):
        dups(f"duplicate {kind}", keys)

    concepts: set[str] = set()
    for key, ids in found.schemes:
        dups(f"ConceptScheme {key}", ids)
        concepts.update(f"{key}.{i}" for i in ids)
    for key, ids in found.codelists:
        dups(f"Codelist {key}", ids)
    for key, ids in found.dsds:
        dups(f"DataStructure {key} component", ids)

    codelists = {key for key, _ in found.codelists}
    errors += [
        f"unresolved concept reference: {shown}"
        for target, shown in found.concept_refs
        if target not in concepts and target not in external
    ]
    errors += [
        f"unresolved codelist reference: {shown}"
        for target, shown in found.codelist_refs
        if target not in codelists and target not in external
    ]
    dsds = {key for key, _ in found.dsds}
    errors += [
        f"Dataflow {key} points at no DSD here"
        for key, target in found.dataflows
        if target not in dsds
    ]
    return errors


def structure_errors(
    root: etree._Element, external: frozenset[str] = frozenset()
) -> list[str]:
    """Return SDMX rule errors that the XML Schema does not catch.

    Checks that IDs are unique within each concept scheme, codelist
    and data structure, that maintainable artefacts are not repeated,
    and that every concept, codelist and Dataflow-to-DSD reference
    resolves inside the message.

    Args:
        root: The parsed SDMX-ML 3.0 message root element.
        external: Keys of reused artefacts defined outside the message;
            references to them count as resolved.

    Returns:
        One string per problem. Empty if none.

    ---

    Retourne les erreurs de règles SDMX que le schéma XML ne détecte
    pas : IDs en double et références non résolues.
    """
    return artefact_errors(_ml30_artefacts(root), external)


def _ml30_artefacts(root: etree._Element) -> Artefacts:
    found = Artefacts()
    for cs in root.iter(f"{{{_STR}}}ConceptScheme"):
        ids = [c.get("id") or "" for c in cs.findall(f"{{{_STR}}}Concept")]
        found.schemes.append((_artefact_key(cs), ids))
    for cl in root.iter(f"{{{_STR}}}Codelist"):
        ids = [c.get("id") or "" for c in cl.findall(f"{{{_STR}}}Code")]
        found.codelists.append((_artefact_key(cl), ids))
    for dsd in root.iter(f"{{{_STR}}}DataStructure"):
        components = dsd.find(f"{{{_STR}}}DataStructureComponents")
        ids = [
            e.get("id") or ""
            for tag in ("Dimension", "TimeDimension", "Attribute", "Measure")
            for e in (
                components.iter(f"{{{_STR}}}{tag}") if components is not None else []
            )
        ]
        found.dsds.append((_artefact_key(dsd), ids))
    for df in root.iter(f"{{{_STR}}}Dataflow"):
        structure = df.find(f"{{{_STR}}}Structure")
        text = (structure.text or "") if structure is not None else ""
        found.dataflows.append((_artefact_key(df), text.strip().removeprefix(_DSD_URN)))
    for ref in root.iter(f"{{{_STR}}}ConceptIdentity"):
        text = (ref.text or "").strip()
        found.concept_refs.append((text.removeprefix(_CONCEPT_URN), ref.text or ""))
    for ref in root.iter(f"{{{_STR}}}Enumeration"):
        text = (ref.text or "").strip()
        found.codelist_refs.append((text.removeprefix(_CODELIST_URN), ref.text or ""))
    return found


def structure_errors_ml21(
    root: etree._Element, external: frozenset[str] = frozenset()
) -> list[str]:
    """Return SDMX rule errors in an SDMX-ML 2.1 message.

    The same rules as :func:`structure_errors`, reading 2.1 ``Ref``
    references.

    ---

    Retourne les erreurs de règles SDMX d'un message SDMX-ML 2.1.
    """
    s21 = "{http://www.sdmx.org/resources/sdmxml/schemas/v2_1/structure}"
    found = Artefacts()

    def ref_key(parent: etree._Element | None, scheme: bool = False) -> str:
        ref = parent.find("Ref") if parent is not None else None
        if ref is None:
            return ""
        if scheme:
            return (
                f"{ref.get('agencyID')}:{ref.get('maintainableParentID')}"
                f"({ref.get('maintainableParentVersion')}).{ref.get('id')}"
            )
        return f"{ref.get('agencyID')}:{ref.get('id')}({ref.get('version')})"

    for cs in root.iter(f"{s21}ConceptScheme"):
        ids = [c.get("id") or "" for c in cs.findall(f"{s21}Concept")]
        found.schemes.append((_artefact_key(cs), ids))
    for cl in root.iter(f"{s21}Codelist"):
        ids = [c.get("id") or "" for c in cl.findall(f"{s21}Code")]
        found.codelists.append((_artefact_key(cl), ids))
    for dsd in root.iter(f"{s21}DataStructure"):
        paths = (
            "DimensionList/Dimension",
            "DimensionList/TimeDimension",
            "AttributeList/Attribute",
            "MeasureList/PrimaryMeasure",
        )
        ids = [
            e.get("id") or ""
            for path in paths
            for e in dsd.iterfind(
                f"{s21}DataStructureComponents/"
                + "/".join(f"{s21}{step}" for step in path.split("/"))
            )
        ]
        found.dsds.append((_artefact_key(dsd), ids))
    for df in root.iter(f"{s21}Dataflow"):
        found.dataflows.append((_artefact_key(df), ref_key(df.find(f"{s21}Structure"))))
    for elem in root.iter(f"{s21}ConceptIdentity"):
        key = ref_key(elem, scheme=True)
        found.concept_refs.append((key, key))
    for elem in root.iter(f"{s21}Enumeration"):
        key = ref_key(elem)
        found.codelist_refs.append((key, key))
    return artefact_errors(found, external)


def json_errors(data: bytes, external: frozenset[str] = frozenset()) -> list[str]:
    """Return schema and SDMX rule errors in an SDMX-JSON 2.0 message.

    Checks the bundled SDMX-JSON 2.0.0 JSON Schema, then the same rules
    as :func:`structure_errors`.

    ---

    Retourne les erreurs de schéma et de règles SDMX d'un message
    SDMX-JSON 2.0.
    """
    try:
        message = json.loads(data)
    except ValueError as exc:
        return [f"not valid JSON: {exc}"]
    problems = _json_schema_problems(message, "sdmx-json-structure-schema.json")
    if problems or not isinstance(message.get("data"), dict):
        return problems

    content = message["data"]
    found = Artefacts()

    def key(item: dict[str, Any]) -> str:
        return f"{item.get('agencyID')}:{item.get('id')}({item.get('version')})"

    for cs in content.get("conceptSchemes", []):
        found.schemes.append(
            (key(cs), [c.get("id", "") for c in cs.get("concepts", [])])
        )
    for cl in content.get("codelists", []):
        found.codelists.append(
            (key(cl), [c.get("id", "") for c in cl.get("codes", [])])
        )
    for dsd in content.get("dataStructures", []):
        parts = dsd.get("dataStructureComponents", {})
        dims = parts.get("dimensionList", {})
        comps = [
            *dims.get("dimensions", []),
            *([dims["timeDimension"]] if "timeDimension" in dims else []),
            *parts.get("attributeList", {}).get("attributes", []),
            *parts.get("measureList", {}).get("measures", []),
        ]
        found.dsds.append((key(dsd), [c.get("id", "") for c in comps]))
        for comp in comps:
            urn = comp.get("conceptIdentity", "")
            found.concept_refs.append((urn.removeprefix(_CONCEPT_URN), urn))
            enum = comp.get("localRepresentation", {}).get("enumeration")
            if enum:
                found.codelist_refs.append((enum.removeprefix(_CODELIST_URN), enum))
    for df in content.get("dataflows", []):
        target = df.get("structure", "").removeprefix(_DSD_URN)
        found.dataflows.append((key(df), target))
    return artefact_errors(found, external)


def report(problems: list[str], what: str = "SDMX validation failed") -> None:
    """Raise one error listing the first problems, if there are any.

    ---

    Lève une erreur listant les premiers problèmes, s'il y en a.
    """
    if problems:
        shown = problems[:_MAX_REPORTED]
        more = len(problems) - len(shown)
        lines = "\n  ".join(shown)
        tail = f"\n  ... and {more} more" if more else ""
        raise Ddi2SdmxError(f"{what}:\n  {lines}{tail}")


def validate_sdmx_bytes(xml_bytes: bytes) -> None:
    """Validate an SDMX-ML 3.0 structure message given as bytes.

    Runs the XML Schema check, the structure rule checks and, if
    ``sdmx1`` is installed, an ``sdmx.read_sdmx()`` round trip.

    Args:
        xml_bytes: UTF-8 encoded SDMX XML bytes.

    Raises:
        Ddi2SdmxError: If the message is not well-formed XML or fails
            any check. The message lists the first problems found.

    Examples:
        >>> from ddi2sdmx import convert
        >>> from ddi2sdmx.transform.validate import validate_sdmx_bytes
        >>> result = convert("LFS.xml", agency_id="IE_CSO")
        >>> validate_sdmx_bytes(result.sdmx_bytes)  # raises if invalid

    ---

    Valide un message de structure SDMX-ML 3.0 fourni en octets.

    Raises:
        Ddi2SdmxError: Si le message n'est pas du XML bien formé ou
            échoue à une vérification.
    """
    try:
        root = parse_message(xml_bytes)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(
            f"SDMX validation failed: not well-formed XML: {exc}"
        ) from exc

    report(schema_errors(root) + structure_errors(root))
    check_with_sdmx1(xml_bytes)


def validate_sdmx(output_path: Path) -> None:
    """Validate an SDMX-ML 3.0 structure file.

    Reads the file and calls :func:`validate_sdmx_bytes`.

    Args:
        output_path: Path to the SDMX XML file to validate.

    Raises:
        Ddi2SdmxError: If the file fails validation.

    ---

    Valide un fichier de structure SDMX-ML 3.0.
    """
    validate_sdmx_bytes(Path(output_path).read_bytes())


def parse_message(xml_bytes: bytes) -> etree._Element:
    """Parse an SDMX-ML message safely (no entities, DTD or network).

    Raises:
        etree.XMLSyntaxError: If the bytes are not well-formed XML.
        Ddi2SdmxError: If the message declares a DOCTYPE. SDMX never
            uses one, and entities are a classic attack.

    ---

    Analyse un message SDMX-ML de façon sûre.
    """
    root = etree.fromstring(xml_bytes, _SAFE_PARSER)
    if root.getroottree().docinfo.doctype:  # type: ignore[union-attr]
        raise Ddi2SdmxError(
            "SDMX validation failed: the message declares a DOCTYPE, "
            "which SDMX messages never use."
        )
    return root


def _artefact_key(elem: etree._Element) -> str:
    """Return ``agency:id(version)`` for a maintainable artefact."""
    return f"{elem.get('agencyID')}:{elem.get('id')}({elem.get('version')})"


def check_with_sdmx1(xml_bytes: bytes) -> None:
    """Load the message with sdmx1 when it is installed."""
    try:
        import sdmx
    except ImportError:
        return
    try:
        sdmx.read_sdmx(io.BytesIO(xml_bytes), format="XML")
    except Exception as exc:
        first_line = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        raise Ddi2SdmxError(f"SDMX validation failed (sdmx1): {first_line}") from exc
