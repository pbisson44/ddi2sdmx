"""Front ends: one reader per input standard, all giving the same model.

Each front end turns a file into a :class:`~ddi2sdmx.model.DdiDocument`.
Everything after that (wave selection, planning, writing) is shared, so
a new input standard needs only a reader and an entry in
:data:`FRONTENDS`.

=================  ==============================  =====================
Name               Reads                           Function
=================  ==============================  =====================
``ddi-lifecycle``  DDI-L 3.1, 3.2, 3.3             :func:`read_lifecycle`
``ddi-codebook``   DDI-Codebook 2.5, 2.6           :func:`read_codebook`
=================  ==============================  =====================

---

Lecteurs : un par norme d'entrée, tous produisant le même modèle.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ddi2sdmx.frontends.ddi_codebook import read_codebook
from ddi2sdmx.frontends.ddi_lifecycle import read_lifecycle
from ddi2sdmx.limits import check_size
from ddi2sdmx.model import DdiDocument
from ddi2sdmx.parser.detect import detect_format

__all__ = [
    "FRONTENDS",
    "Frontend",
    "InputFormat",
    "read_codebook",
    "read_document",
    "read_lifecycle",
]


@dataclass(frozen=True, slots=True)
class Frontend:
    """A reader for one input standard.

    Attributes:
        label: Short name shown to people, e.g. ``"DDI-L"``.
        read: ``read(path, version, lang) -> DdiDocument``.
    """

    label: str
    read: Callable[[Path, str, str | None], DdiDocument]


@dataclass(frozen=True, slots=True)
class InputFormat:
    """What a file turned out to be.

    Attributes:
        frontend: Key in :data:`FRONTENDS`, e.g. ``"ddi-codebook"``.
        version: Version of that standard, e.g. ``"2.5"``.
        label: ``"DDI-L"`` or ``"DDI-Codebook"``.
    """

    frontend: str
    version: str
    label: str

    def __str__(self) -> str:
        """The format's name, as error messages show it."""
        return f"{self.label} {self.version}"


#: Every input standard ddi2sdmx reads, by name.
FRONTENDS: dict[str, Frontend] = {
    "ddi-lifecycle": Frontend("DDI-L", read_lifecycle),
    "ddi-codebook": Frontend("DDI-Codebook", read_codebook),
}


def read_document(
    path: Path, lang: str | None = None
) -> tuple[InputFormat, DdiDocument]:
    """Detect the standard of ``path`` and read it with the right front end.

    Args:
        path: A DDI-L or DDI-Codebook XML file.
        lang: Preferred language for single-language ``label`` fields.

    Returns:
        What the file is, and its contents in the shared model.

    Raises:
        Ddi2SdmxError: If the file is missing, not valid XML, in a
            standard ddi2sdmx does not read, or over an input limit
            (:mod:`ddi2sdmx.limits`).

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.frontends import read_document
        >>> fmt, doc = read_document(Path("LFS.xml"))
        >>> str(fmt), len(doc.variables)
        ('DDI-L 3.3', 5)

    ---

    Détecte la norme de ``path`` et le lit avec le bon lecteur.
    """
    check_size(path)
    name, version = detect_format(path)
    frontend = FRONTENDS[name]
    return InputFormat(name, version, frontend.label), frontend.read(
        path, version, lang
    )
