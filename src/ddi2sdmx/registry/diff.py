"""Compare two structure messages and work out the version bump.

:func:`snapshot` reads an SDMX-ML 3.0 or 2.1 structure message into a
format-neutral :class:`Snapshot`; :func:`compare` lists what changed
between the registry's version and the new one, and rates each change
by SDMX 3.0 semantic versioning:

- **major**: something a data provider or user relies on goes away or
  changes meaning: a code, concept or component is removed; a
  component's role, representation, concept or position changes; a
  dimension or the time dimension is added (the series key changes); a
  Dataflow points at another DSD.
- **minor**: something is added without breaking anything: a code, a
  concept, an attribute, a whole new artefact; a code moves in the
  hierarchy.
- **patch**: only names or descriptions change.

Metadata structures and metadataflows are read too, so that ddi2sdmx's
fixed metadata structure can be checked against the registry's copy: an
attribute's parent, ``maxOccurs``, presentational flag and concept are
compared; its metadata targets are not, since SDMX 2.1 needs one and
3.0 has none.

Artefacts are matched by type, agency and ID, ignoring their version.

---

Compare deux messages de structure et détermine l'incrément de version
selon le versionnage sémantique de SDMX 3.0 (majeur, mineur, correctif).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.transform.validate import parse_message

__all__ = [
    "Artefact",
    "Change",
    "Item",
    "Snapshot",
    "bump",
    "compare",
    "level_of",
    "snapshot",
]

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_LEVELS = ("none", "patch", "minor", "major")
# Adding a component with one of these roles changes the series key.
_KEY_ROLES = (("dimension",), ("time dimension",))


@dataclass(frozen=True, slots=True)
class Item:
    """A code, concept, component or metadata attribute inside an artefact.

    Attributes:
        names: Name by language.
        descriptions: Description by language.
        detail: What else matters for versioning: a code's parent, a
            component's ``(role, representation, position, concept)``, or
            a metadata attribute's ``(parent, maxOccurs, presentational,
            concept)``; the concept as ``AGENCY:SCHEME.ID`` without its
            version.
    """

    names: tuple[tuple[str, str], ...] = ()
    descriptions: tuple[tuple[str, str], ...] = ()
    detail: tuple[str, ...] = ()


@dataclass(slots=True)
class Artefact:
    """A maintainable artefact, such as a codelist, DSD or metadata structure."""

    kind: str
    agency: str
    id: str
    version: str
    names: tuple[tuple[str, str], ...] = ()
    items: dict[str, Item] = field(default_factory=dict)

    @property
    def key(self) -> tuple[str, str, str]:
        """Type, agency and ID: how artefacts are matched across versions."""
        return (self.kind, self.agency, self.id)

    def __str__(self) -> str:
        """The artefact's key, ``Kind AGENCY:ID(VERSION)``."""
        return f"{self.kind} {self.agency}:{self.id}({self.version})"


@dataclass(slots=True)
class Snapshot:
    """Every artefact in a message, by :attr:`Artefact.key`."""

    artefacts: dict[tuple[str, str, str], Artefact] = field(default_factory=dict)

    def find(self, kind: str, agency: str, artefact_id: str) -> Artefact | None:
        """Return the artefact with that type, agency and ID, if present."""
        return self.artefacts.get((kind, agency, artefact_id))


@dataclass(frozen=True, slots=True)
class Change:
    """One difference and how much it matters.

    Attributes:
        level: ``"major"``, ``"minor"`` or ``"patch"``.
        artefact: The artefact it is in, e.g. ``"Codelist IE:CL_SEX"``.
        what: What changed, in a few words.
    """

    level: str
    artefact: str
    what: str

    def __str__(self) -> str:
        """The change as one line of the ``plan`` report."""
        return f"{self.level:5}  {self.artefact}: {self.what}"


