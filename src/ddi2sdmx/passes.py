"""The steps between reading a file and planning the SDMX structure.

Each step works on the shared model (:mod:`ddi2sdmx.model`) only, so it
behaves the same whatever standard the file was in:

1. :func:`select_wave` keeps one wave of a series file, or all of them;
   :func:`select_ncube` keeps the variables of one aggregate table.
2. :func:`enrich_variables` adds concept and question text.
3. :func:`~ddi2sdmx.transform.sdmx_builder.plan_structure` decides the
   dimensions, attributes and codelists.

:func:`find_quarters` reports the quarters named in variable labels.

---

Les étapes entre la lecture d'un fichier et le plan de la structure
SDMX. Chacune ne travaille que sur le modèle commun.
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import (
    Concept,
    DdiDocument,
    NCube,
    PhysicalInstance,
    QuestionItem,
    Variable,
)

__all__: list[str] = []  # internal module: nothing here is public API

_QUARTER = re.compile(r"\bQ([1-4])\s*(\d{4})\b|\b(\d{4})\s*Q([1-4])\b", re.I)


@dataclass(slots=True)
class Selection:
    """The wave chosen for a conversion and its variables.

    Attributes:
        wave: The chosen PhysicalInstance, or the first one when all
            waves are used.
        variables: The variables to convert, in file order.
        chosen: ``True`` when one wave was asked for.

    ---

    La vague choisie pour une conversion et ses variables.
    """

    wave: PhysicalInstance
    variables: list[Variable]
    chosen: bool


def select_wave(
    doc: DdiDocument, physical_instance: str | None, source_name: str
) -> Selection:
    """Keep the variables of one wave, or of every wave.

    Args:
        doc: What the front end read.
        physical_instance: ID or label of the wave to keep, or ``None``
            for all. With ``None`` and several waves, a warning says
            they are merged into one DSD.
        source_name: File name, for messages.

    Raises:
        Ddi2SdmxError: If the file has no wave, the wave is unknown or
            ambiguous, or it lists no variables.

    ---

    Garde les variables d'une vague, ou de toutes.
    """
    if not doc.physical_instances:
        raise Ddi2SdmxError(
            f"No PhysicalInstance elements found in {source_name}. "
            "Is this a DDI-L file describing a dataset?"
        )
    if physical_instance is not None:
        wave = find_wave(doc.physical_instances, physical_instance)
        variables = doc.variables_of(wave)
        if not variables:
            raise Ddi2SdmxError(
                f"Wave {wave.label!r} lists no variables in {source_name}."
            )
        return Selection(wave, variables, chosen=True)

    if len(doc.physical_instances) > 1:
        warnings.warn(
            f"{source_name} has {len(doc.physical_instances)} waves "
            "(PhysicalInstances); all their variables go into one DSD. "
            "Choose one with physical_instance=... "
            "(--physical-instance), or list them with 'ddi2sdmx inspect'.",
            UserWarning,
            stacklevel=3,
        )
    return Selection(doc.physical_instances[0], doc.variables, chosen=False)


@dataclass(slots=True)
class CubeSelection:
    """The aggregate table chosen for a conversion and its variables.

    Attributes:
        cube: The chosen nCube.
        dimensions: Its dimension variables, in rank order.
        measure: Its measure variable, or ``None`` when it has none.

    ---

    Le tableau agrégé choisi pour une conversion et ses variables.
    """

    cube: NCube
    dimensions: list[Variable]
    measure: Variable | None


def select_ncube(doc: DdiDocument, wanted: str, source_name: str) -> CubeSelection:
    """Keep the variables of one aggregate table (DDI-Codebook ``nCube``).

    The table is matched by its exact ``@ID``, else by its ``@name`` or a
    ``labl`` in any language, ignoring case. With several ``measure``
    elements, a warning says only the first becomes ``OBS_VALUE``.

    Raises:
        Ddi2SdmxError: If the file has no table, the table is unknown or
            ambiguous, it has no dimension, or it names a variable the
            file does not have.

    ---

    Garde les variables d'un tableau agrégé (``nCube`` DDI-Codebook).
    """
    if not doc.ncubes:
        raise Ddi2SdmxError(
            f"{source_name} has no aggregate table (nCube): leave out "
            "ncube=... (--ncube)."
        )
    cube = _find_ncube(doc.ncubes, wanted)
    by_id = {v.id: v for v in doc.variables}

    def variable(ref: str, role: str) -> Variable:
        if ref not in by_id:
            raise Ddi2SdmxError(
                f"nCube {cube.id} names {ref} as {role}, but {source_name} "
                "has no var with that ID."
            )
        return by_id[ref]

    dimensions = [variable(ref, "a dimension") for ref in cube.dimension_refs]
    if not dimensions:
        raise Ddi2SdmxError(
            f"nCube {cube.id} has no dimension (dmns with a varRef) in "
            f"{source_name}, so it gives no DSD."
        )
    measure = variable(cube.measure_ref, "its measure") if cube.measure_ref else None
    if cube.other_measures:
        warnings.warn(
            f"nCube {cube.id} has {len(cube.other_measures) + 1} measures; only "
            f"the first, {cube.measure_ref}, becomes OBS_VALUE. Left out: "
            f"{', '.join(cube.other_measures)}.",
            UserWarning,
            stacklevel=3,
        )
    return CubeSelection(cube, dimensions, measure)


def note_ncubes(doc: DdiDocument, source_name: str) -> None:
    """Warn that a file holds aggregate tables a conversion is not using.

    ---

    Avertit qu'un fichier contient des tableaux agrégés non utilisés.
    """
    if not doc.ncubes:
        return
    names = ", ".join(c.id for c in doc.ncubes[:10])
    more = f" and {len(doc.ncubes) - 10} more" if len(doc.ncubes) > 10 else ""
    warnings.warn(
        f"{source_name} describes {len(doc.ncubes)} aggregate "
        f"{'table' if len(doc.ncubes) == 1 else 'tables'} (nCube): "
        f"{names}{more}. This DSD is made from its variables; to make one "
        "from a table, choose it with ncube=... (--ncube), or list them with "
        "'ddi2sdmx inspect'.",
        UserWarning,
        stacklevel=3,
    )


def _find_ncube(cubes: list[NCube], wanted: str) -> NCube:
    """Return the nCube whose ID, name or label is ``wanted``."""
    by_id = [c for c in cubes if c.id == wanted]
    if by_id:
        return by_id[0]
    key = wanted.casefold()
    found = [
        c
        for c in cubes
        if key in {t.casefold() for t in (c.name, c.label, *c.labels.values())}
    ]
    if len(found) == 1:
        return found[0]
    shown = "\n  ".join(f"{c.id}  {c.label}" for c in cubes[:30])
    more = f"\n  ... and {len(cubes) - 30} more" if len(cubes) > 30 else ""
    problem = "matches several nCubes" if found else "is not an nCube in this file"
    raise Ddi2SdmxError(f"{wanted!r} {problem}. Use one of these IDs:\n  {shown}{more}")


def find_wave(instances: list[PhysicalInstance], wanted: str) -> PhysicalInstance:
    """Return the PhysicalInstance whose ID or label is ``wanted``.

    The ID must match exactly; a label in any language matches,
    ignoring case.

    Raises:
        Ddi2SdmxError: If no wave or several waves match.

    ---

    Retourne le PhysicalInstance dont l'ID ou le libellé est ``wanted``.
    """
    by_id = [pi for pi in instances if pi.id == wanted]
    if by_id:
        return by_id[0]
    key = wanted.casefold()
    by_label = [
        pi
        for pi in instances
        if key in {t.casefold() for t in (pi.label, *pi.labels.values())}
    ]
    if len(by_label) == 1:
        return by_label[0]
    shown = "\n  ".join(f"{pi.id}  {pi.label}" for pi in instances[:30])
    more = f"\n  ... and {len(instances) - 30} more" if len(instances) > 30 else ""
    problem = "matches several waves" if by_label else "is not a wave in this file"
    raise Ddi2SdmxError(f"{wanted!r} {problem}. Use one of these IDs:\n  {shown}{more}")


def enrich_variables(
    variables: list[Variable],
    concepts: dict[str, Concept],
    questions: dict[str, QuestionItem],
) -> int:
    """Add concept labels and descriptions, and question text.

    A variable without its own label takes its concept's. Question text
    becomes the SDMX concept description, so it wins over the concept's
    description when both exist.

    Returns:
        How many variables got a question text.

    ---

    Ajoute les libellés et descriptions des concepts et le texte des
    questions. Retourne le nombre de variables liées à une question.
    """
    for var in variables:
        concept = concepts.get(var.concept_ref) if var.concept_ref else None
        if concept is not None:
            if not var.label or var.label == var.name:
                var.label = concept.label or concept.name or var.label
                var.labels = var.labels or dict(concept.labels)
            var.concept_description = concept.description or None
            var.concept_descriptions = dict(concept.descriptions)

    linked = 0
    for var in variables:
        question = questions.get(var.question_ref) if var.question_ref else None
        if question is not None:
            var.question_text = question.text or None
            var.question_texts = dict(question.texts)
            linked += 1
    return linked


def find_quarters(variables: list[Variable]) -> list[str]:
    """Return the quarters named in labels, as ``"2023-Q1"``, sorted.

    Both "Q1 2023" and "2023 Q1" are recognised.

    ---

    Retourne les trimestres nommés dans les libellés, au format
    ``"2023-Q1"``.
    """
    found: set[str] = set()
    for var in variables:
        for m in _QUARTER.finditer(var.label):
            year, quarter = (m[2], m[1]) if m[1] else (m[3], m[4])
            found.add(f"{year}-Q{quarter}")
    return sorted(found)
