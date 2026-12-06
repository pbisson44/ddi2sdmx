"""Build SDMX 3.0 XML output from parsed DDI-L data.

SDMX (Statistical Data and Metadata eXchange) is a standard for
sharing statistical data and metadata. This module takes the Python
objects produced by the parser layer and writes them out as an SDMX-ML
3.0 structure message holding a Data Structure Definition (DSD).

The work happens in two steps:

1. :func:`plan_structure` decides which variables become dimensions
   or attributes, which codelists are needed, and gives every item a
   valid, unique SDMX ID.
2. :func:`build_sdmx_xml` writes that plan as XML.

---

Construction de la sortie XML SDMX 3.0 à partir des données DDI-L
analysées.

Le travail se fait en deux étapes : :func:`plan_structure` décide du
rôle de chaque variable et attribue des IDs SDMX valides et uniques,
puis :func:`build_sdmx_xml` écrit ce plan en XML.
"""

from __future__ import annotations

import warnings
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import Code, CodeList, Texts, Variable
from ddi2sdmx.parser.text import first_text
from ddi2sdmx.transform.id_utils import UniqueIds, cl_id, code_id, sdmx_id

# Kept importable from here for backwards compatibility.

__all__: list[str] = []  # internal module: nothing here is public API


#: Above this many dimensions chosen automatically, a warning is raised.
MANY_DIMENSIONS = 15


_OBS_VALUE = "OBS_VALUE"
_TIME_PERIOD = "TIME_PERIOD"


@dataclass
class SdmxCodelist:
    """One SDMX codelist to write.

    Attributes:
        id: The SDMX codelist ID.
        source: The DDI-L codelist it was built from.
        codes: ``(sdmx_code_id, code)`` pairs, unique within the list.
        ddi_kind: The kind of DDI item it was made from, for provenance:
            ``"CodeList"``, or ``"NCube"`` for the one-code lists of an
            aggregate table's measure.

    ---

    Une liste de codes SDMX à écrire.
    """

    id: str
    source: CodeList
    codes: list[tuple[str, Code]]
    ddi_kind: str = "CodeList"


@dataclass
class SdmxComponent:
    """One DSD component (dimension or attribute) built from variables.

    Attributes:
        id: The SDMX component ID. Also used as the concept ID.
        role: ``"dimension"``, ``"attribute"`` or, for the variable that
            became ``TIME_PERIOD``, ``"time"``.
        variable: The first DDI-L variable that produced it.
        codelist_id: SDMX ID of its codelist, or ``None`` if uncoded.
        source_ids: DDI-L IDs of every variable merged into it.
        ddi_kind: The kind of DDI item it was made from, for provenance:
            ``"Variable"``, or ``"NCube"`` for an attribute of an aggregate
            table's measure.

    ---

    Une composante de DSD (dimension ou attribut) construite à partir
    de variables.
    """

    id: str
    role: str
    variable: Variable
    codelist_id: str | None
    source_ids: list[str] = field(default_factory=list)
    ddi_kind: str = "Variable"


@dataclass
class StructurePlan:
    """The decided content of an SDMX structure message.

    Attributes:
        components: Dimensions and attributes, in variable order.
        codelists: Codelists referenced by the components.
        time_dimension: Whether a ``TIME_PERIOD`` dimension is added.
        time: The temporal variable that became ``TIME_PERIOD``, if any.
            Without one, ``TIME_PERIOD`` has a generic name.
        measure: The variable that ``OBS_VALUE`` measures (an aggregate
            table's measure), if any. Without one, ``OBS_VALUE`` has a
            generic name.
        reuse_codelists: Codelists to refer to rather than write, as
            ``reuse_codelists`` in :func:`~ddi2sdmx.convert` takes them.
        reuse_concepts: Concepts to refer to rather than write, as
            ``reuse_concepts`` takes them.

    ---

    Le contenu décidé d'un message de structure SDMX.
    """

    components: list[SdmxComponent]
    codelists: list[SdmxCodelist]
    time_dimension: bool = False
    time: SdmxComponent | None = None
    measure: Variable | None = None
    reuse_codelists: dict[str, str] = field(default_factory=dict)
    reuse_concepts: dict[str, str] = field(default_factory=dict)

    @property
    def dimensions(self) -> list[SdmxComponent]:
        """Components with the dimension role."""
        return [c for c in self.components if c.role == "dimension"]

    @property
    def attributes(self) -> list[SdmxComponent]:
        """Components with the attribute role."""
        return [c for c in self.components if c.role == "attribute"]

    @property
    def n_dimensions(self) -> int:
        """Number of dimensions, including ``TIME_PERIOD`` if added."""
        return len(self.dimensions) + (1 if self.time_dimension else 0)

    @property
    def n_attributes(self) -> int:
        """Number of attributes."""
        return len(self.attributes)

    @property
    def n_merged(self) -> int:
        """Variables folded into a component that another variable made."""
        merged = [*self.components, *([self.time] if self.time else [])]
        return sum(len(c.source_ids) - 1 for c in merged)


