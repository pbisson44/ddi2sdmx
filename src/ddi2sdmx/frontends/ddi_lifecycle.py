"""Read DDI-Lifecycle 3.1, 3.2 and 3.3 files into the shared model.

Two readers give the same :class:`~ddi2sdmx.model.DdiDocument`:

- the Rust reader, ``ddi2sdmx-core`` (``pip install 'ddi2sdmx[fast]'``),
  several times faster on large files;
- :func:`ddi2sdmx.parser.document.parse_document`, in Python on lxml.

The Rust reader is used when it is installed. It hands any file it cannot
read exactly as lxml would (a DOCTYPE, an encoding other than UTF-8,
malformed XML...) back to the Python reader, so results and error
messages never depend on which one ran. The environment variable
``DDI2SDMX_CORE`` chooses: ``auto`` (default), ``off`` (Python only) or
``on`` (fail if the Rust reader is missing).

---

Lit les fichiers DDI-Lifecycle 3.1, 3.2 et 3.3 dans le modèle commun,
avec le lecteur Rust s'il est installé, sinon en Python ; les deux
donnent le même résultat.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import ModuleType

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import DdiDocument
from ddi2sdmx.parser.detect import build_ns
from ddi2sdmx.parser.document import parse_document

__all__: list[str] = []  # internal module: nothing here is public API

#: Files larger than this are streamed by the Python reader: the Rust
#: reader holds the whole file in memory.
CORE_MAX_BYTES = 1024 * 1024 * 1024


def core() -> ModuleType | None:
    """The Rust reader module, or ``None`` if it is off or not installed.

    Raises:
        Ddi2SdmxError: If ``DDI2SDMX_CORE=on`` and it is not installed, or
            the variable has another value.
    """
    mode = os.environ.get("DDI2SDMX_CORE", "auto").strip().lower()
    if mode not in ("auto", "on", "off"):
        raise Ddi2SdmxError(f"DDI2SDMX_CORE must be auto, on or off, not {mode!r}.")
    if mode == "off":
        return None
    try:
        import ddi2sdmx_core
    except ImportError:
        if mode == "on":
            raise Ddi2SdmxError(
                "DDI2SDMX_CORE=on but the Rust reader is not installed: "
                "pip install 'ddi2sdmx[fast]'."
            ) from None
        return None
    return ddi2sdmx_core


def read_lifecycle(path: Path, version: str, lang: str | None = None) -> DdiDocument:
    """Read a DDI-L file, with the Rust reader when it is installed.

    Args:
        path: The DDI-L XML file.
        version: ``"3.1"``, ``"3.2"`` or ``"3.3"``.
        lang: Preferred language for single-language ``label`` fields.

    ---

    Lit un fichier DDI-L, avec le lecteur Rust s'il est installé.
    """
    ns = build_ns(version)
    fast = core()
    if fast is not None and path.stat().st_size <= CORE_MAX_BYTES:
        doc = _read_fast(fast, path, ns, lang)
        if doc is not None:
            return doc
    return parse_document(path, ns, lang)


def _read_fast(
    fast: ModuleType, path: Path, ns: dict[str, str], lang: str | None
) -> DdiDocument | None:
    from ddi2sdmx import _json
    from ddi2sdmx.limits import active, too_many_objects
    from ddi2sdmx.model import decode_document

    try:
        raw = fast.parse_lifecycle(path.read_bytes(), ns, lang, active().max_objects)
    except fast.Fallback:
        return None  # lxml reads it, and reports any problem
    except fast.TooManyObjects:
        raise too_many_objects() from None
    return decode_document(_json.loads(raw))