def snapshot(data: bytes) -> Snapshot:
    """Read an SDMX-ML 3.0 or 2.1 structure message.

    Raises:
        Ddi2SdmxError: If the message is not XML or not SDMX-ML 2.1/3.0.

    ---

    Lit un message de structure SDMX-ML 3.0 ou 2.1.
    """
    try:
        root = parse_message(data)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(f"The registry answer is not XML: {exc}") from exc
    structure_ns = _structure_ns(root)
    if structure_ns is None:
        raise Ddi2SdmxError(
            "The registry answer is not an SDMX-ML 2.1 or 3.0 structure message."
        )
    v21 = "v2_1" in structure_ns
    s = f"{{{structure_ns}}}"
    snap = Snapshot()
    for kind, read in _READERS.items():
        for elem in root.iter(f"{s}{kind}"):
            art = Artefact(
                kind,
                elem.get("agencyID") or "",
                elem.get("id") or "",
                elem.get("version") or "1.0",
                _texts(elem, "Name"),
                read(elem, s, v21),
            )
            snap.artefacts[art.key] = art
    return snap


def _codelist_items(cl: etree._Element, s: str, v21: bool = False) -> dict[str, Item]:
    """Each code of ``cl``: names, descriptions and parent."""
    items = {}
    for code in cl.findall(f"{s}Code"):
        parent = code.find(f"{s}Parent")
        parent_id = ""
        if parent is not None:
            ref = parent.find("Ref")
            parent_id = (
                (ref.get("id") or "")
                if ref is not None
                else ((parent.text or "").strip())
            )
        items[code.get("id") or ""] = Item(
            _texts(code, "Name"), _texts(code, "Description"), (parent_id,)
        )
    return items


def _dsd_items(dsd: etree._Element, s: str, v21: bool) -> dict[str, Item]:
    """Each component of ``dsd``: role, representation, position, concept."""
    items: dict[str, Item] = {}
    comps = dsd.find(f"{s}DataStructureComponents")
    if comps is None:
        return items

    def add(elem: etree._Element, role: str, rep: str, position: str) -> None:
        items[elem.get("id") or ""] = Item(
            detail=(role, rep, position, _concept(elem, s, v21))
        )

    dims = comps.find(f"{s}DimensionList")
    if dims is not None:
        for position, dim in enumerate(dims.findall(f"{s}Dimension"), start=1):
            add(dim, "dimension", _representation(dim, s, v21), str(position))
        for time_dim in dims.findall(f"{s}TimeDimension"):
            add(time_dim, "time dimension", "time", "")
    for attr in comps.iterfind(f"{s}AttributeList/{s}Attribute"):
        add(attr, "attribute", _representation(attr, s, v21), "")
    measure_tag = "PrimaryMeasure" if v21 else "Measure"
    for measure in comps.iterfind(f"{s}MeasureList/{s}{measure_tag}"):
        add(measure, "measure", "", "")
    return items


def _scheme_items(cs: etree._Element, s: str, v21: bool = False) -> dict[str, Item]:
    """Each concept of ``cs``: names and descriptions."""
    return {
        c.get("id") or "": Item(_texts(c, "Name"), _texts(c, "Description"))
        for c in cs.findall(f"{s}Concept")
    }


def _flow_items(flow: etree._Element, s: str, v21: bool = False) -> dict[str, Item]:
    """What a Dataflow or metadataflow points at."""
    return {"structure": Item(detail=(_dataflow_target(flow, s),))}


def _msd_items(msd: etree._Element, s: str, v21: bool) -> dict[str, Item]:
    """Each metadata attribute of ``msd``: parent, repeats, role, concept.

    SDMX-ML 3.0 lists them under ``MetadataAttributeList``, 2.1 under
    each ``ReportStructure``; either way they nest under their parents.
    """
    items: dict[str, Item] = {}
    for attr in msd.iter(f"{s}MetadataAttribute"):
        parent = attr.getparent()
        is_attr = parent is not None and parent.tag == f"{s}MetadataAttribute"
        items[attr.get("id") or ""] = Item(
            detail=(
                (parent.get("id") or "") if is_attr and parent is not None else "",
                attr.get("maxOccurs") or "1",
                attr.get("isPresentational") or "false",
                _concept(attr, s, v21),
            )
        )
    return items


