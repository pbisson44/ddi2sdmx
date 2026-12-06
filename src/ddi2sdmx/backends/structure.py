"""The SDMX structure message, decided once and written in any format.

:func:`resolve_structure` turns a
:class:`~ddi2sdmx.transform.sdmx_builder.StructurePlan` into a
:class:`StructureMessage`: every ID, URN, name and description is
settled here, with the language rules applied. The writers in
:mod:`ddi2sdmx.backends` only lay this message out as SDMX-ML 3.0,
SDMX-ML 2.1 or SDMX-JSON 2.0, so the three formats always carry the same
content.

Language rules: every Name and Description is written in each requested
language that the source has a text for, in the requested order. An
item with no text in any requested language keeps the text it has,
tagged with its real language. English is never labelled as French.

---

Le message de structure SDMX, décidé une fois et écrit dans n'importe
quel format. Tous les IDs, URN, noms et descriptions sont fixés ici.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from typing import TYPE_CHECKING

from ddi2sdmx import _json
from ddi2sdmx.model import Texts, Variable
from ddi2sdmx.parser.text import match_language
from ddi2sdmx.reproducible import content_id, prepared_time
from ddi2sdmx.transform import id_utils

if TYPE_CHECKING:
    from ddi2sdmx.transform.sdmx_builder import SdmxComponent, StructurePlan

__all__ = [
    "OBS_VALUE",
    "TIME_PERIOD",
    "URN_CLASSES",
    "Code",
    "Codelist",
    "Component",
    "Concept",
    "Localised",
    "Ref",
    "StructureMessage",
    "localise",
    "resolve_structure",
    "urn_prefix",
]

#: ``(language, text)`` pairs in output order; never empty for a Name.
Localised = tuple[tuple[str, str], ...]

OBS_VALUE = "OBS_VALUE"
TIME_PERIOD = "TIME_PERIOD"

#: SDMX text type for each DDI representation type.
_TEXT_TYPES = {"Numeric": "Decimal", "DateTime": "DateTime", "Text": "String"}

#: Names ddi2sdmx writes itself, by language. Other languages get the
#: English text when they are the primary language, and nothing otherwise.
_FIXED_NAMES: dict[str, dict[str, str]] = {
    "concepts": {"en": "Concepts for {id}", "fr": "Concepts pour {id}"},
    "time": {"en": "Time period", "fr": "Période"},
    "obs": {"en": "Observation value", "fr": "Valeur de l'observation"},
    "dataflow": {"en": "Dataflow for {id}", "fr": "Flux de données pour {id}"},
}


#: Package and class of each SDMX artefact or item kind, as URNs name them.
URN_CLASSES = {
    "Codelist": "codelist.Codelist",
    "Code": "codelist.Code",
    "ConceptScheme": "conceptscheme.ConceptScheme",
    "Concept": "conceptscheme.Concept",
    "DataStructure": "datastructure.DataStructure",
    "Dataflow": "datastructure.Dataflow",
    "Dimension": "datastructure.Dimension",
    "TimeDimension": "datastructure.TimeDimension",
    "DataAttribute": "datastructure.DataAttribute",
    "MetadataStructure": "metadatastructure.MetadataStructure",
    "Metadataflow": "metadatastructure.Metadataflow",
}

#: Kinds that name one item of an artefact: their URNs end in ``.ITEM``.
_ITEM_KINDS = frozenset(
    {"Code", "Concept", "Dimension", "TimeDimension", "DataAttribute"}
)

_URN_BASE = "urn:sdmx:org.sdmx.infomodel."
_KIND_BY_CLASS = {cls: kind for kind, cls in URN_CLASSES.items()}


def urn_prefix(kind: str) -> str:
    """The start of every URN of ``kind``, up to and including ``=``."""
    return f"{_URN_BASE}{URN_CLASSES[kind]}="


@dataclass(frozen=True, slots=True)
class Ref:
    """An artefact defined elsewhere (a registry, the SDMX COG), or one item of it.

    For example ``SDMX:CL_FREQ(1.0)`` or
    ``SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ``.

    ---

    Un artefact défini ailleurs (registre, COG SDMX), ou un de ses éléments.
    """

    agency: str
    id: str
    version: str
    item: str | None = None

    @property
    def key(self) -> str:
        """``agency:id(version)``, with ``.item`` for an item."""
        base = f"{self.agency}:{self.id}({self.version})"
        return f"{base}.{self.item}" if self.item else base

    def __str__(self) -> str:
        """The reference as written in a config file: ``AGENCY:ID(VERSION)``."""
        return self.key

    def urn(self, kind: str) -> str:
        """The SDMX URN of this reference as a ``kind``.

        ``kind`` is a key of :data:`URN_CLASSES`:
        ``Ref("SDMX", "CL_FREQ", "1.0").urn("Codelist")`` is
        ``urn:sdmx:org.sdmx.infomodel.codelist.Codelist=SDMX:CL_FREQ(1.0)``.

        Raises:
            ValueError: If an item kind (``Code``, ``Concept``,
                ``Dimension``, ``DataAttribute``) has no item, or an
                artefact kind has one.
        """
        if (kind in _ITEM_KINDS) != (self.item is not None):
            raise ValueError(
                f"A {kind} URN {'needs' if self.item is None else 'takes no'} item."
            )
        return urn_prefix(kind) + self.key

    @classmethod
    def from_urn(cls, urn: str) -> tuple[str, Ref]:
        """Read a URN back: its kind and reference.

        Raises:
            ValueError: If ``urn`` is not an SDMX URN of a known kind.
        """
        found = re.fullmatch(
            r"urn:sdmx:org\.sdmx\.infomodel\.(\w+\.\w+)="
            r"([^:]+):([^(]+)\(([^)]+)\)(?:\.(.+))?",
            urn.strip(),
        )
        if found is None or found[1] not in _KIND_BY_CLASS:
            raise ValueError(f"{urn!r} is not an SDMX URN ddi2sdmx knows.")
        kind = _KIND_BY_CLASS[found[1]]
        ref = cls(found[2], found[3], found[4], found[5])
        ref.urn(kind)  # an item where the kind needs one, and only there
        return kind, ref


@dataclass(frozen=True, slots=True)
class Code:
    """One code: ID, names, and the ID of its parent code if any."""

    id: str
    names: Localised
    parent: str | None = None


@dataclass(frozen=True, slots=True)
class Codelist:
    """One codelist and its codes."""

    id: str
    names: Localised
    codes: tuple[Code, ...]


@dataclass(frozen=True, slots=True)
class Concept:
    """One concept of the concept scheme."""

    id: str
    names: Localised
    descriptions: Localised = ()


@dataclass(frozen=True, slots=True)
class Component:
    """A dimension or attribute.

    Attributes:
        id: Component ID, also the ID of its concept.
        codelist: ID of its codelist, or ``None`` when uncoded.
        text_type: SDMX text type when uncoded, e.g. ``"Decimal"``.
    """

    id: str
    codelist: str | None
    text_type: str | None


@dataclass(frozen=True, slots=True)
class StructureMessage:
    """Everything a structure message says, in no particular format.

    Attributes:
        message_id: Header ID; by default a fingerprint of the content.
        prepared: Header preparation time.
        sender: Sender ID.
        languages: Requested languages, primary first.
        agency: Agency of every artefact.
        version: Version of every artefact.
        codelists: Codelists, in the order first used.
        scheme_id: ID of the concept scheme.
        scheme_names: Names of the concept scheme.
        concepts: Concepts, components first, then ``TIME_PERIOD`` (if
            any) and ``OBS_VALUE``, named after the measure of an aggregate
            table when there is one.
        dsd_id: ID of the data structure.
        dsd_names: Names of the data structure.
        study_urn: Persistent ID of the source study, or ``None``.
        dimensions: Dimensions, in key order (without the time one).
        time_dimension: Whether a ``TIME_PERIOD`` dimension is added.
        attributes: Attributes, attached to the observation.
        dataflow_id: ID of the Dataflow, or ``None`` for no Dataflow.
        dataflow_names: Names of the Dataflow.
        concept_refs: Components whose concept is reused from elsewhere:
            component ID and the concept's :class:`Ref`. Such concepts are
            not in ``concepts``.
        codelist_refs: Codelists reused from elsewhere: the local codelist
            ID the components name, and the codelist's :class:`Ref`. Such
            codelists are not in ``codelists``.
    """

    message_id: str
    prepared: datetime
    sender: str
    languages: tuple[str, ...]
    agency: str
    version: str
    codelists: tuple[Codelist, ...]
    scheme_id: str
    scheme_names: Localised
    concepts: tuple[Concept, ...]
    dsd_id: str
    dsd_names: Localised
    study_urn: str | None
    dimensions: tuple[Component, ...]
    time_dimension: bool
    attributes: tuple[Component, ...]
    dataflow_id: str | None
    dataflow_names: Localised
    concept_refs: tuple[tuple[str, Ref], ...] = ()
    codelist_refs: tuple[tuple[str, Ref], ...] = ()

    def codelist_target(self, codelist_id: str) -> Ref:
        """Where the codelist a component names is: here, or reused."""
        for local, ref in self.codelist_refs:
            if local == codelist_id:
                return ref
        return Ref(self.agency, codelist_id, self.version)

    def concept_target(self, concept_id: str) -> Ref:
        """Where a component's concept is: here, or reused."""
        for local, ref in self.concept_refs:
            if local == concept_id:
                return ref
        return Ref(self.agency, self.scheme_id, self.version, concept_id)

    def codelist_urn(self, codelist_id: str) -> str:
        """URN of the codelist a component names."""
        return self.codelist_target(codelist_id).urn("Codelist")

    def concept_urn(self, concept_id: str) -> str:
        """URN of a component's concept."""
        return self.concept_target(concept_id).urn("Concept")

    def external(self) -> frozenset[str]:
        """Keys of the reused artefacts, which this message only refers to."""
        return frozenset(
            ref.key for _, ref in (*self.concept_refs, *self.codelist_refs)
        )

    def dsd_urn(self) -> str:
        """URN of the message's data structure."""
        return Ref(self.agency, self.dsd_id, self.version).urn("DataStructure")


