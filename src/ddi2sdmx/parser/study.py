"""Read the study documentation of a DDI-L file in one streaming pass.

DDI-Lifecycle spreads what DDI-Codebook keeps in ``stdyDscr`` over
several objects: the StudyUnit (or Group) holds the citation, abstract
and coverage, its DataCollection the collection events, a Methodology the
sampling, a ProcessingEvent the weighting, an Archive the access rules.
:func:`collect_study_objects` reads those objects, and the Universes and
Organizations they name, as :class:`StudyObject` values: their texts by
path, the references they make and the objects nested in them.

The pass keeps only the children of each object that can carry its
documentation, and frees every other element once read: a
``LogicalProduct`` with thousands of variables costs no memory. It does
not use :func:`~ddi2sdmx.parser.fragments.iter_objects`, which yields only
the outermost match: in a ``DDIInstance`` that would hold every variable
of the study at once.

---

Lit la documentation d'étude d'un fichier DDI-L en une seule passe : les
textes de la StudyUnit (ou du Group), de sa DataCollection, de sa
Methodology, de ses ProcessingEvents et de son Archive, et les Universes
et Organizations qu'ils nomment. Les autres éléments sont libérés dès
leur lecture.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import count_object
from ddi2sdmx.parser.fragments import (
    elem_id,
    inherited_agency,
    local_name,
    safe_iterparse,
    source_line,
)

__all__: list[str] = []  # internal module: nothing here is public API

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

#: The objects read, by the DDI-L module (namespace) they belong to.
_KINDS: dict[str, tuple[str, ...]] = {
    "studyunit": ("StudyUnit",),
    "group": ("Group",),
    "datacollection": (
        "DataCollection",
        "Methodology",
        "ProcessingEventScheme",
        "ProcessingEvent",
    ),
    "conceptualcomponent": ("Universe",),
    "archive": ("Archive", "Organization"),
    "physicalinstance": ("PhysicalInstance",),
    "instance": ("DDIInstance", "FragmentInstance"),
}

_STUDY_KEEP = frozenset(
    {
        "Citation",
        "Abstract",
        "Purpose",
        "UniverseReference",
        "SeriesStatement",
        "FundingInformation",
        "Coverage",
        "AnalysisUnit",
        "AnalysisUnitsCovered",
        "KindOfData",
        "OtherMaterial",
        "Note",
        "Embargo",
        "TypeOfStudyUnit",
        "TypeOfGroup",
        "DataCollectionReference",
        "PhysicalInstanceReference",
        "ArchiveReference",
        "StudyUnitReference",
    }
)

#: The children of each object that can document the study; ``None``
#: keeps them all. Identifying children (ID, Agency...) are always kept.
_KEEP: dict[str, frozenset[str] | None] = {
    "DDIInstance": frozenset({"Citation"}),
    "FragmentInstance": frozenset({"TopLevelReference"}),
    "StudyUnit": _STUDY_KEEP,
    "Group": _STUDY_KEEP,
    "DataCollection": frozenset(
        {
            "DataCollectionModuleName",
            "Label",
            "Description",
            "Coverage",
            "OtherMaterial",
            "Note",
            "CollectionEvent",
            "MethodologyReference",
            "ProcessingEventSchemeReference",
        }
    ),
    "Archive": frozenset(
        {"ArchiveModuleName", "Label", "Description", "ArchiveSpecific"}
    ),
    "ProcessingEventScheme": frozenset({"ProcessingEventReference"}),
    "PhysicalInstance": frozenset(),
    "Methodology": None,
    "ProcessingEvent": None,
    "Universe": None,
    "Organization": None,
}

#: Children that identify an object rather than describe it.
_IDENTITY = frozenset(
    {
        "URN",
        "Agency",
        "ID",
        "Version",
        "UserID",
        "UserAttributePair",
        "VersionResponsibility",
        "VersionRationale",
        "BasedOnObject",
        "MaintainableObject",
        "TypeOfObject",
    }
)
#: Children left out of the texts: identifiers, and date parts with no
#: Codebook counterpart.
_SKIP = _IDENTITY | {
    "HistoricalDate",
    "HistoricalStartDate",
    "HistoricalEndDate",
    "Cycle",
}
#: The children that hold one language of a text.
_TEXT_PARTS = frozenset({"String", "Content"})
#: Date parts, and what comes before their value, as in DDI-Codebook.
_DATES = {"SimpleDate": "", "StartDate": "start: ", "EndDate": "end: "}

_STRING = etree.XPath("string()")


@dataclass(slots=True)
class StudyLeaf:
    """One text of an object, or one reference it makes.

    Attributes:
        path: Local names from below the object, e.g. ``"Citation/Title"``.
        lang: The text's ``xml:lang``, or its nearest ancestor's, or ``""``.
        text: The text, whitespace collapsed; ``""`` for a reference.
        line: Line of the source file where it starts.
        ref: For a reference, the ``(agency, id)`` it points to.
    """

    path: str
    lang: str
    text: str
    line: int = 0
    ref: tuple[str, str] | None = None


@dataclass(slots=True)
class StudyObject:
    """A DDI-L object that documents the study, as read.

    Attributes:
        kind: Its local name, e.g. ``"StudyUnit"``.
        id: Its ID.
        agency: Its agency, inherited in DDI-L 3.1.
        line: Line of the source file where it starts.
        leaves: Its texts and references, in file order.
        contains: The ``(kind, agency, id)`` of the objects read inside it.
    """

    kind: str
    id: str
    agency: str
    line: int = 0
    leaves: list[StudyLeaf] = field(default_factory=list)
    contains: list[tuple[str, str, str]] = field(default_factory=list)


@dataclass(slots=True)
class _Frame:
    """What the pass does with an open element."""

    keep: Callable[[str], bool] | None
    """For an object: which children it keeps. ``None`` otherwise."""
    kept: bool = False
    """``True`` inside a kept child: nothing below is freed."""
    kind: str = ""
    contains: list[tuple[str, str, str]] = field(default_factory=list)


_KEPT = _Frame(None, kept=True)
_DROPPED = _Frame(None)


def collect_study_objects(path: Path, version: str) -> list[StudyObject]:
    """Read every object of ``path`` that can document the study.

    Args:
        path: A DDI-L file, a DDIInstance or a FragmentInstance.
        version: Its DDI-L version, e.g. ``"3.3"``.

    Returns:
        The objects, in the order they end in the file (nested ones
        first).

    Raises:
        Ddi2SdmxError: If the file is not well-formed XML, or holds more
            objects than the active limit.
    """
    tags = _study_tags(version)
    r_ns = f"ddi:reusable:{version.replace('.', '_')}"
    found: list[StudyObject] = []
    stack: list[_Frame] = []
    try:
        with open(path, "rb") as fh:
            for event, elem in safe_iterparse(fh, events=("start", "end")):
                if event == "start":
                    stack.append(_open(str(elem.tag), stack, tags))
                    continue
                frame = stack.pop()
                if frame.kept:
                    continue
                if frame.kind:
                    found.append(_finish(elem, frame, r_ns))
                    _tell_parent(stack, found[-1])
                _free(elem, stack)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(
            f"Could not parse {path} — is it a valid XML file? ({exc})"
        ) from exc
    return found


def _study_tags(version: str) -> dict[str, str]:
    """The Clark tags of the objects read, mapped to their kind."""
    v = version.replace(".", "_")
    return {
        f"{{ddi:{module}:{v}}}{name}": name
        for module, names in _KINDS.items()
        for name in names
    }


def _open(tag: str, stack: list[_Frame], tags: dict[str, str]) -> _Frame:
    """The frame of an element that starts: an object, kept or dropped."""
    kind = tags.get(tag)
    if kind is not None:
        wanted = _KEEP[kind]
        return _Frame(_keeper(wanted), kind=kind)
    parent = stack[-1] if stack else _DROPPED
    if parent.kept:
        return _KEPT
    if parent.keep is not None and parent.keep(local_name(tag)):
        return _KEPT
    return _DROPPED


def _keeper(wanted: frozenset[str] | None) -> Callable[[str], bool]:
    if wanted is None:
        return lambda _name: True
    return lambda name: name in _IDENTITY or name in wanted


def _finish(elem: etree._Element, frame: _Frame, r_ns: str) -> StudyObject:
    """Turn an object that ended into a StudyObject."""
    count_object()
    lang = _inherited_lang(elem)
    leaves: list[StudyLeaf] = []
    keep = frame.keep or _keeper(None)
    for child in _described(elem):
        name = local_name(str(child.tag))
        if keep(name):
            _walk(child, name, lang, leaves)
    return StudyObject(
        frame.kind,
        elem_id(elem, r_ns),
        inherited_agency(elem, r_ns),
        source_line(elem),
        leaves,
        frame.contains,
    )


def _tell_parent(stack: list[_Frame], obj: StudyObject) -> None:
    """Record ``obj`` in the nearest object it sits in."""
    for frame in reversed(stack):
        if frame.kind:
            frame.contains.append((obj.kind, obj.agency, obj.id))
            return


def _free(elem: etree._Element, stack: list[_Frame]) -> None:
    """Free an element read, and its earlier siblings its parent drops.

    Inside a kept child nothing is removed; ``Agency`` is never removed,
    as the objects after it may inherit it.
    """
    elem.clear()
    parent = elem.getparent()
    holder = stack[-1] if stack else _DROPPED
    if parent is None or holder.kept:
        return
    keep = holder.keep or (lambda name: name == "Agency")
    prev = elem.getprevious()
    while prev is not None:
        before = prev.getprevious()
        if not (isinstance(prev.tag, str) and keep(local_name(prev.tag))):
            parent.remove(prev)
        prev = before


def _inherited_lang(elem: etree._Element) -> str:
    node: etree._Element | None = elem
    while node is not None:
        lang = node.get(_XML_LANG)
        if lang:
            return str(lang)
        node = node.getparent()
    return ""


def _described(elem: etree._Element) -> list[etree._Element]:
    """The DDI children of ``elem`` that may describe something.

    XHTML in a structured string is not a child here: it is part of the
    text.
    """
    return [
        child
        for child in elem
        if isinstance(child.tag, str)
        and child.tag.startswith("{ddi:")
        and local_name(child.tag) not in _SKIP
    ]


def _walk(elem: etree._Element, path: str, lang: str, out: list[StudyLeaf]) -> None:
    """Add the texts and references found at and below ``elem``."""
    lang = elem.get(_XML_LANG) or lang
    if path.endswith("Reference"):
        ref = _reference(elem)
        if ref is not None:
            out.append(StudyLeaf(path, "", "", source_line(elem), ref))
        return
    children = _described(elem)
    if not children:
        _add(out, path, lang, elem)
        return
    for child in children:
        name = local_name(str(child.tag))
        if name in _TEXT_PARTS:
            _add(out, path, child.get(_XML_LANG) or lang, child)
        elif name in _DATES:
            _add(out, path, lang, child, _DATES[name])
        else:
            _walk(child, f"{path}/{name}", lang, out)


def _add(
    out: list[StudyLeaf], path: str, lang: str, elem: etree._Element, prefix: str = ""
) -> None:
    text = " ".join(str(_STRING(elem)).split())
    if text:
        out.append(StudyLeaf(path, lang, prefix + text, source_line(elem)))


def _reference(elem: etree._Element) -> tuple[str, str] | None:
    """The ``(agency, id)`` a reference points to, or ``None``.

    DDI-L 3.1 names the agency ``IdentifyingAgency``; any version may
    give a URN, ``urn:ddi:agency:id:version``, instead.
    """
    parts = {
        local_name(child.tag): (child.text or "").strip()
        for child in elem
        if isinstance(child.tag, str)
    }
    ident = parts.get("ID", "")
    agency = parts.get("Agency") or parts.get("IdentifyingAgency", "")
    urn = parts.get("URN", "").split(":")
    if not ident and len(urn) >= 4 and urn[0].lower() == "urn":
        agency, ident = urn[2], urn[3]
    return (agency, ident) if ident else None
