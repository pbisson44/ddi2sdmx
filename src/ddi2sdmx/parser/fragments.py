"""Stream DDI-L objects from a file, and the element helpers the readers share.

:func:`iter_objects` yields each wanted object (Variable, CodeList,
QuestionItem...) wherever it sits: wrapped in a ``Fragment`` of a
FragmentInstance, or nested in a DDIInstance. :func:`safe_iterparse` is the
hardened parser every reader uses. The whole file is never held in memory.

---

Diffuse les objets DDI-L d'un fichier, et les helpers d'éléments que les
lecteurs partagent. :func:`iter_objects` donne chaque objet voulu où qu'il
se trouve ; :func:`safe_iterparse` est l'analyseur renforcé de tous les
lecteurs. Le fichier n'est jamais gardé en entier en mémoire.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import BinaryIO

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import count_object

__all__: list[str] = []  # internal module: nothing here is public API


def safe_iterparse(
    source: BinaryIO,
    events: tuple[str, ...],
    tag: list[str] | None = None,
) -> etree.iterparse:
    """Return an ``iterparse`` that is safe for files from anywhere.

    Entities are not expanded (no external files, no "billion laughs"),
    nothing is fetched from the network, very deep or huge documents
    are refused, and malformed XML raises instead of being skipped.

    ---

    Retourne un ``iterparse`` sûr pour des fichiers de toute origine :
    pas d'expansion d'entités, pas d'accès réseau, pas de récupération
    silencieuse du XML mal formé.
    """
    return etree.iterparse(
        source,
        events=events,
        tag=tag,
        resolve_entities=False,
        no_network=True,
        huge_tree=False,
        load_dtd=False,
    )


def iter_objects(
    path: Path,
    ns: dict[str, str],
    types: Iterable[str],
) -> Iterator[tuple[str, etree._Element]]:
    """Yield every DDI-L object of the given types, wherever it sits.

    Works for both file layouts:

    - a ``FragmentInstance``, where each object is wrapped in a
      ``Fragment``;
    - a ``DDIInstance``, where objects sit inside schemes, e.g.
      ``StudyUnit/LogicalProduct/VariableScheme/Variable``.

    Only the outermost match is yielded: an object of a wanted type
    nested inside another one stays part of its parent. Each object is
    cleared after the caller is done with it, so memory stays low.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map returned by
            :func:`ddi2sdmx.parser.detect.build_ns`.
        types: Local names to yield, e.g. ``{"Variable", "CodeList"}``.

    Yields:
        A ``(type_name, element)`` tuple for each object found.

    Raises:
        Ddi2SdmxError: If the file cannot be parsed as XML.

    ---

    Génère chaque objet DDI-L des types demandés, quelle que soit sa
    position (``FragmentInstance`` ou ``DDIInstance``).
    """
    # libxml2 filters the events by tag, so Python only sees the wanted
    # objects, not every element of the file.
    tags = sorted({f"{{{uri}}}{name}" for uri in ns.values() for name in types})
    open_targets = 0

    try:
        with open(path, "rb") as fh:
            for event, elem in safe_iterparse(fh, events=("start", "end"), tag=tags):
                if event == "start":
                    open_targets += 1
                    continue
                open_targets -= 1
                if open_targets:
                    continue  # nested inside another wanted object
                count_object()
                yield local_name(elem.tag), elem
                _release(elem)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(
            f"Could not parse {path} — is it a valid XML file? ({exc})"
        ) from exc


def _release(elem: etree._Element) -> None:
    """Free a processed element and the siblings parsed before it.

    ``Agency`` siblings are kept: the objects that follow in the same
    scheme inherit their agency from it (see :func:`ddi_urn`).
    """
    elem.clear()
    parent = elem.getparent()
    if parent is not None:
        _drop_before(parent, elem)
    # A Fragment wrapper is empty once its only child is released.
    if parent is not None and local_name(str(parent.tag)) == "Fragment":
        grand = parent.getparent()
        if grand is not None:
            _drop_before(grand, parent)


def _drop_before(parent: etree._Element, elem: etree._Element) -> None:
    """Remove the children of ``parent`` before ``elem``, except Agency."""
    prev = elem.getprevious()
    while prev is not None:
        before = prev.getprevious()
        if not (isinstance(prev.tag, str) and local_name(prev.tag) == "Agency"):
            parent.remove(prev)
        prev = before


def elem_id(elem: etree._Element, r_ns: str) -> str:
    """Return the DDI-L identifier of an XML element.

    Real DDI-L files store the ID in a ``<r:ID>`` child element.
    Synthetic test files may use an ``id`` XML attribute instead.
    Both forms are checked; attribute takes priority.

    Args:
        elem: The lxml element to read.
        r_ns: The DDI-L reusable namespace URI.

    Returns:
        The identifier string, or an empty string if not found.

    ---

    Retourne l'identifiant DDI-L d'un élément XML.

    Les vrais fichiers DDI-L stockent l'identifiant dans un élément
    enfant ``<r:ID>``. Les fichiers de test synthétiques peuvent utiliser
    un attribut XML ``id``. Les deux formes sont vérifiées.
    """
    id_attr = elem.get("id") or elem.get("ID") or ""
    if id_attr:
        return str(id_attr)
    id_child = elem.find(f"{{{r_ns}}}ID")
    if id_child is not None and id_child.text:
        return str(id_child.text.strip())
    return ""


def source_line(elem: etree._Element) -> int:
    """Line of the source file where ``elem`` starts, or 0 if unknown."""
    line = getattr(elem, "sourceline", None)
    return int(line) if isinstance(line, int) else 0


def ddi_urn(elem: etree._Element, r_ns: str, obj_id: str) -> str:
    """Return ``urn:ddi:agency:id:version`` for an element, or ``""``.

    Agency and version come from ``r:Agency`` and ``r:Version`` children
    (DDI-L 3.2, 3.3) or ``agency`` and ``version`` attributes (3.1). In
    DDI-L 3.1 an object inherits the agency of the scheme it sits in.
    """
    if not obj_id:
        return ""
    agency = inherited_agency(elem, r_ns)
    if not agency:
        return ""
    version = elem.findtext(f"{{{r_ns}}}Version") or elem.get("version") or "1"
    return f"urn:ddi:{agency}:{obj_id}:{version.strip()}"


def inherited_agency(elem: etree._Element, r_ns: str) -> str:
    """The agency of an element: its own, else its nearest ancestor's.

    It comes from an ``r:Agency`` child (DDI-L 3.2, 3.3) or an ``agency``
    attribute (3.1, where an object inherits the agency of its scheme).
    """
    node: etree._Element | None = elem
    while node is not None:
        agency = (
            node.findtext(f"{{{r_ns}}}Agency") or node.get("agency") or ""
        ).strip()
        if agency:
            return agency
        node = node.getparent()
    return ""


def local_name(tag: str) -> str:
    """Return the local part of a Clark-notation tag string.

    Clark notation looks like ``{namespace}LocalName``. This helper
    strips the namespace part and returns just ``LocalName``.

    Args:
        tag: A tag string in Clark notation.

    Returns:
        The local name portion of the tag.

    ---

    Retourne la partie locale d'une chaîne de balise en notation Clark.
    """
    if tag.startswith("{"):
        return tag[tag.index("}") + 1 :]
    return tag


def namespace_of(tag: str) -> str:
    """Return the namespace URI of a Clark-notation tag string.

    Args:
        tag: A tag string in Clark notation.

    Returns:
        The namespace URI, or an empty string if none.

    ---

    Retourne l'URI d'espace de noms d'une chaîne de balise Clark.
    """
    if tag.startswith("{"):
        return tag[1 : tag.index("}")]
    return ""
