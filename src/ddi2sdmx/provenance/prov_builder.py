"""Build a PROV-O provenance RDF graph from DDI-L conversion results.

PROV-O is a W3C standard for recording where data came from. This
module creates an RDF graph that says "the SDMX DSD was generated
from these DDI-L files, which contained these variables and codelists."
The graph can be saved as Turtle (``.ttl``) or JSON-LD (``.jsonld``).

Given the structure plan and message (as :func:`ddi2sdmx.convert` does),
the graph goes down to each element: every SDMX codelist, code,
concept, dimension and attribute is an entity named by its SDMX URN,
``prov:wasDerivedFrom`` the DDI item it came from, which records its
DDI URN, file and line. The conversion activity records the tool
version, the settings and the SHA-256 and BLAKE3 hashes of the inputs,
so the output can be traced, and re-derived, element by element.

---

Construction d'un graphe RDF de provenance PROV-O à partir des
résultats de conversion DDI-L.

PROV-O est une norme W3C pour enregistrer l'origine des données. Ce
module crée un graphe RDF qui indique « la DSD SDMX a été générée à
partir de ces fichiers DDI-L, qui contenaient ces variables et listes
de codes. »
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from blake3 import blake3
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

from ddi2sdmx.backends.structure import OBS_VALUE, Ref
from ddi2sdmx.model import Code, CodeList, Variable
from ddi2sdmx.reproducible import prepared_time

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence

    from ddi2sdmx.backends.structure import StructureMessage
    from ddi2sdmx.lineage import Lineage
    from ddi2sdmx.transform.sdmx_builder import StructurePlan

__all__ = [
    "DDI2SDMX",
    "PROV",
    "build_provenance",
    "record_lineage",
    "serialize",
]

PROV = Namespace("http://www.w3.org/ns/prov#")
DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")


def build_provenance(
    variables: list[Variable],
    codelists: list[CodeList],
    agency_id: str = "AGENCY",
    base_uri: str = "https://ddi2sdmx.example.org/prov#",
    source_paths: list[Path] | None = None,
    generated: datetime | None = None,
    plan: StructurePlan | None = None,
    structure: StructureMessage | None = None,
    settings: dict[str, Any] | None = None,
    questionnaire_ids: Collection[str] = (),
) -> Graph:
    """Build a PROV-O RDF graph recording the DDI-L to SDMX conversion.

    Creates an RDF graph with triples that say:
    - Each source DDI-L file is a ``prov:Entity`` with its file name
      and SHA-256 checksum.
    - The SDMX output is a ``prov:Entity`` that
      ``prov:wasDerivedFrom`` the source files.
    - Each variable and codelist is a ``prov:Entity`` that links
      back to the file it was read from (the first source).
    - The output entity ``prov:wasGeneratedBy`` the conversion
      ``prov:Activity``.

    Args:
        variables: List of
            :class:`~ddi2sdmx.parser.variable.Variable` objects.
        codelists: List of
            :class:`~ddi2sdmx.parser.variable.CodeList` objects.
        agency_id: Short code for the organisation that owns the data.
        base_uri: Base URI for all provenance nodes. Defaults to
            ``"https://ddi2sdmx.example.org/prov#"``.
        source_paths: List of source DDI-L file paths. Each path
            becomes a ``prov:Entity`` in the graph.
        generated: Time of the conversion. Defaults to
            ``SOURCE_DATE_EPOCH`` when set, else now (UTC).
        plan: The structure plan. With ``structure``, adds one entity
            per SDMX element, linked to its DDI source.
        structure: The structure message that was written.
        settings: The conversion settings, recorded on the activity.
        questionnaire_ids: IDs of the questions read from the second
            source file (the questionnaire); other questions come from
            the first.

    Returns:
        An :class:`rdflib.Graph` with the provenance triples.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.frontends import read_document
        >>> from ddi2sdmx.provenance.prov_builder import build_provenance
        >>> fmt, doc = read_document(Path("LFS.xml"))
        >>> graph = build_provenance(
        ...     doc.variables, doc.codelists, source_paths=[Path("LFS.xml")]
        ... )
        >>> len(graph)  # the number of triples
        49

    ---

    Construit un graphe RDF PROV-O enregistrant la conversion DDI-L
    vers SDMX.

    Args:
        variables: Liste d'objets Variable.
        codelists: Liste d'objets CodeList.
        agency_id: Code court pour l'organisation propriétaire.
        base_uri: URI de base pour tous les nœuds de provenance.
        source_paths: Liste des chemins des fichiers DDI-L sources.
        generated: Heure de la conversion (``SOURCE_DATE_EPOCH`` si
            défini, sinon maintenant, en UTC).
        plan: Le plan de structure ; avec ``structure``, ajoute une
            entité par élément SDMX, liée à sa source DDI.
        structure: Le message de structure écrit.
        settings: Les paramètres de la conversion.
        questionnaire_ids: IDs des questions lues dans le second fichier
            source (le questionnaire) ; les autres viennent du premier.

    Returns:
        Un :class:`rdflib.Graph` avec les triplets de provenance.
    """
    g = Graph()
    g.bind("prov", PROV)
    g.bind("ddi2sdmx", DDI2SDMX)

    ns = Namespace(base_uri)
    when = prepared_time(generated).isoformat().replace("+00:00", "Z")
    now = Literal(when, datatype=XSD.dateTime)

    # The conversion activity
    activity = ns["conversion_activity"]
    g.add((activity, RDF.type, PROV.Activity))
    g.add((activity, PROV.startedAtTime, now))
    g.add((activity, PROV.endedAtTime, now))
    agent = ns[_local("agent", agency_id)]
    g.add((agent, RDF.type, PROV.Agent))
    g.add((agent, RDF.type, PROV.Organization))
    g.add((activity, PROV.wasAssociatedWith, agent))

    # Source file entities
    source_entities: list[URIRef] = []
    paths = list(source_paths or [])
    for src_path, local in zip(paths, _source_locals(paths), strict=True):
        src_uri = ns[local]
        g.add((src_uri, RDF.type, PROV.Entity))
        # The file name and a checksum identify the source without
        # recording where it sat on the converting machine.
        g.add((src_uri, PROV.value, Literal(src_path.name)))
        if src_path.is_file():
            content = src_path.read_bytes()
            g.add(
                (src_uri, DDI2SDMX.sha256, Literal(hashlib.sha256(content).hexdigest()))
            )
            g.add((src_uri, DDI2SDMX.blake3, Literal(blake3(content).hexdigest())))
        source_entities.append(src_uri)

    # SDMX output entity
    output_entity = ns["sdmx_output"]
    g.add((output_entity, RDF.type, PROV.Entity))
    g.add((output_entity, PROV.wasGeneratedBy, activity))
    for src in source_entities:
        g.add((output_entity, PROV.wasDerivedFrom, src))

    # Variable and codelist entities, read from the first source (a
    # questionnaire, if any, only adds question text).
    read_from = source_entities[:1]
    for var in variables:
        var_uri = ns[_local("variable", var.id)]
        g.add((var_uri, RDF.type, PROV.Entity))
        g.add((var_uri, PROV.value, Literal(var.label or var.id)))
        g.add((var_uri, PROV.wasGeneratedBy, activity))
        for src in read_from:
            g.add((var_uri, PROV.wasDerivedFrom, src))

    for cl in codelists:
        cl_uri = ns[_local("codelist", cl.id)]
        g.add((cl_uri, RDF.type, PROV.Entity))
        g.add((cl_uri, PROV.value, Literal(cl.label or cl.id)))
        g.add((cl_uri, PROV.wasGeneratedBy, activity))
        for src in read_from:
            g.add((cl_uri, PROV.wasDerivedFrom, src))

    if plan is not None and structure is not None:
        by_id = {v.id: v for v in variables}
        files = [
            _File(entity, _ranges(path))
            for entity, path in zip(source_entities, paths, strict=True)
        ]
        out = _Elements(
            g, ns, activity, output_entity, files, frozenset(questionnaire_ids)
        )
        _add_elements(out, plan, structure, by_id)
    if settings is not None:
        from ddi2sdmx._version import __version__

        tool = ns["software_ddi2sdmx"]
        g.add((tool, RDF.type, PROV.SoftwareAgent))
        g.add((tool, PROV.value, Literal(f"ddi2sdmx {__version__}")))
        g.add((activity, PROV.wasAssociatedWith, tool))
        g.add((activity, DDI2SDMX.toolVersion, Literal(__version__)))
        g.add(
            (
                activity,
                DDI2SDMX.settings,
                Literal(json.dumps(settings, sort_keys=True, default=str)),
            )
        )
    return g


def record_lineage(graph: Graph, lineage: Lineage) -> None:
    """Name the lineage root (:mod:`ddi2sdmx.lineage`) on the conversion activity.

    The root is the Merkle hash of the inputs, settings, artefacts and output
    bytes.

    ---

    Note la racine de la lignée sur l'activité de conversion.
    """
    for activity in list(graph.subjects(RDF.type, PROV.Activity)):
        graph.add((activity, DDI2SDMX.lineageRoot, Literal(lineage.root)))


def serialize(graph: Graph, path: Path) -> str:
    """Serialise ``graph`` for ``path``, in a stable order.

    JSON-LD for ``.jsonld`` or ``.json``, else Turtle.

    ---

    Sérialise ``graph`` selon l'extension de ``path`` : JSON-LD pour
    ``.jsonld`` ou ``.json``, sinon Turtle, dans un ordre stable.
    """
    if path.suffix.lower() in (".jsonld", ".json"):
        nodes = json.loads(graph.serialize(format="json-ld"))
        nodes = nodes.get("@graph", nodes) if isinstance(nodes, dict) else nodes
        for node in nodes:
            for key, values in node.items():
                if isinstance(values, list):
                    node[key] = sorted(
                        values, key=lambda v: json.dumps(v, sort_keys=True)
                    )
        nodes.sort(key=lambda node: str(node.get("@id", "")))
        return json.dumps(nodes, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return str(graph.serialize(format="turtle"))


def _ranges(path: Path) -> dict[str, tuple[int, int]]:
    """The byte ranges of ``path``'s items, or none if it is not a file."""
    from ddi2sdmx.provenance.ranges import element_ranges

    return element_ranges(path) if path.is_file() else {}


