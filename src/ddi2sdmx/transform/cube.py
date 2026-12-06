"""Plan the DSD of one aggregate table (DDI-Codebook ``nCube``).

An nCube is a table of aggregates: its ``dmns`` name the variables that
cross it, in ``@rank`` order, and its ``measure`` names the variable its
cells hold, with how it was aggregated, its unit and its scale.
:func:`plan_cube` turns it into a :class:`StructurePlan`:

======================================  ==================================
DDI-Codebook                            SDMX
======================================  ==================================
``nCube``                               the DSD, named after ``labl``
``dmns/@varRef``, by ``@rank``          dimensions, in that order; a
                                        temporal variable is ``TIME_PERIOD``
``measure/@varRef``                     the name of ``OBS_VALUE``
``measure/@measUnit``                   ``UNIT_MEASURE`` (COG concept)
``measure/@aggrMeth``                   ``AGGR_METH``
``measure/@scale`` (a power of ten)     ``UNIT_MULT`` (COG concept and
                                        ``SDMX:CL_UNIT_MULT``)
======================================  ==================================

Each attribute has a codelist of one code, the value the nCube gives, so
the DSD keeps it. ``UNIT_MEASURE`` and ``UNIT_MULT`` refer to the SDMX
Content-Oriented Guidelines; the codes of ``UNIT_MULT`` are SDMX's own.

---

Planifie la DSD d'un tableau agrégé (``nCube`` DDI-Codebook) : ses
dimensions par rang, sa mesure, et l'unité, la méthode d'agrégation et
l'échelle de la mesure comme attributs.
"""

from __future__ import annotations

import warnings
from decimal import Decimal, InvalidOperation

from ddi2sdmx.model import Code, CodeList, NCube, Texts, Variable
from ddi2sdmx.transform.id_utils import UniqueIds, code_id
from ddi2sdmx.transform.sdmx_builder import (
    SdmxCodelist,
    SdmxComponent,
    StructurePlan,
    plan_structure,
)

__all__: list[str] = []  # internal module: nothing here is public API

_COG_CONCEPTS = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0)"
_CL_UNIT_MULT = "SDMX:CL_UNIT_MULT(1.0)"

#: The exponents ``SDMX:CL_UNIT_MULT(1.0)`` has a code for.
_UNIT_MULT_CODES = frozenset({0, 1, 2, 3, 4, 6, 9, 12, 15})

#: Words a ``@scale`` may use, and their power of ten.
_SCALE_WORDS = {
    "unit": 0,
    "units": 0,
    "one": 0,
    "ones": 0,
    "ten": 1,
    "tens": 1,
    "hundred": 2,
    "hundreds": 2,
    "thousand": 3,
    "thousands": 3,
    "tens of thousands": 4,
    "million": 6,
    "millions": 6,
    "billion": 9,
    "billions": 9,
    "trillion": 12,
    "trillions": 12,
}

#: Names of the attributes ddi2sdmx adds, by language.
_NAMES: dict[str, Texts] = {
    "UNIT_MEASURE": {"en": "Unit of measure", "fr": "Unité de mesure"},
    "AGGR_METH": {"en": "Aggregation method", "fr": "Méthode d'agrégation"},
    "UNIT_MULT": {"en": "Unit multiplier", "fr": "Multiplicateur d'unité"},
}

#: Names of the DDI-Codebook ``aggrMeth`` values, by language.
_METHODS: dict[str, Texts] = {
    "sum": {"en": "Sum", "fr": "Somme"},
    "average": {"en": "Average", "fr": "Moyenne"},
    "count": {"en": "Count", "fr": "Dénombrement"},
    "mode": {"en": "Mode", "fr": "Mode"},
    "median": {"en": "Median", "fr": "Médiane"},
    "maximum": {"en": "Maximum", "fr": "Maximum"},
    "minimum": {"en": "Minimum", "fr": "Minimum"},
    "percent": {"en": "Percent", "fr": "Pourcentage"},
}


