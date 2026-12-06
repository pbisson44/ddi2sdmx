"""Detect the DDI standard and version of an XML file.

DDI-L (Data Documentation Initiative — Lifecycle) comes in three
versions: 3.1, 3.2, and 3.3. Each version uses slightly different
XML namespaces. This module figures out which version a file uses
so the rest of the package can parse it correctly.

---

Détection de la version DDI-L d'un fichier XML.

DDI-L (Data Documentation Initiative — Cycle de vie) existe en trois
versions : 3.1, 3.2 et 3.3. Chaque version utilise des espaces de noms
XML légèrement différents. Ce module détermine quelle version un fichier
utilise pour que le reste du paquet puisse l'analyser correctement.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from ddi2sdmx.constants import DDI_REUSABLE_NS_TO_VERSION, NS_MAP
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.parser.fragments import safe_iterparse

__all__: list[str] = []  # internal module: nothing here is public API

#: How many elements to read before giving up on finding a version.
_SCAN_LIMIT = 2000

#: DDI-Codebook namespaces ddi2sdmx reads, with their version.
_CODEBOOK_NS_TO_VERSION: dict[str, str] = {
    "ddi:codebook:2_5": "2.5",
    "ddi:codebook:2_6": "2.6",
}

#: Namespace prefixes of formats we recognise but cannot read.
_UNSUPPORTED: tuple[tuple[str, str], ...] = (
    ("ddi:codebook:", "a DDI-Codebook version other than 2.5 and 2.6"),
    ("http://www.icpsr.umich.edu/DDI", "DDI-Codebook (DDI 1.x/2.x)"),
    ("ddi:reusable:3_0", "DDI-Lifecycle 3.0"),
    ("ddi:instance:3_0", "DDI-Lifecycle 3.0"),
    ("http://www.sdmx.org/resources/sdmxml", "SDMX-ML"),
)

_SUPPORTED = "DDI-Lifecycle 3.1, 3.2 and 3.3, and DDI-Codebook 2.5 and 2.6"


def detect_format(path: Path) -> tuple[str, str]:
    """Find which DDI standard and version a file uses.

    Args:
        path: Path to the XML file.

    Returns:
        ``("ddi-lifecycle", "3.1" | "3.2" | "3.3")`` or
        ``("ddi-codebook", "2.5" | "2.6")``. The first item names the front end
        in :data:`ddi2sdmx.frontends.FRONTENDS` that reads the file.

    Raises:
        Ddi2SdmxError: If the file is missing, not valid XML, or in a
            standard or version ddi2sdmx cannot read.

    ---

    Trouve la norme DDI et la version d'un fichier :
    ``("ddi-lifecycle", "3.3")`` ou ``("ddi-codebook", "2.5")``.
    """
    version, seen = _scan(path)
    if version is not None:
        return "ddi-lifecycle", version
    for uri, cb_version in _CODEBOOK_NS_TO_VERSION.items():
        if uri in seen:
            return "ddi-codebook", cb_version
    raise _unsupported(path, seen)


def detect_ddi_version(path: Path) -> str:
    """Find the DDI-L version used in a file.

    Opens the file and reads just enough XML to determine whether
    it follows DDI-L 3.1, 3.2, or 3.3, from the namespaces in use.
    For a file that may also be DDI-Codebook, use :func:`detect_format`.

    Args:
        path: Path to the DDI-L XML file.

    Returns:
        The version string: ``"3.1"``, ``"3.2"``, or ``"3.3"``.

    Raises:
        Ddi2SdmxError: If the file is missing, not valid XML, or is not
            DDI-L 3.1, 3.2 or 3.3 (the message names what it is).

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import detect_ddi_version
        >>> version = detect_ddi_version(Path("LFS.xml"))
        >>> print(version)
        3.3

    ---

    Trouve la version DDI-L utilisée dans un fichier (3.1, 3.2 ou 3.3),
    d'après les espaces de noms employés.

    Args:
        path: Chemin vers le fichier XML DDI-L.

    Returns:
        La chaîne de version : ``"3.1"``, ``"3.2"`` ou ``"3.3"``.

    Raises:
        Ddi2SdmxError: Si le fichier est manquant, n'est pas du XML
            valide, ou n'est pas du DDI-L 3.1, 3.2 ou 3.3.
    """
    version, seen = _scan(path)
    if version is not None:
        return version
    for uri, cb_version in _CODEBOOK_NS_TO_VERSION.items():
        if uri in seen:
            raise Ddi2SdmxError(
                f"{path} is DDI-Codebook {cb_version}, not DDI-Lifecycle. "
                "convert() and the command line read it; in Python, use "
                "detect_format() and ddi2sdmx.frontends.read_document()."
            )
    raise _unsupported(path, seen)


def _scan(path: Path) -> tuple[str | None, set[str]]:
    """Read the start of a file: its DDI-L version, and namespaces seen."""
    if not path.exists():
        raise Ddi2SdmxError(f"File not found: {path}")

    seen: set[str] = set()
    try:
        with open(path, "rb") as fh:
            events = safe_iterparse(fh, events=("start",))
            for count, (_event, elem) in enumerate(events):
                if count == 0:
                    _refuse_entities(path, elem.getroottree().docinfo)
                tag = elem.tag
                uris = set((elem.nsmap or {}).values())
                if isinstance(tag, str) and tag.startswith("{"):
                    uris.add(tag[1 : tag.index("}")])
                for ns_uri in uris:
                    if ns_uri in DDI_REUSABLE_NS_TO_VERSION:
                        return DDI_REUSABLE_NS_TO_VERSION[ns_uri], seen | uris
                seen |= uris
                if seen & _CODEBOOK_NS_TO_VERSION.keys() or count >= _SCAN_LIMIT:
                    break
    except etree.XMLSyntaxError as exc:
        raise _parse_error(path, exc) from exc
    return None, seen


def _refuse_entities(path: Path, docinfo: etree.DocInfo) -> None:
    """Refuse a file whose DOCTYPE declares entities.

    ddi2sdmx never expands an entity, so its text would be lost without a
    word; and entities are how XML files read other files or explode in
    memory. DDI exports never need them. A DOCTYPE that only names an
    external DTD is accepted: the DTD is never loaded.
    """
    dtd = docinfo.internalDTD
    # lxml-stubs leave out DTD.entities(); lxml has had it since 2.3.
    if dtd is not None and any(True for _ in dtd.entities()):  # type: ignore[attr-defined]
        raise _entities_error(path)


def _entities_error(path: Path) -> Ddi2SdmxError:
    """Return the error for a file whose DOCTYPE declares entities."""
    return Ddi2SdmxError(
        f"{path} declares XML entities in its DOCTYPE. ddi2sdmx never "
        "expands entities, so their text would be lost; DDI files never "
        "need them. Ask for the file without its DOCTYPE."
    )


def _parse_error(path: Path, exc: etree.XMLSyntaxError) -> Ddi2SdmxError:
    """Return the error for a file the XML parser stopped on.

    libxml2 guards against entity loops and bombs on its own. From lxml 6.2
    on, it can stop a bomb before the first element reaches
    ``_refuse_entities``: such a file gets the same answer as any other file
    that declares entities. libxml2 reports an amplification past its limit
    with the code it also uses for documents too deep or text too long, so
    the message tells them apart.
    """
    # lxml-stubs leave out XMLSyntaxError.code; lxml has always had it.
    code = exc.code  # type: ignore[attr-defined]
    if code == etree.ErrorTypes.ERR_ENTITY_LOOP or "entity amplification" in str(exc):
        return _entities_error(path)
    return Ddi2SdmxError(f"Could not parse {path} — is it a valid XML file? ({exc})")


def _unsupported(path: Path, seen: set[str]) -> Ddi2SdmxError:
    """Return the error for a file in a standard ddi2sdmx cannot read."""
    for prefix, name in _UNSUPPORTED:
        if any(uri.startswith(prefix) for uri in seen):
            return Ddi2SdmxError(
                f"{path} is {name}, not a DDI file ddi2sdmx reads. "
                f"It reads {_SUPPORTED}."
            )
    return Ddi2SdmxError(
        f"Unrecognised DDI-L version in {path}. ddi2sdmx reads {_SUPPORTED}."
    )


def build_ns(version: str) -> dict[str, str]:
    """Build a namespace map for a given DDI-L version.

    Returns a dict mapping short prefix keys (``r``, ``lp``, ``pi``,
    ``dc``, ``inst``) to full XML namespace URI strings. Pass this
    dict to all parser functions.

    Args:
        version: The DDI-L version string, e.g. ``"3.3"``.

    Returns:
        A dict of namespace prefix → URI.

    Raises:
        Ddi2SdmxError: If the version is not ``"3.1"``, ``"3.2"``,
            or ``"3.3"``.

    Examples:
        >>> ns = build_ns("3.3")
        >>> ns["r"]
        'ddi:reusable:3_3'

    ---

    Construit une carte d'espaces de noms pour une version DDI-L donnée.

    Retourne un dict associant les clés de préfixes courts (``r``, ``lp``,
    ``pi``, ``dc``, ``inst``) aux chaînes URI d'espaces de noms XML complets.

    Args:
        version: La chaîne de version DDI-L, ex. ``"3.3"``.

    Returns:
        Un dict préfixe d'espace de noms → URI.

    Raises:
        Ddi2SdmxError: Si la version n'est pas ``"3.1"``, ``"3.2"``
            ou ``"3.3"``.
    """
    if version not in NS_MAP:
        raise Ddi2SdmxError(
            f"Unrecognised DDI-L version '{version}'. "
            "Supported versions: 3.1, 3.2, 3.3."
        )
    return NS_MAP[version]
