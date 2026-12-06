"""The study documentation of a DDI-L file, as DDI-Codebook paths.

The reference metadata structure of :mod:`ddi2sdmx.metadata` is written
from DDI-Codebook: each attribute is the path of a ``stdyDscr`` or
``docDscr`` element. A DDI-L file says the same things in other places.
:data:`RULES` is the crosswalk: which text of which DDI-L object fills
which Codebook path. Texts with no rule keep a path of their own,
``"{kind}/{path}"`` (e.g. ``"StudyUnit/Purpose"``), which the metadata
structure has no attribute for: they are listed as unmapped.

A file can document several studies. :func:`read_lifecycle_study`
chooses one, as :func:`select_study` explains, and adds the texts of the
objects it uses: its DataCollection, Methodology, ProcessingEvents and
Archive.

---

La documentation d'étude d'un fichier DDI-L, en chemins DDI-Codebook.
:data:`RULES` est la table de correspondance ; les textes sans règle sont
listés comme non mis en correspondance. :func:`select_study` choisit
l'étude décrite quand le fichier en documente plusieurs.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from ddi2sdmx.model import StudyText
from ddi2sdmx.parser.study import StudyLeaf, StudyObject, collect_study_objects

__all__ = [
    "RULES",
    "StudyResult",
    "codebook_path",
    "read_lifecycle_study",
    "select_study",
]

_CIT = "stdyDscr/citation/"
_INFO = "stdyDscr/stdyInfo/"
_COLL = "stdyDscr/method/dataColl/"
_ANLY = "stdyDscr/method/anlyInfo/"
_USE = "stdyDscr/dataAccs/useStmt/"
_DOC = "docDscr/citation/"

_STUDY = ("StudyUnit", "Group")
#: Where access texts sit in an Archive: in its ArchiveSpecific, an
#: Item or a Collection (nested at will), and an Access or DefaultAccess.
_IN_ARCHIVE = r"ArchiveSpecific/(?:(?:Item|Collection)/)*(?:(?:Default)?Access/)?"


def _named(name: str, *parts: str) -> str:
    """``name``, or its text below it (DDI-L 3.2 and 3.3 wrap it)."""
    alternatives = "|".join(f"/{part}" for part in parts)
    return f"{name}(?:{alternatives})?"


def _typed(name: str) -> str:
    """An element, or its description (DDI-L 3.2+; its type code is not)."""
    return _named(name, "Description")


#: The crosswalk: ``(object kinds, path regex, Codebook path)``. A path
#: matches when the regex matches it whole. A reference that matches is
#: replaced by the name of the object it points to.
RULES: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (_STUDY, "Citation/Title", _CIT + "titlStmt/titl"),
    (_STUDY, "Citation/SubTitle", _CIT + "titlStmt/subTitl"),
    (_STUDY, "Citation/AlternateTitle", _CIT + "titlStmt/altTitl"),
    (
        _STUDY,
        _named("Citation/InternationalIdentifier", "IdentifierContent"),
        _CIT + "titlStmt/IDNo",
    ),
    (
        _STUDY,
        _named("Citation/Creator", "CreatorName", "CreatorReference"),
        _CIT + "rspStmt/AuthEnty",
    ),
    (
        _STUDY,
        _named("Citation/Contributor", "ContributorName", "ContributorReference"),
        _CIT + "rspStmt/othId",
    ),
    (
        _STUDY,
        _named("Citation/Publisher", "PublisherName", "PublisherReference"),
        _CIT + "prodStmt/producer",
    ),
    (_STUDY, "Citation/Copyright", _CIT + "prodStmt/copyright"),
    (_STUDY, "Citation/PublicationDate", _CIT + "prodStmt/prodDate"),
    (
        _STUDY,
        "FundingInformation/AgencyOrganizationReference",
        _CIT + "prodStmt/fundAg",
    ),
    (_STUDY, "FundingInformation/GrantNumber", _CIT + "prodStmt/grantNo"),
    (_STUDY, "SeriesStatement/SeriesName", _CIT + "serStmt/serName"),
    (_STUDY, "SeriesStatement/SeriesDescription", _CIT + "serStmt/serInfo"),
    (_STUDY, "Coverage/TopicalCoverage/Keyword", _INFO + "subject/keyword"),
    (_STUDY, "Coverage/TopicalCoverage/Subject", _INFO + "subject/topcClas"),
    (_STUDY, "Abstract", _INFO + "abstract"),
    (
        _STUDY,
        "Coverage/TemporalCoverage/ReferenceDate",
        _INFO + "sumDscr/timePrd",
    ),
    (
        _STUDY,
        # DDI-L 3.2 writes Country, Country_2, Country_3 or Country_N.
        "Coverage/SpatialCoverage/(?:CountryCode|Country(?:_2|_3|_N)?)",
        _INFO + "sumDscr/nation",
    ),
    (_STUDY, "Coverage/SpatialCoverage/Description", _INFO + "sumDscr/geogCover"),
    (_STUDY, "AnalysisUnit|AnalysisUnitsCovered", _INFO + "sumDscr/anlyUnit"),
    (_STUDY, "UniverseReference", _INFO + "sumDscr/universe"),
    (_STUDY, "KindOfData", _INFO + "sumDscr/dataKind"),
    (("DDIInstance",), "Citation/Title", _DOC + "titlStmt/titl"),
    (
        ("DDIInstance",),
        _named("Citation/InternationalIdentifier", "IdentifierContent"),
        _DOC + "titlStmt/IDNo",
    ),
    (
        ("DDIInstance",),
        _named("Citation/Creator", "CreatorName", "CreatorReference"),
        _DOC + "rspStmt/AuthEnty",
    ),
    (
        ("DDIInstance",),
        _named("Citation/Publisher", "PublisherName", "PublisherReference"),
        _DOC + "prodStmt/producer",
    ),
    (("DDIInstance",), "Citation/PublicationDate", _DOC + "prodStmt/prodDate"),
    (
        ("DataCollection",),
        "CollectionEvent/DataCollectionDate",
        _INFO + "sumDscr/collDate",
    ),
    (
        ("DataCollection",),
        "CollectionEvent/DataCollectorOrganizationReference",
        _COLL + "dataCollector",
    ),
    (
        ("DataCollection",),
        "CollectionEvent/DataCollectionFrequency/IntendedFrequency",
        _COLL + "frequenc",
    ),
    (
        ("DataCollection",),
        "CollectionEvent/" + _typed("ModeOfCollection"),
        _COLL + "collMode",
    ),
    (
        ("DataCollection",),
        "CollectionEvent/" + _typed("CollectionSituation"),
        _COLL + "collSitu",
    ),
    (
        ("DataCollection",),
        "CollectionEvent/" + _typed("ActionToMinimizeLosses"),
        _COLL + "actMin",
    ),
    (("Methodology",), _typed("TimeMethod"), _COLL + "timeMeth"),
    (("Methodology",), _typed("SamplingProcedure"), _COLL + "sampProc"),
    (("Methodology",), _typed("DeviationFromSampleDesign"), _COLL + "deviat"),
    (("Methodology",), _typed("WeightingMethodology"), _COLL + "weight"),
    (("ProcessingEvent",), _typed("Weighting"), _COLL + "weight"),
    (
        ("ProcessingEvent",),
        _named("CleaningOperation", "Description"),
        _COLL + "cleanOps",
    ),
    (
        ("ProcessingEvent",),
        "DataAppraisalInformation/"
        + _named("ResponseRate", "Description", "SpecificResponseRate"),
        _ANLY + "respRate",
    ),
    (
        ("ProcessingEvent",),
        "DataAppraisalInformation/SamplingError",
        _ANLY + "EstSmpErr",
    ),
    (
        ("ProcessingEvent",),
        "DataAppraisalInformation/" + _named("OtherAppraisalProcess", "Description"),
        _ANLY + "dataAppr",
    ),
    (
        ("Archive",),
        _IN_ARCHIVE + "LocationInArchive",
        "stdyDscr/dataAccs/setAvail/accsPlac",
    ),
    (
        ("Archive",),
        _IN_ARCHIVE + "AvailabilityStatus",
        "stdyDscr/dataAccs/setAvail/avlStatus",
    ),
    (("Archive",), _IN_ARCHIVE + "ConfidentialityStatement", _USE + "confDec"),
    (
        ("Archive",),
        _IN_ARCHIVE + _named("AccessPermission", "Statement"),
        _USE + "specPerm",
    ),
    (("Archive",), _IN_ARCHIVE + "Restrictions", _USE + "restrctn"),
    (("Archive",), _IN_ARCHIVE + "CitationRequirement", _USE + "citReq"),
    (("Archive",), _IN_ARCHIVE + "AccessConditions", _USE + "conditions"),
    (("Archive",), _IN_ARCHIVE + "Disclaimer", _USE + "disclaimer"),
    (
        ("Archive",),
        _IN_ARCHIVE + "ContactOrganizationReference",
        "stdyDscr/citation/distStmt/contact",
    ),
    (
        ("Archive",),
        "ArchiveSpecific/ArchiveOrganizationReference",
        "stdyDscr/citation/distStmt/distrbtr",
    ),
)

#: The objects each kind of object brings its texts from.
_FOLLOW: dict[str, frozenset[str]] = {
    "StudyUnit": frozenset({"DataCollection", "Archive"}),
    "Group": frozenset({"DataCollection", "Archive"}),
    "DataCollection": frozenset(
        {"Methodology", "ProcessingEventScheme", "ProcessingEvent"}
    ),
    "ProcessingEventScheme": frozenset({"ProcessingEvent"}),
}

#: The texts that name an object a reference points to, best first.
_NAMES: dict[str, tuple[str, ...]] = {
    "Organization": (r"(?:OrganizationIdentification/)?OrganizationName",),
    "Universe": (r"Description|HumanReadable", "Label", "UniverseName"),
}

#: Unmapped texts below these are listed once, by the element's name.
_COLLAPSED = frozenset({"OtherMaterial", "Note", "QualityStatement", "Embargo"})


@dataclass(slots=True)
class StudyResult:
    """The study documentation read from a DDI-L file.

    Attributes:
        texts: The texts, with DDI-Codebook paths where the crosswalk
            has one, in the order they are reported.
        source: The object documented, e.g. ``"StudyUnit IE_CSO:su-2025"``;
            ``""`` when none was chosen.
        notes: What the caller should be told, e.g. that no study could
            be chosen.

    ---

    La documentation d'étude lue d'un fichier DDI-L : les textes, l'objet
    documenté et les remarques à signaler.
    """

    texts: list[StudyText] = field(default_factory=list)
    source: str = ""
    notes: list[str] = field(default_factory=list)


def read_lifecycle_study(
    path: Path, version: str, wave: tuple[str, str] | None = None
) -> StudyResult:
    """Read the study documentation of a DDI-L file.

    Args:
        path: The DDI-L file.
        version: Its DDI-L version, e.g. ``"3.3"``.
        wave: The ``(agency, id)`` of the PhysicalInstance converted,
            when one is: its StudyUnit is documented.

    Raises:
        Ddi2SdmxError: If the file cannot be read, or holds more objects
            than the active limit.

    ---

    Lit la documentation d'étude d'un fichier DDI-L.
    """
    return select_study(collect_study_objects(path, version), path.name, wave)


def select_study(
    objects: list[StudyObject], source: str, wave: tuple[str, str] | None
) -> StudyResult:
    """Choose the study to document and gather its texts.

    The study is, in order:

    1. when a wave is known, the StudyUnit that holds it or points to it
       (the first, with a note, if several do);
    2. the file's only Group;
    3. the StudyUnit or Group its ``TopLevelReference`` names;
    4. its only StudyUnit.

    Otherwise the result has no texts and a note says why. The texts of
    the study come first, with those of its DataCollection, Methodology,
    ProcessingEvents and Archive. A StudyUnit's Group, or a Group's
    StudyUnits, fill in the paths the study lacks; the DDIInstance's
    citation gives the ``docDscr`` paths. Only the study and the objects
    it uses list unmapped texts.

    ---

    Choisit l'étude à documenter et rassemble ses textes.
    """
    index = _Index(objects)
    primary, notes = _primary(index, source, wave)
    if primary is None:
        return StudyResult(notes=notes)
    texts, unmapped = index.texts(primary)
    have = {t.path for t in texts}
    for other in index.secondaries(primary):
        texts += [t for t in index.texts(other)[0] if t.path not in have]
    for instance in index.of_kind("DDIInstance"):
        texts += index.texts(instance)[0]
    return StudyResult(_unique(texts + unmapped), _name(primary), notes)


def _primary(
    index: _Index, source: str, wave: tuple[str, str] | None
) -> tuple[StudyObject | None, list[str]]:
    studies = index.of_kind("StudyUnit")
    if wave is not None:
        holders = [s for s in studies if index.holds(s, wave)]
        if len(holders) > 1:
            names = ", ".join(s.id for s in holders)
            note = (
                f"{len(holders)} StudyUnits of {source} hold wave {wave[1]} "
                f"({names}); the metadata report documents the first."
            )
            return holders[0], [note]
        if holders:
            return holders[0], []
    groups = index.of_kind("Group")
    top = index.top_level()
    if len(groups) == 1:
        return groups[0], []
    if top is not None:
        return top, []
    if len(studies) == 1:
        return studies[0], []
    return None, [_no_study(source, studies)]


def _no_study(source: str, studies: list[StudyObject]) -> str:
    if not studies:
        return f"{source} has no StudyUnit or Group: the metadata report is empty."
    names = ", ".join(s.id for s in studies[:5])
    more = ", ..." if len(studies) > 5 else ""
    return (
        f"{source} documents {len(studies)} studies (StudyUnit {names}{more}) "
        "and no Group ties them together: the metadata report is empty. "
        "Choose a wave with --physical-instance (physical_instance=...)."
    )


def _name(obj: StudyObject) -> str:
    return f"{obj.kind} {obj.agency}:{obj.id}" if obj.agency else f"{obj.kind} {obj.id}"


def _unique(texts: Iterable[StudyText]) -> list[StudyText]:
    """Drop exact repeats of a text: same path, language and text."""
    seen: set[tuple[str, str, str]] = set()
    out = []
    for t in texts:
        key = (t.path, t.lang, t.text)
        if key not in seen:
            seen.add(key)
            out.append(t)
    return out


@cache
def _compiled(kind: str) -> tuple[tuple[re.Pattern[str], str], ...]:
    return tuple(
        (re.compile(pattern), target)
        for kinds, pattern, target in RULES
        if kind in kinds
    )


def codebook_path(kind: str, path: str) -> str | None:
    """The DDI-Codebook path of a text of a ``kind`` object, or ``None``."""
    for pattern, target in _compiled(kind):
        if pattern.fullmatch(path):
            return target
    return None


def _unmapped(kind: str, path: str) -> str:
    head = path.split("/", 1)[0]
    return f"{kind}/{head if head in _COLLAPSED else path}"


class _Index:
    """The objects read, found by ID, and the links between them."""

    def __init__(self, objects: list[StudyObject]) -> None:
        self.objects = objects
        self.by_id: dict[str, list[StudyObject]] = {}
        for obj in objects:
            self.by_id.setdefault(obj.id, []).append(obj)

    def of_kind(self, kind: str) -> list[StudyObject]:
        """The objects of one kind, in file order."""
        return sorted((o for o in self.objects if o.kind == kind), key=_line)

    def find(self, ref: tuple[str, str]) -> StudyObject | None:
        """The object a reference points to, or ``None``.

        It has the same ID, and the same agency when both have one.
        ``TypeOfObject`` is not trusted: some tools write a wrong one.
        """
        agency, ident = ref
        for obj in self.by_id.get(ident, ()):
            if not agency or not obj.agency or obj.agency == agency:
                return obj
        return None

    def linked(self, obj: StudyObject) -> Iterator[StudyObject]:
        """The objects ``obj`` contains or points to."""
        for kind, agency, ident in obj.contains:
            found = self.find((agency, ident))
            if found is not None and found.kind == kind:
                yield found
        for leaf in obj.leaves:
            if leaf.ref is not None:
                found = self.find(leaf.ref)
                if found is not None:
                    yield found

    def holds(self, study: StudyObject, wave: tuple[str, str]) -> bool:
        """Does ``study`` contain or point to the PhysicalInstance ``wave``?"""
        return any(
            o.kind == "PhysicalInstance" and _same(o, wave) for o in self.linked(study)
        ) or any(
            leaf.ref is not None
            and leaf.path == "PhysicalInstanceReference"
            and _same_ref(leaf.ref, wave)
            for leaf in study.leaves
        )

    def top_level(self) -> StudyObject | None:
        """The StudyUnit or Group a FragmentInstance names first."""
        for instance in self.of_kind("FragmentInstance"):
            for leaf in instance.leaves:
                found = self.find(leaf.ref) if leaf.ref else None
                if found is not None and found.kind in _STUDY:
                    return found
        return None

    def secondaries(self, primary: StudyObject) -> list[StudyObject]:
        """A StudyUnit's Groups, or a Group's StudyUnits."""
        if primary.kind == "Group":
            return [o for o in self.linked(primary) if o.kind == "StudyUnit"]
        return [
            g
            for g in self.of_kind("Group")
            if any(o is primary for o in self.linked(g))
        ]

    def used(self, obj: StudyObject) -> list[StudyObject]:
        """``obj`` and the objects whose texts it brings, once each."""
        order = [obj]
        for current in order:
            for found in self.linked(current):
                if found.kind in _FOLLOW.get(current.kind, ()) and not any(
                    found is o for o in order
                ):
                    order.append(found)
        return order

    def texts(self, obj: StudyObject) -> tuple[list[StudyText], list[StudyText]]:
        """The mapped and unmapped texts of ``obj`` and the objects it uses."""
        mapped: list[StudyText] = []
        unmapped: list[StudyText] = []
        for current in self.used(obj):
            for leaf in current.leaves:
                target = codebook_path(current.kind, leaf.path)
                if leaf.ref is None and target is not None:
                    mapped.append(StudyText(target, leaf.lang, leaf.text, leaf.line))
                elif leaf.ref is None:
                    path = _unmapped(current.kind, leaf.path)
                    unmapped.append(StudyText(path, leaf.lang, leaf.text, leaf.line))
                elif target is not None:
                    self._named(current.kind, leaf, target, mapped, unmapped)
        return mapped, unmapped

    def _named(
        self,
        kind: str,
        leaf: StudyLeaf,
        target: str,
        mapped: list[StudyText],
        unmapped: list[StudyText],
    ) -> None:
        """Replace a reference by the name of what it points to."""
        ref = leaf.ref or ("", "")
        found = self.find(ref)
        names = _names_of(found) if found is not None else []
        if not names:
            path = f"{kind}/{leaf.path} (unresolved)"
            unmapped.append(StudyText(path, "", ref[1], leaf.line))
        mapped += [StudyText(target, n.lang, n.text, n.line) for n in names]


def _names_of(obj: StudyObject) -> list[StudyText]:
    for pattern in _NAMES.get(obj.kind, ()):
        found = [
            StudyText("", leaf.lang, leaf.text, leaf.line)
            for leaf in obj.leaves
            if leaf.ref is None and re.fullmatch(pattern, leaf.path)
        ]
        if found:
            return found
    return []


def _line(obj: StudyObject) -> int:
    return obj.line


def _same(obj: StudyObject, ref: tuple[str, str]) -> bool:
    return _same_ref((obj.agency, obj.id), ref)


def _same_ref(a: tuple[str, str], b: tuple[str, str]) -> bool:
    return a[1] == b[1] and (not a[0] or not b[0] or a[0] == b[0])