#: How to read the items of each kind of artefact, in the order read.
_READERS: dict[str, Callable[[etree._Element, str, bool], dict[str, Item]]] = {
    "Codelist": _codelist_items,
    "ConceptScheme": _scheme_items,
    "DataStructure": _dsd_items,
    "Dataflow": _flow_items,
    "MetadataStructure": _msd_items,
    "Metadataflow": _flow_items,
}


def _concept(elem: etree._Element, s: str, v21: bool) -> str:
    """The component's concept as ``AGENCY:SCHEME.ID``, without the version.

    The version is left out so that a concept scheme moving to a new
    version is not, on its own, a change of meaning.
    """
    identity = elem.find(f"{s}ConceptIdentity")
    if identity is None:
        return ""
    ref = identity.find("Ref")
    if ref is not None:
        return (
            f"{ref.get('agencyID')}:{ref.get('maintainableParentID')}.{ref.get('id')}"
        )
    body = (identity.text or "").strip().split("=", 1)[-1]
    scheme, _, rest = body.partition("(")
    return f"{scheme}.{rest.partition(').')[2]}" if rest else body


def _dataflow_target(df: etree._Element, s: str) -> str:
    """``AGENCY:ID`` of the DSD a Dataflow points at, or ``""``."""
    structure = df.find(f"{s}Structure")
    if structure is None:
        return ""
    ref = structure.find("Ref")
    if ref is not None:
        return f"{ref.get('agencyID')}:{ref.get('id')}"
    return _urn_target(structure.text or "")


def compare(old: Snapshot, new: Snapshot) -> list[Change]:
    """List what changed from ``old`` (the registry) to ``new``.

    Only artefacts in ``new`` are considered: ddi2sdmx publishes, it
    never deletes.

    ---

    Liste ce qui a changé de ``old`` (le registre) à ``new``.
    """
    changes: list[Change] = []
    for key, art in new.artefacts.items():
        label = f"{art.kind} {art.agency}:{art.id}"
        before = old.artefacts.get(key)
        if before is None:
            changes.append(Change("minor", label, "new artefact"))
            continue

        def note(level: str, what: str, label: str = label) -> None:
            changes.append(Change(level, label, what))

        if before.names != art.names:
            note("patch", "name changed")
        for level, what in _item_changes(art, before):
            note(level, what)
    order = {level: i for i, level in enumerate(reversed(_LEVELS))}
    return sorted(changes, key=lambda c: (order[c.level], c.artefact, c.what))


def _item_changes(art: Artefact, before: Artefact) -> list[tuple[str, str]]:
    """``(level, what)`` for each code, concept or component that changed."""
    found = [
        ("major", f"{_item_word(art.kind, before.items[item_id])} {item_id!r} removed")
        for item_id in before.items.keys() - art.items.keys()
    ]
    for item_id, item in art.items.items():
        old_item = before.items.get(item_id)
        word = _item_word(art.kind, item)
        if old_item is None:
            key_role = art.kind == "DataStructure" and item.detail[:1] in _KEY_ROLES
            found.append(
                ("major" if key_role else "minor", f"{word} {item_id!r} added")
            )
            continue
        if old_item.detail != item.detail:
            found += _detail_changes(art.kind, word, item_id, old_item, item)
        if (old_item.names, old_item.descriptions) != (item.names, item.descriptions):
            found.append(("patch", f"{word} {item_id!r}: name or description changed"))
    return found


def level_of(changes: list[Change]) -> str:
    """The highest level among ``changes``: major, minor, patch or none."""
    return max((c.level for c in changes), key=_LEVELS.index, default="none")


