"""The shared model: what every front end reads and every step uses.

A front end (DDI-L, DDI-Codebook) turns a file into a
:class:`DdiDocument`; the steps in :mod:`ddi2sdmx.passes` and
:func:`~ddi2sdmx.transform.sdmx_builder.plan_structure` work on these
objects only, so they do not depend on the input format. The classes are
also importable from the parser modules where they used to live.

---

Le modèle commun : ce que chaque lecteur produit et ce que chaque étape
utilise, quel que soit le format d'entrée.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "Code",
    "CodeList",
    "Concept",
    "DataRelationship",
    "DdiDocument",
    "NCube",
    "PhysicalInstance",
    "QuestionItem",
    "StudyText",
    "Texts",
    "Variable",
    "decode_document",
    "encode_document",
]

#: Text in several languages: language tag (``"en"``, ``"fr-CA"``, or
#: ``""`` when untagged) to text, in file order.
Texts = dict[str, str]


@dataclass(slots=True)
class Code:
    """One value inside a CodeList.

    Attributes:
        value: The raw code value, e.g. ``"1"``.
        label: Human-readable label, e.g. ``"Male"``.
        sdmx_name: The DDI-L Category's name (e.g. ``"C30"``), kept for
            reference. It is not the SDMX code ID: that is ``value``, the
            key value the data holds.
        category_ref: ID of the DDI-L Category the code points to.
        parent: ``value`` of the parent code in a hierarchical
            codelist, or ``""`` for a top-level code.
        labels: The label in every language found, ``{lang: text}``.

        urn: Its DDI URN (``urn:ddi:agency:id:version``), if known.
        line: Line of the source file where it starts, for provenance.
    ---

    Une valeur dans une CodeList.

    Attributes:
        value: La valeur brute du code, ex. ``"1"``.
        label: Libellé lisible, ex. ``"Homme"``.
        sdmx_name: Le nom de la Category DDI-L (ex. ``"C30"``), gardé pour
            référence. Ce n'est pas l'identifiant SDMX du code : c'est
            ``value``, la valeur que contiennent les données.
        category_ref: ID de la Category DDI-L visée par le code.
        parent: ``value`` du code parent dans une liste hiérarchique,
            ou ``""`` pour un code de premier niveau.
    """

    value: str
    label: str
    sdmx_name: str = ""
    category_ref: str = ""
    parent: str = ""
    labels: Texts = field(default_factory=dict)
    urn: str = ""
    line: int = 0


@dataclass(slots=True)
class CodeList:
    """A named list of allowed values for a variable.

    Attributes:
        id: The DDI-L identifier of this codelist.
        label: A human-readable name.
        codes: The list of :class:`Code` objects.

        urn: Its DDI URN (``urn:ddi:agency:id:version``), if known.
        line: Line of the source file where it starts, for provenance.
    ---

    Une liste nommée de valeurs autorisées pour une variable.

    Attributes:
        id: L'identifiant DDI-L de cette liste de codes.
        label: Un nom lisible.
        codes: La liste d'objets :class:`Code`.
    """

    id: str
    label: str
    codes: list[Code] = field(default_factory=list)
    labels: Texts = field(default_factory=dict)
    urn: str = ""
    line: int = 0


@dataclass(slots=True)
class Concept:
    """A DDI-L Concept fragment.

    Attributes:
        id: The DDI-L identifier.
        name: Short machine name from ``ConceptName``.
        label: Human-readable label from ``r:Label``.
        description: Definition text from ``r:Description``.

    ---

    Un fragment Concept DDI-L.

    Attributes:
        id: L'identifiant DDI-L.
        name: Nom court extrait de ``ConceptName``.
        label: Libellé lisible extrait de ``r:Label``.
        description: Texte de définition extrait de ``r:Description``.
    """

    id: str
    name: str
    label: str
    description: str
    labels: Texts = field(default_factory=dict)
    descriptions: Texts = field(default_factory=dict)


@dataclass(slots=True)
class Variable:
    """One variable (column) from a DDI-L dataset.

    Attributes:
        id: The DDI-L identifier.
        name: Short machine-readable name.
        label: Human-readable label.
        concept_ref: ID of the related concept, if any.
        codelist_ref: ID of the related codelist, if any.
        question_ref: ID of the linked question item, if any.
        representation_type: How the variable is measured
            (e.g. ``"Code"``, ``"Numeric"``, ``"Text"``).
        question_text: Text of the linked question, populated by
            :func:`~ddi2sdmx.convert` after parsing.
        concept_description: Description from the linked Concept
            fragment, populated by :func:`~ddi2sdmx.convert` after
            parsing.
        temporal: The variable holds time (DDI-L ``isTemporal="true"``,
            DDI-Codebook ``temporal="Y"``). It becomes the DSD's
            ``TIME_PERIOD`` time dimension.

        urn: Its DDI URN (``urn:ddi:agency:id:version``), if known.
        line: Line of the source file where it starts, for provenance.
    ---

    Une variable (colonne) d'un ensemble de données DDI-L.
    """

    id: str
    name: str
    label: str
    concept_ref: str | None = None
    codelist_ref: str | None = None
    question_ref: str | None = None
    representation_type: str = "Text"
    question_text: str | None = None
    concept_description: str | None = None
    labels: Texts = field(default_factory=dict)
    question_texts: Texts = field(default_factory=dict)
    concept_descriptions: Texts = field(default_factory=dict)
    temporal: bool = False
    urn: str = ""
    line: int = 0


@dataclass(slots=True)
class QuestionItem:
    """One survey question from a DDI-L questionnaire file.

    Attributes:
        id: The DDI-L identifier of this question.
        text: The full question text shown to respondents.

    ---

    Une question d'enquête d'un fichier de questionnaire DDI-L.

    Attributes:
        id: L'identifiant DDI-L de cette question.
        text: Le texte complet de la question posée aux répondants.
    """

    id: str
    text: str
    texts: Texts = field(default_factory=dict)


@dataclass(slots=True)
class DataRelationship:
    """Links between variables inside one physical dataset.

    Attributes:
        id: The DDI-L identifier of this relationship.
        variable_refs: IDs of the variables in this relationship.

    ---

    Liens entre les variables dans un ensemble de données physique.
    """

    id: str
    variable_refs: list[str] = field(default_factory=list)


@dataclass(slots=True)
class PhysicalInstance:
    """One physical dataset description from a DDI-L file.

    Attributes:
        id: The DDI-L identifier.
        label: A human-readable name.
        data_relationships: The :class:`DataRelationship` objects
            found inside this PhysicalInstance.
        variable_refs: Flat list of all variable IDs referenced.
        dr_ref_ids: IDs of DataRelationship fragments referenced by
            this PhysicalInstance (for series files where DataRelationship
            elements appear as separate Fragments, not nested here).

    ---

    Une description d'ensemble de données physique d'un fichier DDI-L.

    Attributes:
        id: L'identifiant DDI-L.
        label: Un nom lisible.
        data_relationships: Les objets :class:`DataRelationship`.
        variable_refs: Liste plate de tous les ID de variables référencés.
        dr_ref_ids: IDs des fragments DataRelationship référencés.
    """

    id: str
    label: str
    agency: str = ""
    data_relationships: list[DataRelationship] = field(default_factory=list)
    variable_refs: list[str] = field(default_factory=list)
    dr_ref_ids: list[str] = field(default_factory=list)
    labels: Texts = field(default_factory=dict)


@dataclass(slots=True)
class NCube:
    """An aggregate table (DDI-Codebook ``nCube``).

    Attributes:
        id: Its ``@ID`` (else ``@name``).
        name: Its ``@name``, or ``id``.
        label: Human-readable label from ``labl``.
        labels: ``labl`` in every language found.
        dimension_refs: IDs of the variables of its ``dmns``, in ``@rank``
            order.
        measure_ref: ID of the variable of its first ``measure``, or ``""``.
        other_measures: IDs of the variables of any further ``measure``;
            only the first one becomes ``OBS_VALUE``.
        aggr_meth: The measure's ``@aggrMeth``, or its ``@otherAggrMeth``
            when that is ``other``.
        meas_unit: The measure's ``@measUnit``.
        scale: The measure's ``@scale``.
        line: Line of the source file where it starts, for provenance.

    ---

    Un tableau agrégé (``nCube`` DDI-Codebook) : ses variables de
    dimension, par rang, et sa mesure.
    """

    id: str
    name: str
    label: str
    labels: Texts = field(default_factory=dict)
    dimension_refs: list[str] = field(default_factory=list)
    measure_ref: str = ""
    other_measures: list[str] = field(default_factory=list)
    aggr_meth: str = ""
    meas_unit: str = ""
    scale: str = ""
    line: int = 0


@dataclass(slots=True)
class StudyText:
    """One text of a study's documentation (``docDscr`` or ``stdyDscr``).

    Attributes:
        path: The element's path from ``codeBook``, by local names, e.g.
            ``"stdyDscr/citation/titlStmt/titl"``.
        lang: Its ``xml:lang``, or its nearest ancestor's, or ``""``.
        text: Its text, whitespace collapsed. A date element with no text
            gives its ``@date``, after its ``@event`` if it has one
            (``"start: 2024-01"``).
        line: Line of the source file where it starts.

    ---

    Un texte de la documentation d'une étude (``docDscr`` ou ``stdyDscr``
    DDI-Codebook) : son chemin, sa langue, son texte et sa ligne.
    """

    path: str
    lang: str
    text: str
    line: int = 0


@dataclass(slots=True)
class DdiDocument:
    """The objects read from one DDI-L file.

    Attributes:
        physical_instances: Every PhysicalInstance, in file order.
        variables: Every Variable, in file order.
        codelists: Every CodeList, with code labels resolved from
            their Categories.
        concepts: Concepts by DDI-L ID.
        questions: QuestionItems by DDI-L ID.
        data_relationships: DataRelationships outside a
            PhysicalInstance, by DDI-L ID (nested ones are on the
            PhysicalInstance itself).
        ncubes: Aggregate tables (DDI-Codebook ``nCube``), in file order.
        study: The texts of the study's documentation (DDI-Codebook
            ``docDscr`` and ``stdyDscr``), in file order.

    ---

    Les objets lus dans un fichier DDI-L.
    """

    physical_instances: list[PhysicalInstance] = field(default_factory=list)
    variables: list[Variable] = field(default_factory=list)
    codelists: list[CodeList] = field(default_factory=list)
    concepts: dict[str, Concept] = field(default_factory=dict)
    questions: dict[str, QuestionItem] = field(default_factory=dict)
    data_relationships: dict[str, DataRelationship] = field(default_factory=dict)
    ncubes: list[NCube] = field(default_factory=list)
    study: list[StudyText] = field(default_factory=list)

    def variables_of(self, pi: PhysicalInstance) -> list[Variable]:
        """Return the variables of one wave, in file order.

        A PhysicalInstance lists its variables through DataRelationships,
        either nested inside it or referenced by ID.

        ---

        Retourne les variables d'une vague, dans l'ordre du fichier.
        """
        wanted = set(pi.variable_refs)
        for dr_id in pi.dr_ref_ids:
            dr = self.data_relationships.get(dr_id)
            if dr is not None:
                wanted.update(dr.variable_refs)
        return [v for v in self.variables if v.id in wanted]


def encode_document(doc: DdiDocument) -> bytes:
    """The document as JSON (dataclasses become objects).

    The sandbox (:mod:`ddi2sdmx.sandbox`) and the Rust reader
    (``ddi2sdmx-core``) send documents in this form.
    """
    from ddi2sdmx import _json

    return _json.dumps(doc)


def decode_document(data: Mapping[str, Any]) -> DdiDocument:
    """Rebuild a :class:`DdiDocument` from :func:`encode_document` output.

    Only the model's own constructors are called, so unexpected keys or
    shapes raise instead of doing anything else.

    Raises:
        Ddi2SdmxError: If the data does not fit the model.
    """
    try:
        return DdiDocument(
            physical_instances=[
                PhysicalInstance(
                    **{
                        **pi,
                        "data_relationships": [
                            DataRelationship(**dr) for dr in pi["data_relationships"]
                        ],
                    }
                )
                for pi in data["physical_instances"]
            ],
            variables=[Variable(**v) for v in data["variables"]],
            codelists=[
                CodeList(**{**cl, "codes": [Code(**c) for c in cl["codes"]]})
                for cl in data["codelists"]
            ],
            concepts={k: Concept(**v) for k, v in data["concepts"].items()},
            questions={k: QuestionItem(**v) for k, v in data["questions"].items()},
            data_relationships={
                k: DataRelationship(**v) for k, v in data["data_relationships"].items()
            },
            # Readers older than nCube and study support send neither.
            ncubes=[NCube(**c) for c in data.get("ncubes", [])],
            study=[StudyText(**t) for t in data.get("study", [])],
        )
    except (KeyError, TypeError, AttributeError) as exc:
        from ddi2sdmx.exceptions import Ddi2SdmxError

        raise Ddi2SdmxError(f"Data that does not fit the model: {exc}") from None