def localise(langs: Sequence[str], texts: Texts, fallback: str) -> Localised:
    """Pick the texts to write for each requested language.

    A language gets a text only when ``texts`` has a real translation
    for it. If none of the requested languages has one, the result
    still holds one text (SDMX requires a name): the first in ``texts``
    under its own language, or ``fallback`` under the first requested
    language. Empty only when there is no text and no fallback.

    ---

    Choisit les textes à écrire pour chaque langue demandée, sans
    jamais étiqueter un texte avec une autre langue que la sienne.
    """
    found = [(lang, match_language(texts, lang)) for lang in langs]
    pairs = tuple((lang, text) for lang, text in found if text)
    if pairs:
        return pairs
    if texts:
        own_lang, text = next(iter(texts.items()))
        return ((own_lang or langs[0], text),)
    return ((langs[0], fallback),) if fallback else ()


def resolve_structure(
    plan: StructurePlan,
    agency_id: str = "AGENCY",
    dsd_id: str = "DSD",
    cs_id: str | None = None,
    artefact_version: str = "1.0.0",
    lang: str | Sequence[str] = "en",
    study_urn: str | None = None,
    dsd_name: str | None = None,
    dsd_names: Texts | None = None,
    dataflow: bool = False,
    dataflow_id: str | None = None,
    prepared: datetime | None = None,
    message_id: str | None = None,
) -> StructureMessage:
    """Settle every ID, URN and text of the message for ``plan``.

    The arguments are those of
    :func:`~ddi2sdmx.transform.sdmx_builder.build_sdmx_xml`.

    ---

    Fixe chaque ID, URN et texte du message pour ``plan``.
    """
    langs = tuple([lang] if isinstance(lang, str) else list(lang) or ["en"])
    agency = id_utils.agency_id(agency_id)
    dsd = id_utils.ncname_id(dsd_id, upper=False)
    scheme = id_utils.ncname_id(cs_id or f"CS_{dsd}", upper=False)

    def fixed(key: str, **fmt: str) -> Localised:
        texts = {k: v.format(**fmt) for k, v in _FIXED_NAMES[key].items()}
        return localise(langs, texts, texts["en"])

    codelists = []
    for cl in plan.codelists:
        id_by_value: dict[str, str] = {}
        for sdmx_code, code in cl.codes:
            id_by_value.setdefault(code.value, sdmx_code)
        codes = []
        for sdmx_code, code in cl.codes:
            parent = id_by_value.get(code.parent) if code.parent else None
            codes.append(
                Code(
                    sdmx_code,
                    localise(langs, code.labels, code.label or code.value),
                    parent if parent != sdmx_code else None,
                )
            )
        codelists.append(
            Codelist(
                cl.id,
                localise(langs, cl.source.labels, cl.source.label or cl.source.id),
                tuple(codes),
            )
        )

    concepts = [_concept(comp, langs) for comp in plan.components]
    if plan.time is not None:
        concepts.append(_concept(plan.time, langs))
    elif plan.time_dimension:
        concepts.append(Concept(TIME_PERIOD, fixed("time")))
    if plan.measure is not None:  # an aggregate table names what it measures
        concepts.append(_variable_concept(OBS_VALUE, plan.measure, langs))
    else:
        concepts.append(Concept(OBS_VALUE, fixed("obs")))

    dsd_fallback = dsd_name or dsd.replace("_", " ")
    dsd_localised = localise(langs, dsd_names or {}, dsd_fallback)
    named = bool(dsd_names) or bool(dsd_name)
    df_id = (
        id_utils.ncname_id(dataflow_id or f"DF_{dsd}", upper=False)
        if dataflow
        else None
    )

    body = StructureMessage(
        message_id="",
        prepared=prepared_time(prepared),
        sender=id_utils.sender_id(agency_id),
        languages=langs,
        agency=agency,
        version=artefact_version,
        codelists=tuple(codelists),
        scheme_id=scheme,
        scheme_names=fixed("concepts", id=dsd),
        concepts=tuple(concepts),
        dsd_id=dsd,
        dsd_names=dsd_localised,
        study_urn=study_urn,
        dimensions=tuple(_component(c) for c in plan.dimensions),
        time_dimension=plan.time_dimension,
        attributes=tuple(_component(c) for c in plan.attributes),
        dataflow_id=df_id,
        dataflow_names=(
            (dsd_localised if named else fixed("dataflow", id=dsd)) if df_id else ()
        ),
    )
    if message_id is None:
        message_id = content_id(fingerprint_source(body))
    return replace(body, message_id=message_id)


def _concept(comp: SdmxComponent, langs: Sequence[str]) -> Concept:
    return _variable_concept(comp.id, comp.variable, langs)


def _variable_concept(concept_id: str, var: Variable, langs: Sequence[str]) -> Concept:
    names = localise(langs, var.labels, var.label or var.name or var.id)
    # Question text says best what a survey variable measures.
    if var.question_text or var.question_texts:
        desc_texts, desc = var.question_texts, var.question_text or ""
    else:
        desc_texts, desc = var.concept_descriptions, var.concept_description or ""
    return Concept(concept_id, names, localise(langs, desc_texts, desc))


def _component(comp: SdmxComponent) -> Component:
    if comp.codelist_id:
        return Component(comp.id, comp.codelist_id, None)
    text_type = _TEXT_TYPES.get(comp.variable.representation_type, "String")
    return Component(comp.id, None, text_type)


def fingerprint_source(body: StructureMessage) -> bytes:
    """The content that the default message ID fingerprints.

    Everything but the header: the same structures give the same ID in
    every format.
    """
    data = asdict(body)
    for key in ("message_id", "prepared", "sender"):
        del data[key]
    return _json.dumps(data, sort_keys=True)