def bump(version: str, level: str) -> str:
    """Return ``version`` raised by ``level``.

    ``"1.2.3"`` gives ``"2.0.0"``, ``"1.3.0"`` or ``"1.2.4"``; a two-part
    SDMX 2.1 version ``"1.0"`` is read as ``"1.0.0"``. ``"none"`` keeps
    the version.

    Raises:
        Ddi2SdmxError: If the version is not made of numbers.

    ---

    Retourne ``version`` augmentée de ``level``.
    """
    if level == "none":
        return version
    try:
        parts = [int(p) for p in version.split(".")]
    except ValueError:
        raise Ddi2SdmxError(
            f"Cannot raise version {version!r}: SDMX versions are numbers like 1.0.0."
        ) from None
    major, minor, patch = ([*parts, 0, 0, 0])[:3]
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _structure_ns(root: etree._Element) -> str | None:
    for uri in (root.nsmap or {}).values():
        if (
            uri
            and uri.startswith("http://www.sdmx.org/resources/sdmxml/schemas/v")
            and uri.endswith("/structure")
            and ("v3_0" in uri or "v2_1" in uri)
        ):
            return str(uri)
    for elem in root.iter():
        tag = elem.tag
        if isinstance(tag, str) and "/schemas/v" in tag and "/structure}" in tag:
            uri = tag[1 : tag.index("}")]
            if "v3_0" in uri or "v2_1" in uri:
                return uri
    return None


def _texts(elem: etree._Element, local: str) -> tuple[tuple[str, str], ...]:
    found = [
        ((child.get(_XML_LANG) or "").lower(), (child.text or "").strip())
        for child in elem
        if isinstance(child.tag, str) and etree.QName(child).localname == local
    ]
    return tuple(sorted(found))


def _representation(elem: etree._Element, s: str, v21: bool) -> str:
    rep = elem.find(f"{s}LocalRepresentation")
    if rep is None:
        return ""
    enum = rep.find(f"{s}Enumeration")
    if enum is not None:
        if v21:
            ref = enum.find("Ref")
            return (
                f"codelist {ref.get('agencyID')}:{ref.get('id')}"
                if ref is not None
                else ""
            )
        return f"codelist {_urn_target(enum.text or '')}"
    fmt = rep.find(f"{s}TextFormat")
    return f"text {fmt.get('textType') or 'String'}" if fmt is not None else ""


def _urn_target(urn: str) -> str:
    """``agency:id`` from a maintainable URN, without the version."""
    body = urn.strip().split("=", 1)[-1]
    return body.split("(", 1)[0]


def _item_word(kind: str, item: Item) -> str:
    if kind == "Codelist":
        return "code"
    if kind == "ConceptScheme":
        return "concept"
    if kind == "DataStructure":
        return item.detail[0] if item.detail else "component"
    if kind == "MetadataStructure":
        return "metadata attribute"
    return "structure"


def _detail_changes(
    kind: str, word: str, item_id: str, old: Item, new: Item
) -> list[tuple[str, str]]:
    """One ``(level, what)`` for each part of ``detail`` that differs."""
    if kind == "Codelist":
        return [("minor", f"code {item_id!r} moved in the hierarchy")]
    if kind in ("Dataflow", "Metadataflow"):
        return [("major", f"now points at {new.detail[0]} (was {old.detail[0]})")]
    if kind == "MetadataStructure":
        parts = ("parent", "maxOccurs", "presentational", "concept")
        return [
            ("major", f"{word} {item_id!r} {part} is {now!r} (was {was!r})")
            for part, was, now in zip(parts, old.detail, new.detail, strict=True)
            if was != now
        ]
    old_role, old_rep, old_pos, old_concept = ((*old.detail, "", "", "", ""))[:4]
    role, rep, pos, concept = ((*new.detail, "", "", "", ""))[:4]
    if old_role != role:
        # A new role brings its own representation and position.
        return [
            (
                "major",
                f"{item_id!r} became {_a(role)} {role} (was {_a(old_role)} {old_role})",
            )
        ]
    found = []
    if old_rep != rep:
        found.append(
            ("major", f"{word} {item_id!r} representation is {rep} (was {old_rep})")
        )
    if old_concept != concept:
        found.append(
            ("major", f"{word} {item_id!r} concept is {concept} (was {old_concept})")
        )
    if old_pos != pos:
        found.append(
            ("major", f"{word} {item_id!r} moved to position {pos} (was {old_pos})")
        )
    return found


def _a(word: str) -> str:
    """The article for ``word``: "an attribute", "a dimension"."""
    return "an" if word[:1].lower() in "aeiou" else "a"