def plan_structure(
    variables: list[Variable],
    codelists: list[CodeList],
    dimensions: Iterable[str] | None = None,
    time_dimension: bool = False,
) -> StructurePlan:
    """Decide the dimensions, attributes and codelists of the DSD.

    Rules:

    - Only codelists used by a variable are kept. Codelists with the
      same name and the same codes are written once.
    - Variables with the same name, representation and codelist (for
      example the same question asked in several quarters) become one
      component.
    - When ``dimensions`` is ``None``, every coded variable becomes a
      dimension and the rest become attributes. A warning is raised
      above :data:`MANY_DIMENSIONS` dimensions.
    - When ``dimensions`` is given, only the named variables become
      dimensions. Names are matched against the DDI-L variable name
      and the SDMX ID, ignoring case.
    - A temporal variable (DDI-L ``isTemporal``, DDI-Codebook
      ``temporal="Y"``) becomes the ``TIME_PERIOD`` time dimension, named
      after it, unless ``dimensions`` names it. Only one can: other
      temporal variables, under other names, are treated like the rest.
    - Every ID is valid SDMX and unique within its scope. Clashes get
      a ``_2``, ``_3``... suffix.

    Args:
        variables: Variables from the parser.
        codelists: Codelists from the parser.
        dimensions: Variable names to use as dimensions, or ``None``
            to choose automatically.
        time_dimension: Add a ``TIME_PERIOD`` time dimension. A temporal
            variable adds one too.

    Returns:
        A :class:`StructurePlan`.

    Raises:
        Ddi2SdmxError: If a name in ``dimensions`` matches no variable.

    ---

    Décide des dimensions, attributs et listes de codes de la DSD.

    Raises:
        Ddi2SdmxError: Si un nom dans ``dimensions`` ne correspond à
            aucune variable.
    """
    cl_map, sdmx_codelists = _plan_codelists(variables, codelists)

    chosen = list(dimensions) if dimensions is not None else None
    # Names are compared by their SDMX ID, which ignores case, accents and
    # spacing: "employment status" matches the variable "Employment Status".
    wanted = {sdmx_id(n): n.upper() for n in chosen} if chosen is not None else None
    matched: set[str] = set()

    time = _time_component(variables, wanted)
    reserved = [_OBS_VALUE] + ([_TIME_PERIOD] if time_dimension or time else [])
    ids = UniqueIds(reserved)
    by_key: dict[tuple[str, str, str | None], SdmxComponent] = {}
    components: list[SdmxComponent] = []

    for var in variables:
        if time is not None and var.id in time.source_ids:
            continue
        cl_sdmx = cl_map.get(var.codelist_ref) if var.codelist_ref else None
        base = sdmx_id(var.name or var.id)
        rep = "Code" if cl_sdmx else var.representation_type
        key = (base, rep, cl_sdmx)
        if key in by_key:
            by_key[key].source_ids.append(var.id)
            continue

        if wanted is None:
            is_dim = cl_sdmx is not None
        else:
            hit = wanted.get(base)
            is_dim = hit is not None
            if hit is not None:
                matched.add(hit)

        comp = SdmxComponent(
            id=ids.claim(base),
            role="dimension" if is_dim else "attribute",
            variable=var,
            codelist_id=cl_sdmx,
            source_ids=[var.id],
        )
        by_key[key] = comp
        components.append(comp)

    if chosen is not None:
        unknown = [d for d in chosen if d.upper() not in matched]
        if unknown:
            raise Ddi2SdmxError(
                f"Unknown dimension variable(s): {', '.join(unknown)}. "
                "Use the DDI-L variable names."
            )

    # A time variable's codes are not the time periods SDMX expects
    # (ObservationalTimePeriod), so its codelist is left out unless another
    # component uses it. Every other codelist is used.
    used = {c.codelist_id for c in components}
    sdmx_codelists = [cl for cl in sdmx_codelists if cl.id in used]
    plan = StructurePlan(
        components, sdmx_codelists, time_dimension or time is not None, time
    )
    n_dims = len(plan.dimensions)
    if chosen is None and n_dims > MANY_DIMENSIONS:
        warnings.warn(
            f"{n_dims} coded variables became dimensions. A usable DSD "
            "normally has far fewer: choose them with dimensions=[...] "
            "(--dimension on the command line).",
            UserWarning,
            stacklevel=2,
        )
    if plan.n_dimensions == 0:
        warnings.warn(
            "The DSD has no dimensions, so it will not be valid SDMX. "
            "Choose some with dimensions=[...] or add time_dimension=True.",
            UserWarning,
            stacklevel=2,
        )
    return plan


