"""Read PhysicalInstance and DataRelationship from a DDI-L file.

A DDI-L PhysicalInstance describes one version of a dataset — how
many records it has, which variables are in it, and how the data is
laid out. This module reads that information and returns plain Python
dataclasses.

---

Lecture de PhysicalInstance et DataRelationship depuis un fichier DDI-L.

Un DDI-L PhysicalInstance décrit une version d'un ensemble de données —
combien d'enregistrements il contient, quelles variables s'y trouvent,
et comment les données sont disposées. Ce module lit ces informations et
retourne des dataclasses Python simples.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import DataRelationship, PhysicalInstance, Texts
from ddi2sdmx.parser.fragments import elem_id, iter_objects
from ddi2sdmx.parser.text import find_texts, pick_text

# Classes now live in ddi2sdmx.model; they stay importable from here.
__all__: list[str] = []  # internal module: nothing here is public API


def parse_physical_instance(
    path: Path, ns: dict[str, str], lang: str | None = None
) -> PhysicalInstance:
    """Read the first PhysicalInstance from a DDI-L file.

    Streams through the file looking for a PhysicalInstance Fragment.
    Returns the first one found. Most survey files have only one.
    For series files with many physical instances use
    :func:`parse_all_physical_instances`.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        lang: Language for the label. ``None`` takes the first found.

    Returns:
        A :class:`PhysicalInstance` object.

    Raises:
        Ddi2SdmxError: If no PhysicalInstance is found in the file.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import detect_ddi_version, build_ns
        >>> from ddi2sdmx.parser.physical import parse_physical_instance
        >>> ns = build_ns(detect_ddi_version(Path("LFS.xml")))
        >>> pi = parse_physical_instance(Path("LFS.xml"), ns)
        >>> print(pi.label)
        Ireland Labour Force Survey 2020

    ---

    Lit le premier PhysicalInstance d'un fichier DDI-L.

    Diffuse le fichier à la recherche d'un Fragment PhysicalInstance.
    Retourne le premier trouvé. Utilisez :func:`parse_all_physical_instances`
    pour les fichiers de série avec de nombreuses instances.

    Raises:
        Ddi2SdmxError: Si aucun PhysicalInstance n'est trouvé.
    """
    r_ns, pi_ns, lp_ns = ns["r"], ns["pi"], ns["lp"]

    for _type, elem in iter_objects(path, ns, {"PhysicalInstance"}):
        return parse_pi_elem(elem, r_ns, pi_ns, lp_ns, lang)

    raise Ddi2SdmxError(
        f"No PhysicalInstance elements found in {path}. "
        "Is this a DDI-L FragmentInstance file?"
    )


def parse_all_physical_instances(
    path: Path, ns: dict[str, str], lang: str | None = None
) -> list[PhysicalInstance]:
    """Read every PhysicalInstance from a DDI-L series file.

    A DDI-L series file (a Group-level FragmentInstance) can contain
    many PhysicalInstances — one per survey wave or quarter. This
    function returns all of them in document order.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        lang: Language for labels. ``None`` takes the first found.

    Returns:
        A list of :class:`PhysicalInstance` objects, one per wave.

    Raises:
        Ddi2SdmxError: If no PhysicalInstance is found in the file.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import detect_ddi_version, build_ns
        >>> from ddi2sdmx.parser.physical import parse_all_physical_instances
        >>> ns = build_ns(detect_ddi_version(Path("Survey_series.xml")))
        >>> instances = parse_all_physical_instances(Path("Survey_series.xml"), ns)
        >>> [pi.id for pi in instances]
        ['pi-2024', 'pi-2025']

    ---

    Lit chaque PhysicalInstance d'un fichier de série DDI-L.

    Un fichier de série DDI-L peut contenir plusieurs PhysicalInstances —
    une par vague ou trimestre. Cette fonction retourne toutes celles
    trouvées dans l'ordre du document.

    Raises:
        Ddi2SdmxError: Si aucun PhysicalInstance n'est trouvé.
    """
    r_ns, pi_ns, lp_ns = ns["r"], ns["pi"], ns["lp"]

    instances: list[PhysicalInstance] = []
    for _type, elem in iter_objects(path, ns, {"PhysicalInstance"}):
        instances.append(parse_pi_elem(elem, r_ns, pi_ns, lp_ns, lang))

    if not instances:
        raise Ddi2SdmxError(
            f"No PhysicalInstance elements found in {path}. "
            "Is this a DDI-L FragmentInstance file?"
        )
    return instances


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def parse_pi_elem(
    elem: etree._Element,
    r_ns: str,
    pi_ns: str,
    lp_ns: str,
    lang: str | None = None,
) -> PhysicalInstance:
    """Parse one PhysicalInstance element."""
    pi_id = elem_id(elem, r_ns) or "unknown"

    # Agency: prefer XML attribute, fall back to r:Agency child element
    agency = elem.get("agency") or elem.findtext(f"{{{r_ns}}}Agency") or ""

    labels: Texts = {}
    for tag in (f"{{{r_ns}}}Citation", f"{{{pi_ns}}}Citation"):
        cit = elem.find(tag)
        if cit is not None:
            labels = find_texts(cit, f"{{{r_ns}}}Title", r_ns)
            if labels:
                break
    label = pick_text(labels, lang)

    drs: list[DataRelationship] = []
    all_var_refs: list[str] = []
    for dr_elem in elem.findall(f".//{{{pi_ns}}}DataRelationship"):
        dr = parse_dr(dr_elem, r_ns, lp_ns)
        drs.append(dr)
        all_var_refs.extend(dr.variable_refs)

    dr_ref_ids = [
        ref_id
        for dr_ref in elem.findall(f"{{{r_ns}}}DataRelationshipReference")
        if (ref_id := elem_id(dr_ref, r_ns))
    ]

    return PhysicalInstance(
        id=pi_id,
        label=label or pi_id,
        labels=labels,
        agency=agency,
        data_relationships=drs,
        variable_refs=list(dict.fromkeys(all_var_refs)),
        dr_ref_ids=dr_ref_ids,
    )


def parse_data_relationships(
    path: Path, ns: dict[str, str]
) -> dict[str, DataRelationship]:
    """Read every DataRelationship and return them keyed by ID.

    DataRelationships are found wherever they are: as separate
    Fragments (series files), inside a LogicalProduct (DDIInstance
    files) or nested in a PhysicalInstance. Each one lists the
    variables that belong to one survey wave. Use this function
    together with :func:`parse_all_physical_instances` to find which
    variables belong to which wave.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.

    Returns:
        A dict mapping DataRelationship ID → :class:`DataRelationship`.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
        >>> path = Path("Survey_series.xml")
        >>> ns = build_ns(detect_ddi_version(path))
        >>> drs = parse_data_relationships(path, ns)
        >>> pis = parse_all_physical_instances(path, ns)
        >>> sorted(v for dr_id in pis[0].dr_ref_ids for v in drs[dr_id].variable_refs)
        ['v-income', 'v-sex']

    ---

    Lit chaque DataRelationship, où qu'il soit, et les retourne indexés
    par ID. Chacun liste les variables d'une vague d'enquête.
    """
    r_ns = ns["r"]
    lp_ns = ns["lp"]
    result: dict[str, DataRelationship] = {}
    for _type, elem in iter_objects(path, ns, {"DataRelationship"}):
        dr = parse_dr(elem, r_ns, lp_ns)
        result[dr.id] = dr
    return result


def parse_dr(
    elem: etree._Element,
    r_ns: str,
    lp_ns: str,
) -> DataRelationship:
    """Parse one DataRelationship element into a :class:`DataRelationship`.

    Works for both nested elements (inside PhysicalInstance, using
    ``r:VariableReference``) and top-level Fragments (using
    ``lp:VariableUsedReference``).

    ---

    Analyse un élément DataRelationship en :class:`DataRelationship`.

    Fonctionne pour les éléments imbriqués et les Fragments de haut niveau.
    """
    dr_id = elem_id(elem, r_ns) or "DR"
    seen: set[str] = set()
    var_refs: list[str] = []
    for tag in (f"{{{lp_ns}}}VariableUsedReference", f"{{{r_ns}}}VariableReference"):
        for vref in elem.findall(f".//{tag}"):
            id_child = vref.find(f"{{{r_ns}}}ID")
            if id_child is not None and id_child.text:
                vid = id_child.text.strip()
                if vid not in seen:
                    seen.add(vid)
                    var_refs.append(vid)
    return DataRelationship(id=dr_id, variable_refs=var_refs)