def plan_cube(
    cube: NCube,
    dimensions: list[Variable],
    measure: Variable | None,
    codelists: list[CodeList],
) -> StructurePlan:
    """Plan the DSD of one aggregate table.

    Args:
        cube: The nCube.
        dimensions: Its dimension variables, in rank order.
        measure: Its measure variable, or ``None``.
        codelists: Every codelist the reader found.

    Returns:
        The plan: the dimensions, ``TIME_PERIOD`` for a temporal one, the
        attributes of the measure, ``OBS_VALUE`` named after the measure,
        and the COG concepts and codelist to reuse.

    ---

    Planifie la DSD d'un tableau agrégé.
    """
    names = [v.name or v.id for v in dimensions if not v.temporal]
    plan = plan_structure(dimensions, codelists, names)
    plan.measure = measure
    ids = UniqueIds(["OBS_VALUE", "TIME_PERIOD", *(c.id for c in plan.components)])
    list_ids = UniqueIds([cl.id for cl in plan.codelists])

    multiplier = unit_multiplier(cube.scale) if cube.scale else None
    if cube.scale and multiplier is None:
        warnings.warn(
            f"nCube {cube.id}: the scale {cube.scale!r} is not a power of ten "
            "that SDMX's CL_UNIT_MULT has, so UNIT_MULT is left out.",
            UserWarning,
            stacklevel=2,
        )
    values = [
        ("UNIT_MEASURE", cube.meas_unit, {}),
        ("AGGR_METH", cube.aggr_meth, _METHODS.get(cube.aggr_meth, {})),
        ("UNIT_MULT", multiplier or "", {}),
    ]
    for concept, value, labels in values:
        if not value:
            continue
        comp_id = ids.claim(concept)
        cl_id = list_ids.claim(f"CL_{concept}")
        plan.codelists.append(_one_code_list(cube, cl_id, concept, value, labels))
        plan.components.append(
            SdmxComponent(
                id=comp_id,
                role="attribute",
                variable=_attribute_variable(cube, concept),
                codelist_id=cl_id,
                source_ids=[cube.id],
                ddi_kind="NCube",
            )
        )
        if concept != "AGGR_METH":
            plan.reuse_concepts[comp_id] = f"{_COG_CONCEPTS}.{concept}"
        if concept == "UNIT_MULT":
            plan.reuse_codelists[cl_id] = _CL_UNIT_MULT
    return plan


def unit_multiplier(scale: str) -> str | None:
    """The ``CL_UNIT_MULT`` code for a DDI ``@scale``, or ``None``.

    The scale may be a power of ten written as a number (``"1000"``,
    ``"1e6"``) or as a word (``"thousands"``).

    Examples:
        >>> unit_multiplier("1000"), unit_multiplier("Millions")
        ('3', '6')
        >>> unit_multiplier("per 100 persons") is None
        True

    ---

    Le code ``CL_UNIT_MULT`` d'une échelle DDI, ou ``None``.
    """
    words = " ".join(scale.casefold().split())
    exponent = _SCALE_WORDS.get(words)
    if exponent is None:
        exponent = _power_of_ten(words.replace(",", "").replace(" ", ""))
    return str(exponent) if exponent in _UNIT_MULT_CODES else None


def _power_of_ten(text: str) -> int | None:
    """The exponent of ``text`` when it is a power of ten, else ``None``."""
    try:
        number = Decimal(text).normalize()
    except InvalidOperation:
        return None
    sign, digits, exponent = number.as_tuple()
    if sign or digits != (1,) or not isinstance(exponent, int):
        return None
    return exponent


def _one_code_list(
    cube: NCube, cl_id: str, concept: str, value: str, labels: Texts
) -> SdmxCodelist:
    """A codelist holding the one value the nCube gives an attribute."""
    code = Code(value=value, label=value, labels=dict(labels), line=cube.line)
    source = CodeList(
        id=cube.id,
        label=_NAMES[concept]["en"],
        codes=[code],
        labels=dict(_NAMES[concept]),
        line=cube.line,
    )
    return SdmxCodelist(cl_id, source, [(code_id(value), code)], ddi_kind="NCube")


def _attribute_variable(cube: NCube, concept: str) -> Variable:
    """The stand-in variable that names an attribute of the nCube's measure."""
    return Variable(
        id=cube.id,
        name=concept,
        label=_NAMES[concept]["en"],
        labels=dict(_NAMES[concept]),
        representation_type="Code",
        line=cube.line,
    )
