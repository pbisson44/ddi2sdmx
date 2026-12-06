"""Publish the reference metadata of a conversion with its DSD.

:func:`metadata_plan` works out what publishing the reference metadata
(:mod:`ddi2sdmx.metadata`) would send, in the form the registry takes:

- **FMR**: the concept scheme, the metadata structure ``DDI_C_MSD`` and
  the metadataflow in SDMX-ML 3.0, then the report as SDMX-JSON.
- **.Stat Suite**: the concept scheme and ``DDI_C_MSD`` in SDMX-ML 2.1,
  a ``METADATA`` annotation on the DSD that names them, then the report
  as SDMX-CSV for its Transfer service.

``DDI_C_MSD`` and its concept scheme stay at version
:data:`~ddi2sdmx.metadata.MSD_VERSION`: an identical copy in the
registry is not sent again (:func:`prune`), and a different one is never
overwritten.

---

Publie les métadonnées de référence d'une conversion avec sa DSD :
:func:`metadata_plan` détermine ce qui serait envoyé, sous la forme que
prend le registre (FMR ou suite .Stat).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.metadata import msd_urn, set_id
from ddi2sdmx.metadata_formats import (
    METADATA_ANNOTATION,
    msd_ml21,
    report_dotstat_csv,
    report_json,
)
from ddi2sdmx.registry.diff import Snapshot, compare
from ddi2sdmx.transform.validate import metadata_json_errors, parse_message

if TYPE_CHECKING:
    from ddi2sdmx import ConversionResult
    from ddi2sdmx.backends.structure import StructureMessage
    from ddi2sdmx.registry import RegistryPlan
    from ddi2sdmx.registry.client import RegistryClient
    from ddi2sdmx.registry.diff import Artefact

__all__ = ["MetadataPlan", "metadata_plan", "prune"]

#: Kinds of maintainable artefact :func:`prune` can take out of a message.
_MAINTAINABLES = frozenset(
    {
        "Codelist",
        "ConceptScheme",
        "DataStructure",
        "Dataflow",
        "MetadataStructure",
        "Metadataflow",
    }
)

#: How the plan names each kind of artefact.
_LABELS = {
    "MetadataStructure": "MSD",
    "ConceptScheme": "Concepts",
    "Metadataflow": "Flow",
}

_STATES = {
    "new": "not in the registry yet; will be added",
    "same": "same in the registry; not sent",
}

_LINKS = {
    "present": "the DSD already names DDI_C_MSD",
    "missing": (
        "the DSD does not name DDI_C_MSD yet; it will be sent again with a "
        "METADATA annotation, and the Dataflow initialised"
    ),
    "with the DSD": "the new DSD version names DDI_C_MSD (METADATA annotation)",
}


@dataclass(slots=True)
class MetadataPlan:
    """What publishing the reference metadata would send.

    Attributes:
        registry: The registry type, ``"fmr"`` or ``"dotstat"``.
        artefacts: ``(kind, artefact, state)`` for the concept scheme,
            the metadata structure and, on FMR, the metadataflow, e.g.
            ``("MetadataStructure", "IE_CSO:DDI_C_MSD(1.0.0)", "new")``.
            The state is ``"new"`` or ``"same"``.
        link: On the .Stat Suite, whether the DSD names the metadata
            structure: ``"present"``, ``"missing"`` or ``"with the DSD"``
            (a new DSD version, sent with the annotation); ``""`` on FMR.
        report_set: The metadata set, e.g. ``"IE_CSO:MDS_LFS(1.0.0)"``.
        target: What the metadata is about, e.g.
            ``"Dataflow IE_CSO:LFS(1.0.0)"``.
        n_values: Attribute occurrences with a value.
        unmapped: DDI paths with no attribute, left out of the report.
        source: What the report documents, e.g. ``"StudyUnit IE:su-1"``.
        format: ``"SDMX-JSON"`` (FMR) or ``"SDMX-CSV"`` (.Stat Suite).
        joined: On the .Stat Suite, the attributes whose texts were joined
            into one value.
        structures: The structure message to send: the artefacts above,
            without those the registry already has; ``b""`` if none.
        report: The report to send, in :attr:`format`; ``b""`` when it
            has no value.

    ---

    Ce que la publication des métadonnées de référence enverrait.
    """

    registry: str
    artefacts: list[tuple[str, str, str]] = field(default_factory=list)
    link: str = ""
    report_set: str = ""
    target: str = ""
    n_values: int = 0
    unmapped: tuple[str, ...] = ()
    source: str = ""
    format: str = ""
    joined: tuple[str, ...] = ()
    structures: bytes = field(default=b"", repr=False)
    report: bytes = field(default=b"", repr=False)

    def lines(self) -> list[str]:
        """The plan as the ``plan --metadata`` command prints it."""
        found = [
            f"{_LABELS[kind]:<9}: {artefact} - {_STATES[state]}"
            for kind, artefact, state in self.artefacts
        ]
        if self.link:
            found.append(f"DSD link : {_LINKS[self.link]}")
        if self.n_values:
            source = f" from {self.source}" if self.source else ""
            how = ", as SDMX-CSV (action R)" if self.format == "SDMX-CSV" else ""
            found.append(
                f"Report   : {self.report_set}, {self.n_values} values{source}, "
                f"for {self.target}{how}"
            )
        else:
            found.append("Report   : no study text to report; nothing sent")
        if self.unmapped:
            found.append(
                f"Unmapped : {len(self.unmapped)} kinds of DDI text (see the warning)"
            )
        if self.joined:
            found.append(
                f"Joined   : {', '.join(self.joined)} (the .Stat Suite holds one "
                "value per attribute)"
            )
        return found

    def to_dict(self) -> dict[str, Any]:
        """The plan as plain data, for JSON."""
        return {
            "artefacts": [
                {"kind": kind, "artefact": artefact, "state": state}
                for kind, artefact, state in self.artefacts
            ],
            "link": self.link or None,
            "report": {
                "set": self.report_set,
                "target": self.target,
                "values": self.n_values,
                "source": self.source,
                "format": self.format,
            },
            "unmapped": list(self.unmapped),
            "joined": list(self.joined),
        }


def metadata_plan(
    registry: RegistryClient, result: ConversionResult, dsd_plan: RegistryPlan
) -> MetadataPlan:
    """Work out what publishing the reference metadata would send.

    Args:
        registry: The registry (FMR or .Stat Suite).
        result: A conversion with reference metadata (``metadata=True``),
            at the version the DSD would be published with.
        dsd_plan: The plan for the DSD, from :func:`ddi2sdmx.registry.plan`.

    Raises:
        Ddi2SdmxError: If the registry has a different copy of an
            artefact at the same version, if on the .Stat Suite the DSD
            names another metadata structure or there is no Dataflow, or
            if the registry cannot be read.

    ---

    Détermine ce que la publication des métadonnées de référence
    enverrait.
    """
    meta, msg = result.metadata, result.structure
    if meta is None or msg is None:  # pragma: no cover - apply and plan set them
        raise Ddi2SdmxError("Convert with metadata=True to publish reference metadata.")
    found = MetadataPlan(
        registry.kind,
        report_set=f"{msg.agency}:{set_id(msg)}({msg.version})",
        target=_target(msg),
        n_values=meta.n_values,
        unmapped=meta.unmapped,
        source=meta.source,
    )
    if registry.kind == "dotstat":
        text, found.joined = report_dotstat_csv(meta, msg)
        found.format = "SDMX-CSV"
        found.report = text.encode("utf-8") if meta.n_values else b""
        structures = msd_ml21(msg)
        found.link = _link_state(registry, msg, dsd_plan)
    elif registry.kind == "fmr":
        found.format = "SDMX-JSON"
        found.report = report_json(meta, msg) or b""
        problems = metadata_json_errors(found.report) if found.report else []
        if problems:  # pragma: no cover - written to fit the schema
            raise Ddi2SdmxError("The SDMX-JSON report is not valid: " + problems[0])
        structures = meta.structure
    else:
        raise Ddi2SdmxError(
            "Reference metadata can be published to fmr and dotstat registries only."
        )
    pairs = registry.held_copies(structures)
    fixed = [
        art
        for art, held in pairs
        if held and art.kind != "Metadataflow" and _differs(art, held)
    ]
    why = (
        "ddi2sdmx never changes DDI_C_MSD or its concepts at version "
        f"{fixed[0].version}, so the registry's copy was changed by hand."
        if fixed
        else ""
    )
    registry.check_overwrite(structures, why, pairs)
    found.artefacts = [
        (art.kind, f"{art.agency}:{art.id}({art.version})", "same" if held else "new")
        for art, held in pairs
    ]
    found.structures = prune(structures, [art.key for art, held in pairs if held])
    return found


def prune(message: bytes, drop: Collection[tuple[str, str, str]]) -> bytes:
    """Take artefacts out of an SDMX-ML structure message.

    Args:
        message: An SDMX-ML 2.1 or 3.0 structure message.
        drop: The artefacts to take out, as ``(kind, agency, id)``, e.g.
            ``("MetadataStructure", "IE_CSO", "DDI_C_MSD")``.

    Returns:
        The message without them, and without the lists they leave
        empty; ``b""`` when no artefact is left.

    ---

    Retire des artefacts d'un message de structure SDMX-ML.
    """
    root = parse_message(message)
    left = 0
    for holder in list(root.iter()):
        before = len(holder)
        for elem in list(holder):
            if not isinstance(elem.tag, str):
                continue
            kind = etree.QName(elem).localname
            if kind not in _MAINTAINABLES or elem.get("id") is None:
                continue
            if (kind, elem.get("agencyID") or "", elem.get("id") or "") in drop:
                holder.remove(elem)
            else:
                left += 1
        emptied = len(holder) < before and not any(
            isinstance(c.tag, str) for c in holder
        )
        if emptied:
            holder.getparent().remove(holder)  # type: ignore[union-attr]
    if not left:
        return b""
    result: bytes = etree.tostring(
        root, pretty_print=True, xml_declaration=True, encoding="UTF-8"
    )
    return result


def _target(msg: StructureMessage) -> str:
    if msg.dataflow_id:
        return f"Dataflow {msg.agency}:{msg.dataflow_id}({msg.version})"
    return f"DSD {msg.agency}:{msg.dsd_id}({msg.version})"


def _differs(art: Artefact, held: Artefact) -> bool:
    return bool(compare(Snapshot({art.key: held}), Snapshot({art.key: art})))


def _link_state(
    registry: RegistryClient, msg: StructureMessage, dsd_plan: RegistryPlan
) -> str:
    """Whether the registry's DSD names ddi2sdmx's metadata structure.

    Raises:
        Ddi2SdmxError: If it names another one.
    """
    if dsd_plan.level != "none":
        return "with the DSD"
    version = dsd_plan.proposed_version
    held = registry.fetch_version("datastructure", msg.agency, version)
    titles = _metadata_links(held, msg.dsd_id) if held else []
    urn = msd_urn(msg.agency)
    others = [title for title in titles if title != urn]
    if others:
        raise Ddi2SdmxError(
            f"The registry's DSD {msg.agency}:{msg.dsd_id}({version}) names another "
            f"metadata structure, {others[0]}. Remove that METADATA annotation in "
            "the .Stat Data Lifecycle Manager, then run apply again."
        )
    return "present" if urn in titles else "missing"


def _metadata_links(data: bytes, dsd_id: str) -> list[str]:
    """The titles of the ``METADATA`` annotations of DSD ``dsd_id``."""
    root = parse_message(data)
    return [
        (note.findtext("{*}AnnotationTitle") or "").strip()
        for dsd in root.iter("{*}DataStructure")
        if dsd.get("id") == dsd_id
        for note in dsd.iter("{*}Annotation")
        if (note.findtext("{*}AnnotationType") or "").strip() == METADATA_ANNOTATION
    ]
