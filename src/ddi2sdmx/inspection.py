"""Look inside a DDI file before converting it.

:func:`inspect_file` reports the survey waves, the aggregate tables
(DDI-Codebook ``nCube``) and the SDMX components a conversion would
produce, with each component's default role. Use it to choose the
dimensions and the wave or the table, then write those choices to a
config file with :func:`starter_config`.

---

Regarder dans un fichier DDI avant de le convertir : vagues d'enquête,
tableaux agrégés et composantes SDMX qu'une conversion produirait.
"""

from __future__ import annotations

import json
import warnings
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import InputLimits

if TYPE_CHECKING:
    from ddi2sdmx.frontends import InputFormat
    from ddi2sdmx.model import DdiDocument, NCube, Variable
    from ddi2sdmx.transform.sdmx_builder import StructurePlan

__all__ = [
    "ComponentInfo",
    "Inspection",
    "TableInfo",
    "WaveInfo",
    "inspect_file",
    "starter_config",
]


@dataclass
class WaveInfo:
    """One PhysicalInstance (survey wave) in the file.

    Attributes:
        id: The DDI-L ID, usable with ``--physical-instance``.
        label: The wave's title.
        n_variables: Variables that belong to this wave.

    ---

    Un PhysicalInstance (vague d'enquête) du fichier.
    """

    id: str
    label: str
    n_variables: int


@dataclass
class TableInfo:
    """One aggregate table (DDI-Codebook ``nCube``) in the file.

    Attributes:
        id: The nCube ``@ID``, usable with ``--ncube``.
        name: Its ``@name``.
        label: Its ``labl``.
        dimensions: The names of its dimension variables, in rank order.
        measure: The name of its measure variable, or ``""``.
        aggregation: How the measure was aggregated (``@aggrMeth``).
        unit: The unit of the measure (``@measUnit``).
        scale: The scale of the measure (``@scale``).

    ---

    Un tableau agrégé (``nCube`` DDI-Codebook) du fichier.
    """

    id: str
    name: str
    label: str
    dimensions: list[str] = field(default_factory=list)
    measure: str = ""
    aggregation: str = ""
    unit: str = ""
    scale: str = ""


@dataclass
class ComponentInfo:
    """One SDMX component a conversion would write.

    Attributes:
        id: The SDMX component ID.
        name: The DDI-L variable name, usable with ``--dimension``.
        label: The variable label.
        representation: ``"Code"``, ``"Numeric"``, ``"DateTime"`` or
            ``"Text"``.
        role: Default role, ``"dimension"`` or ``"attribute"``,
            ``"time"`` for the temporal variable that becomes
            ``TIME_PERIOD``, or ``"measure"`` for the measure of a table,
            which names ``OBS_VALUE``.
        codelist_id: SDMX codelist ID, or ``""`` if uncoded.
        n_codes: Number of codes in that codelist.
        n_sources: DDI-L variables merged into this component.

    ---

    Une composante SDMX qu'une conversion écrirait.
    """

    id: str
    name: str
    label: str
    representation: str
    role: str
    codelist_id: str = ""
    n_codes: int = 0
    n_sources: int = 1


@dataclass
class Inspection:
    """What :func:`inspect_file` found.

    Attributes:
        path: The file inspected.
        ddi_version: Version of the input standard, e.g. ``"3.3"``.
        agency: Agency of the (first or chosen) PhysicalInstance.
        n_variables: Variables considered.
        waves: Every PhysicalInstance in the file.
        components: Components a default conversion would write.
        input_format: ``"DDI-L"`` or ``"DDI-Codebook"``.
        wave: ID of the wave chosen with ``physical_instance``, or ``""``.
        tables: Every aggregate table (DDI-Codebook ``nCube``).
        table: ID of the table chosen with ``ncube``, or ``""``.

    ---

    Ce que :func:`inspect_file` a trouvé.
    """

    path: Path
    ddi_version: str
    agency: str
    n_variables: int
    waves: list[WaveInfo] = field(default_factory=list)
    components: list[ComponentInfo] = field(default_factory=list)
    input_format: str = "DDI-L"
    wave: str = ""
    tables: list[TableInfo] = field(default_factory=list)
    table: str = ""

    def to_json(self) -> str:
        """Return the inspection as a JSON string."""
        data: dict[str, Any] = asdict(self)
        data["path"] = str(self.path)
        return json.dumps(data, indent=2, ensure_ascii=False)