def _time_component(
    variables: list[Variable], wanted: dict[str, str] | None
) -> SdmxComponent | None:
    """The ``TIME_PERIOD`` component made from the first temporal variable.

    Variables of the same name (the same time variable in every wave) are
    merged into it. A temporal variable named in ``wanted`` stays an
    ordinary dimension.
    """
    time: SdmxComponent | None = None
    for var in variables:
        if not var.temporal:
            continue
        base = sdmx_id(var.name or var.id)
        if wanted is not None and base in wanted:
            continue
        if time is None:
            time = SdmxComponent(_TIME_PERIOD, "time", var, None, [var.id])
        elif base == sdmx_id(time.variable.name or time.variable.id):
            time.source_ids.append(var.id)
    return time


def build_sdmx_xml(
    variables: list[Variable],
    codelists: list[CodeList],
    agency_id: str = "AGENCY",
    dsd_id: str = "DSD",
    cs_id: str | None = None,
    artefact_version: str = "1.0.0",
    lang: str | Sequence[str] = "en",
    study_urn: str | None = None,
    dsd_name: str | None = None,
    dimensions: Iterable[str] | None = None,
    time_dimension: bool = False,
    prepared: datetime | None = None,
    message_id: str | None = None,
    plan: StructurePlan | None = None,
    dsd_names: Texts | None = None,
    dataflow: bool = False,
    dataflow_id: str | None = None,
) -> bytes:
    r"""Build an SDMX-ML 3.0 structure message from DDI-L data.

    The output contains:

    - ``Codelist`` elements for the coded variables.
    - A ``ConceptScheme`` with one concept per component.
    - A ``DataStructure`` with the dimensions, attributes and an
      ``OBS_VALUE`` measure.
    - Optionally a ``Dataflow`` that points at the DSD.

    Every Name and Description is written in each language of ``lang``
    that the DDI-L file has text for, in that order. An item with no
    text in any requested language keeps the text it has, tagged with
    its real language: English text is never labelled as French.

    Args:
        variables: List of :class:`~ddi2sdmx.parser.variable.Variable`
            objects from the parser.
        codelists: List of
            :class:`~ddi2sdmx.parser.variable.CodeList` objects.
        agency_id: Short code for the organisation that owns the data.
            Example: ``"IE_CSO"``. Defaults to ``"AGENCY"``.
        dsd_id: ID for the output DSD. Defaults to ``"DSD"``.
        cs_id: ID for the ConceptScheme. Defaults to
            ``"CS_{dsd_id}"``.
        artefact_version: Version string for all SDMX artefacts.
            Defaults to ``"1.0.0"``.
        lang: Language code for labels, or several (``["en", "fr"]``).
            The first is the primary language. Defaults to ``"en"``.
        study_urn: Optional persistent identifier for the source
            study. Embedded as an annotation in the DSD.
        dsd_name: Human-readable name for the DSD. Defaults to
            ``dsd_id`` with underscores replaced by spaces.
        dimensions: Variable names to use as dimensions. See
            :func:`plan_structure`.
        time_dimension: Add a ``TIME_PERIOD`` time dimension.
        prepared: Message preparation time. Defaults to
            ``SOURCE_DATE_EPOCH`` when set, else now (UTC).
        message_id: Message header ID. Defaults to a fingerprint of the
            structures, so the same content always gets the same ID.
        plan: A plan from :func:`plan_structure`. When given,
            ``dimensions`` and ``time_dimension`` are ignored.
        dsd_names: The DSD name in several languages, ``{lang: text}``.
        dataflow: Also write a Dataflow for the DSD.
        dataflow_id: ID of the Dataflow. Defaults to ``"DF_{dsd_id}"``.

    Returns:
        UTF-8 encoded XML bytes of the SDMX structure message.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.frontends import read_document
        >>> from ddi2sdmx.transform.sdmx_builder import build_sdmx_xml
        >>> fmt, doc = read_document(Path("LFS.xml"))
        >>> xml_bytes = build_sdmx_xml(
        ...     doc.variables, doc.codelists, agency_id="MY_ORG", dsd_id="MY_DSD"
        ... )
        >>> xml_bytes.splitlines()[0]
        b"<?xml version='1.0' encoding='UTF-8'?>"

    ---

    Construit un message de structure SDMX-ML 3.0 à partir de données
    DDI-L.

    Args:
        variables: Liste d'objets
            :class:`~ddi2sdmx.parser.variable.Variable`.
        codelists: Liste d'objets
            :class:`~ddi2sdmx.parser.variable.CodeList`.
        agency_id: Code court pour l'organisation propriétaire des
            données. Exemple : ``"IE_CSO"``.
        dsd_id: ID pour la DSD de sortie.
        cs_id: ID pour le ConceptScheme.
        artefact_version: Chaîne de version pour tous les artefacts.
        lang: Code de langue des libellés, ou plusieurs (``["en", "fr"]``).
            Le premier est la langue principale.
        study_urn: Identifiant persistant optionnel pour l'étude source.
        dsd_name: Nom lisible de la DSD.
        dimensions: Noms des variables à utiliser comme dimensions.
        time_dimension: Ajoute une dimension temporelle ``TIME_PERIOD``.
        prepared: Heure de préparation du message (``SOURCE_DATE_EPOCH``
            si défini, sinon maintenant, en UTC).
        message_id: ID d'en-tête du message (par défaut, une empreinte
            des structures : même contenu, même ID).
        plan: Un plan issu de :func:`plan_structure`.
        dsd_names: Le nom de la DSD en plusieurs langues.
        dataflow: Écrit aussi un Dataflow pour la DSD.
        dataflow_id: ID du Dataflow. Par défaut ``"DF_{dsd_id}"``.

    Returns:
        Octets XML UTF-8 du message de structure SDMX.
    """
    from ddi2sdmx.backends import sdmx_ml30
    from ddi2sdmx.backends.structure import resolve_structure

    if plan is None:
        plan = plan_structure(variables, codelists, dimensions, time_dimension)
    message = resolve_structure(
        plan,
        agency_id=agency_id,
        dsd_id=dsd_id,
        cs_id=cs_id,
        artefact_version=artefact_version,
        lang=lang,
        study_urn=study_urn,
        dsd_name=dsd_name,
        dsd_names=dsd_names,
        dataflow=dataflow,
        dataflow_id=dataflow_id,
        prepared=prepared,
        message_id=message_id,
    )
    return sdmx_ml30.render(message)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _plan_codelists(
    variables: list[Variable],
    codelists: list[CodeList],
) -> tuple[dict[str, str], list[SdmxCodelist]]:
    """Pick the codelists variables use and give them unique SDMX IDs.

    Returns a map from DDI-L codelist ID to SDMX codelist ID, and the
    codelists to write. Identical codelists (same name, same codes)
    share one SDMX codelist.
    """
    by_ddi_id = {cl.id: cl for cl in codelists}
    used: dict[str, None] = {}
    for v in variables:
        if v.codelist_ref and v.codelist_ref in by_ddi_id:
            used[v.codelist_ref] = None

    ids = UniqueIds()
    by_fingerprint: dict[tuple[object, ...], str] = {}
    cl_map: dict[str, str] = {}
    out: list[SdmxCodelist] = []

    for ddi_id in used:
        cl = by_ddi_id[ddi_id]
        code_ids = UniqueIds()
        # A code's ID is its value: the key value that appears in the data
        # (DDI-L ``r:Value``, DDI-Codebook ``catValu``). The Category gives
        # its name, not its ID (UNECE, 2026, section 4.2).
        codes = [(code_ids.claim(code_id(c.value)), c) for c in cl.codes]
        # IDs must not change with the output language: use the first
        # label in the file, not the one picked for the chosen language.
        base = cl_id(first_text(cl.labels) or cl.label or cl.id)
        fingerprint = (
            base,
            tuple((cid, c.label, tuple(c.labels.items())) for cid, c in codes),
        )
        if fingerprint in by_fingerprint:
            cl_map[ddi_id] = by_fingerprint[fingerprint]
            continue
        sdmx_cl_id = ids.claim(base)
        by_fingerprint[fingerprint] = sdmx_cl_id
        cl_map[ddi_id] = sdmx_cl_id
        out.append(SdmxCodelist(sdmx_cl_id, cl, codes))

    return cl_map, out