def _add_elements(
    out: _Elements,
    plan: StructurePlan,
    msg: StructureMessage,
    variables: dict[str, Variable],
) -> None:
    """One entity per SDMX element, derived from its DDI source item.

    A DDI item found in its file's ranges (by the ID in its URN, else its
    own ID) also gets the byte range of its element in the file. A concept
    whose description is a question's text also derives from that
    QuestionItem.
    """
    first = out.files[0] if out.files else None
    file_only = [first.entity] if first is not None else []

    def ref(artefact: str, item: str | None = None) -> Ref:
        return Ref(msg.agency, artefact, msg.version, item)

    for cl in plan.codelists:
        # A reused codelist is named by its reference, not a local URN.
        target = msg.codelist_target(cl.id)
        whole = [out.ddi_item(cl.ddi_kind, cl.source, cl.source.id)]
        out.sdmx_item(target.urn("Codelist"), "Codelist", whole)
        for code_id, code in cl.codes:
            # The one code of an nCube's attribute comes from the nCube.
            from_ddi = (
                [out.ddi_item("Code", code, f"{cl.source.id}/{code.value}")]
                if cl.ddi_kind == "CodeList"
                else whole
            )
            out.sdmx_item(
                Ref(target.agency, target.id, target.version, code_id).urn("Code"),
                "Code",
                from_ddi,
            )

    if msg.concepts:  # none is written when every concept is reused
        out.sdmx_item(
            ref(msg.scheme_id).urn("ConceptScheme"), "ConceptScheme", file_only
        )
    dsd_urn = ref(msg.dsd_id).urn("DataStructure")
    out.sdmx_item(dsd_urn, "DataStructure", file_only)
    if msg.dataflow_id:
        out.sdmx_item(
            ref(msg.dataflow_id).urn("Dataflow"), "Dataflow", [URIRef(dsd_urn)]
        )

    kinds = {"dimension": "Dimension", "time": "TimeDimension"}
    for comp in [*plan.components, *([plan.time] if plan.time else [])]:
        merged = [variables.get(var_id) for var_id in comp.source_ids]
        sources_of = [v for v in merged if v is not None] or [comp.variable]
        derived = [out.ddi_item(comp.ddi_kind, v, v.id) for v in sources_of]
        asked = [
            out.question_item(v.question_ref)
            for v in sources_of
            if v.question_ref and (v.question_text or v.question_texts)
        ]
        out.sdmx_item(
            msg.concept_target(comp.id).urn("Concept"), "Concept", derived + asked
        )
        kind = kinds.get(comp.role, "DataAttribute")
        out.sdmx_item(ref(msg.dsd_id, comp.id).urn(kind), kind, derived)
    if plan.measure is not None:  # OBS_VALUE of an aggregate table
        out.sdmx_item(
            msg.concept_target(OBS_VALUE).urn("Concept"),
            "Concept",
            [out.ddi_item("Variable", plan.measure, plan.measure.id)],
        )