def _read(
    file: Path, lang: str | None, sandbox: bool, limits: InputLimits | None
) -> tuple[InputFormat, DdiDocument]:
    """Read ``file`` within ``limits``, in the sandbox if asked."""
    from ddi2sdmx import sandbox as sandboxed
    from ddi2sdmx.frontends import read_document
    from ddi2sdmx.limits import applied

    if sandbox:
        return sandboxed.read_document(file, lang, limits or InputLimits())
    with applied(limits):
        return read_document(file, lang)


def inspect_file(
    path: Path | str,
    lang: str | None = None,
    physical_instance: str | None = None,
    ncube: str | None = None,
    sandbox: bool = False,
    limits: InputLimits | None = None,
) -> Inspection:
    """Report the waves, tables and components of a DDI file.

    Args:
        path: The DDI-L or DDI-Codebook file.
        lang: Language for labels. ``None`` takes the first found.
        physical_instance: Only look at this wave (ID or label).
        ncube: Only look at this aggregate table (ID, name or label): its
            components are those ``convert(ncube=...)`` writes.
        sandbox: Read the file in a separate, capped process, as
            ``convert(sandbox=True)`` does (Linux and macOS).
        limits: The input limits; the defaults when ``None``
            (:mod:`ddi2sdmx.limits`).

    Returns:
        An :class:`Inspection`.

    Raises:
        Ddi2SdmxError: If the file cannot be read or is over a limit, the
            wave or table is unknown, or both a wave and a table are given.

    Examples:
        >>> from ddi2sdmx.inspection import inspect_file
        >>> info = inspect_file("LFS.xml")
        >>> [c.id for c in info.components if c.role == "dimension"]
        ['EMPLOYMENT_STATUS', 'SEX', 'REGION', 'EDUCATION_LEVEL']

    ---

    Rapporte les vagues, les tableaux et les composantes d'un fichier DDI.
    """
    from ddi2sdmx.passes import find_wave

    file = Path(path)
    if not file.exists():
        raise Ddi2SdmxError(f"File not found: {file}")
    if physical_instance is not None and ncube is not None:
        raise Ddi2SdmxError(
            "An nCube gives its own variables: leave out --physical-instance "
            "with --ncube."
        )
    input_format, doc = _read(file, lang, sandbox, limits)

    variables = doc.variables
    agency = doc.physical_instances[0].agency if doc.physical_instances else ""
    chosen = ""
    if physical_instance is not None:
        pi = find_wave(doc.physical_instances, physical_instance)
        variables = doc.variables_of(pi)
        agency = pi.agency
        chosen = pi.id

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # inspecting is how you fix them
        plan, table = _plan(doc, variables, ncube, file.name)
    n_codes = {cl.id: len(cl.codes) for cl in plan.codelists}
    measure = (
        [
            ComponentInfo(
                id="OBS_VALUE",
                name=plan.measure.name,
                label=plan.measure.label,
                representation=plan.measure.representation_type,
                role="measure",
            )
        ]
        if plan.measure is not None
        else []
    )
    names = {v.id: v.name for v in doc.variables}

    return Inspection(
        path=file,
        ddi_version=input_format.version,
        input_format=input_format.label,
        agency=agency,
        n_variables=len(variables),
        waves=[
            WaveInfo(pi.id, pi.label, len(doc.variables_of(pi)))
            for pi in doc.physical_instances
        ],
        components=[
            ComponentInfo(
                id=c.id,
                name=c.variable.name,
                label=c.variable.label,
                representation="Time"
                if c.role == "time"
                else "Code"
                if c.codelist_id
                else c.variable.representation_type,
                role=c.role,
                codelist_id=c.codelist_id or "",
                n_codes=n_codes.get(c.codelist_id or "", 0),
                n_sources=len(c.source_ids),
            )
            for c in [*([plan.time] if plan.time else []), *plan.components]
        ]
        + measure,
        wave=chosen,
        tables=[_table_info(c, names) for c in doc.ncubes],
        table=table,
    )


def _plan(
    doc: DdiDocument, variables: list[Variable], ncube: str | None, source: str
) -> tuple[StructurePlan, str]:
    """The plan a conversion would make, and the ID of the table chosen."""
    from ddi2sdmx.passes import select_ncube
    from ddi2sdmx.transform.cube import plan_cube
    from ddi2sdmx.transform.sdmx_builder import plan_structure

    if ncube is None:
        return plan_structure(variables, doc.codelists), ""
    chosen = select_ncube(doc, ncube, source)
    plan = plan_cube(chosen.cube, chosen.dimensions, chosen.measure, doc.codelists)
    return plan, chosen.cube.id


def _table_info(cube: NCube, names: dict[str, str]) -> TableInfo:
    """What the inspection shows of one nCube, its variables by name."""
    return TableInfo(
        id=cube.id,
        name=cube.name,
        label=cube.label,
        dimensions=[names.get(ref, ref) for ref in cube.dimension_refs],
        measure=names.get(cube.measure_ref, cube.measure_ref),
        aggregation=cube.aggr_meth,
        unit=cube.meas_unit,
        scale=cube.scale,
    )


def starter_config(info: Inspection, config_path: Path | str) -> str:
    """Return the text of a starter TOML config for ``info``'s file.

    Coded variables are listed as commented dimension candidates, the
    waves as commented ``physical_instance`` choices and the aggregate
    tables as commented ``ncube`` choices; the wave or table chosen for
    the inspection, if any, is set. The date in the header honours
    ``SOURCE_DATE_EPOCH``. Edit the file, then run
    ``ddi2sdmx convert --config FILE``.

    Args:
        info: The result of :func:`inspect_file`.
        config_path: Where the config will be saved; file paths in it
            are written relative to that folder.

    ---

    Retourne le texte d'un fichier de configuration TOML de départ.
    """
    cfg_dir = Path(config_path).resolve().parent
    data = info.path.resolve()
    # Relative when the data sits next to or below the config, else absolute.
    source = (
        data.relative_to(cfg_dir).as_posix()
        if data.is_relative_to(cfg_dir)
        else data.as_posix()
    )
    out_name = f"{info.path.stem}_DSD.xml"

    def q(text: str) -> str:
        return json.dumps(text, ensure_ascii=False)

    from ddi2sdmx.config import SCHEMA_URL
    from ddi2sdmx.reproducible import prepared_time

    lines = [
        f"#:schema {SCHEMA_URL}",
        f"# ddi2sdmx configuration for {info.path.name} "
        f"({info.input_format} {info.ddi_version}),",
        f"# written by 'ddi2sdmx inspect' on {prepared_time(None).date()}.",
        "# Edit it, then run:  ddi2sdmx convert --config <this file>",
        "# Paths are relative to this file.",
        "",
        f"physical = {q(source)}",
        f"agency = {q(info.agency or 'AGENCY')}",
        'lang = ["en"]            # e.g. ["en", "fr"] for a bilingual DSD',
        "",
    ]
    if len(info.waves) > 1:
        lines.append(
            f"# This file has {len(info.waves)} waves. Pick one (ID or label):"
        )
        lines += [
            f"{'' if w.id == info.wave else '# '}physical_instance = {q(w.id)}"
            f"  # {w.label} ({w.n_variables} variables)"
            for w in info.waves
        ]
        lines.append("")
    elif info.wave:
        lines += [f"physical_instance = {q(info.wave)}", ""]
    lines += _table_lines(info, q)
    if not info.table:  # a table gives its own dimensions
        lines += _dimension_lines(info, q)
    time = [c for c in info.components if c.role == "time"]
    lines += [
        f"time_dimension = true  # TIME_PERIOD is {q(time[0].name)}"
        if time
        else "time_dimension = false",
        "",
        "dataflow = false",
        "validate = true",
        f"output_sdmx = {q(out_name)}",
        "",
    ]
    return "\n".join(lines)


def _table_lines(info: Inspection, q: Callable[[str], str]) -> list[str]:
    """The ``ncube`` lines of a starter config, or none.

    With a table chosen, it is set, and it gives the dimensions. Otherwise
    each table is a commented choice.
    """
    if info.table:
        return [f"ncube = {q(info.table)}  # it gives the dimensions", ""]
    if not info.tables:
        return []
    lines = [
        f"# This file has {_count(len(info.tables), 'aggregate table')} (nCube). "
        "To make the DSD",
        "# of one, uncomment it and leave dimensions empty:",
    ]
    lines += [
        f"# ncube = {q(t.id)}  # {t.label} ({_count(len(t.dimensions), 'dimension')})"
        for t in info.tables
    ]
    return [*lines, ""]


def _dimension_lines(info: Inspection, q: Callable[[str], str]) -> list[str]:
    """The ``dimensions`` lines of a starter config: coded variables."""
    coded = [c for c in info.components if c.codelist_id]
    return [
        f"# Dimensions: list the variables that identify a row. {len(coded)} "
        "coded variables found; uncomment the ones you want.",
        "dimensions = [",
        *(f"  # {q(c.name)},  # {c.label} ({c.n_codes} codes)" for c in coded),
        "]",
    ]


def _count(n: int, noun: str) -> str:
    """``n`` and ``noun``, plural unless ``n`` is 1."""
    return f"{n} {noun}{'' if n == 1 else 's'}"