@dataclass(frozen=True, slots=True)
class _File:
    """A source file's entity and the byte ranges of its items."""

    entity: URIRef
    ranges: dict[str, tuple[int, int]]


@dataclass
class _Elements:
    """Writes element entities into ``g`` for one conversion.

    ``files`` are the source files in order: the DDI file, then the
    questionnaire if any. ``asked`` holds the IDs of the questions read
    from the questionnaire.
    """

    g: Graph
    ns: Namespace
    activity: URIRef
    output: URIRef
    files: list[_File]
    asked: frozenset[str] = frozenset()

    def ddi_item(
        self, kind: str, item: Variable | CodeList | Code, item_id: str
    ) -> URIRef:
        """The entity of a DDI item, with its file, line and byte range."""
        node = (
            URIRef(iri(item.urn))
            if item.urn
            else self.ns[_local(f"ddi_{kind}", item_id)]
        )
        key = item.urn.split(":")[3] if item.urn.count(":") >= 4 else item_id
        self._describe(node, kind, item_id, self.files[:1], key)
        if item.line:
            self.g.add((node, DDI2SDMX.line, Literal(item.line)))
        return node

    def question_item(self, question_id: str) -> URIRef:
        """The entity of a QuestionItem, in the file it was read from."""
        node = self.ns[_local("ddi_QuestionItem", question_id)]
        in_questionnaire = question_id in self.asked and len(self.files) > 1
        where = self.files[1:2] if in_questionnaire else self.files[:1]
        self._describe(node, "QuestionItem", question_id, where, question_id)
        return node

    def _describe(
        self, node: URIRef, kind: str, item_id: str, where: list[_File], key: str
    ) -> None:
        g = self.g
        g.add((node, RDF.type, PROV.Entity))
        g.add((node, DDI2SDMX.ddiType, Literal(kind)))
        g.add((node, DDI2SDMX.ddiId, Literal(item_id)))
        for file in where:
            g.add((node, DDI2SDMX.inFile, file.entity))
            if key in file.ranges:
                start, end = file.ranges[key]
                g.add((node, DDI2SDMX.byteStart, Literal(start)))
                g.add((node, DDI2SDMX.byteEnd, Literal(end)))

    def sdmx_item(self, urn: str, kind: str, derived: list[URIRef]) -> URIRef:
        """The entity of an SDMX element, derived from ``derived``."""
        node = URIRef(urn)
        self.g.add((node, RDF.type, PROV.Entity))
        self.g.add((node, DDI2SDMX.sdmxType, Literal(kind)))
        self.g.add((node, PROV.wasGeneratedBy, self.activity))
        self.g.add((self.output, PROV.hadMember, node))
        for d in derived:
            self.g.add((node, PROV.wasDerivedFrom, d))
        return node


#: Characters an IRI cannot hold (RFC 3987), as Turtle writers refuse them.
_NOT_IN_IRI = frozenset('<>"{}|\\^`') | {chr(c) for c in range(0x21)}


def iri(text: str) -> str:
    """``text`` with the characters an IRI cannot hold percent-encoded.

    A DDI URN is built from IDs in the file, which may hold any character.
    """
    return "".join(quote(c, safe="") if c in _NOT_IN_IRI else c for c in text)


def _source_locals(paths: Sequence[Path]) -> list[str]:
    """Local names for source files: ``source_{stem}``, made unique.

    Two inputs with the same stem (``a/LFS.xml`` and ``b/LFS.xml``, or
    ``LFS.xml`` and ``LFS.ttl``) would otherwise merge into one entity, so
    the second gets ``_2``, the third ``_3``, and so on.
    """
    names: list[str] = []
    for path in paths:
        base = name = _local("source", path.stem)
        n = 1
        while name in names:
            n += 1
            name = f"{base}_{n}"
        names.append(name)
    return names


def _local(kind: str, value: str) -> str:
    """Return ``kind_value`` with ``value`` percent-encoded for use in a URI."""
    return f"{kind}_{quote(value, safe='')}"
