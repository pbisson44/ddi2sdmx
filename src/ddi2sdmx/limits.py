"""Limits on what ddi2sdmx will read.

A DDI file can come from anywhere. These limits stop a hostile or broken
file from using unbounded memory or time:

- **Size:** files larger than :attr:`InputLimits.max_bytes` are refused
  before parsing starts.
- **Objects:** reading stops after :attr:`InputLimits.max_objects` DDI
  objects (variables, code lists, categories, questions...).
- **Depth and text:** libxml2 refuses nesting deeper than 256 elements
  and single text nodes over 10 MB (``huge_tree`` is off).
- **Entities, DTDs and the network:** never expanded, loaded or fetched.
- **Memory and CPU:** with ``sandbox=True`` the parser runs in a child
  process capped at :attr:`InputLimits.memory_mb` and
  :attr:`InputLimits.cpu_seconds` (see :mod:`ddi2sdmx.sandbox`).

---

Limites sur ce que ddi2sdmx accepte de lire : taille, nombre d'objets,
profondeur, texte, et (dans le bac à sable) mémoire et temps de calcul.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = [
    "InputLimits",
    "active",
    "applied",
    "check_size",
    "count_object",
    "too_many_objects",
]

_MB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class InputLimits:
    """How much ddi2sdmx will read from one file.

    The defaults are far above any real survey (the 22-wave Irish Labour
    Force Survey series is 66 MB and 30,000 objects) and far below what
    would exhaust a normal machine.

    Attributes:
        max_bytes: Largest input file, in bytes. Default 2 GiB.
        max_objects: Most DDI objects read from one file. Default 10
            million.
        memory_mb: Address-space cap for the sandboxed parser, in MiB.
            Default 4096.
        cpu_seconds: CPU-time cap for the sandboxed parser. Default 600.

    ---

    Quantité maximale que ddi2sdmx lit dans un fichier.
    """

    max_bytes: int = 2048 * _MB
    max_objects: int = 10_000_000
    memory_mb: int = 4096
    cpu_seconds: int = 600

    def __post_init__(self) -> None:
        """Refuse a limit below 1."""
        for name in ("max_bytes", "max_objects", "memory_mb", "cpu_seconds"):
            if getattr(self, name) < 1:
                raise Ddi2SdmxError(f"Input limit {name} must be at least 1.")


_DEFAULT = InputLimits()
_ACTIVE: ContextVar[InputLimits | None] = ContextVar("ddi2sdmx_limits", default=None)
_COUNT: ContextVar[list[int]] = ContextVar("ddi2sdmx_objects")


def active() -> InputLimits:
    """The limits in force for the current conversion."""
    return _ACTIVE.get() or _DEFAULT


@contextmanager
def applied(limits: InputLimits | None) -> Iterator[InputLimits]:
    """Apply ``limits`` (or the defaults) while reading, and count objects.

    Examples:
        >>> from ddi2sdmx.limits import InputLimits, applied
        >>> from pathlib import Path
        >>> from ddi2sdmx.frontends import read_document
        >>> with applied(InputLimits(max_objects=100)):
        ...     fmt, doc = read_document(Path("LFS.xml"))
        >>> len(doc.variables)
        5

    ---

    Applique ``limits`` pendant la lecture.
    """
    chosen = limits or _DEFAULT
    token = _ACTIVE.set(chosen)
    counter = _COUNT.set([0])
    try:
        yield chosen
    finally:
        _COUNT.reset(counter)
        _ACTIVE.reset(token)


def raise_hint(option: str, key: str, field: str) -> str:
    """How to raise one limit: the option, the config key and the field.

    Examples:
        >>> from ddi2sdmx.limits import raise_hint
        >>> hint = raise_hint("--max-objects", "max_objects", "max_objects")
        >>> for way in hint.split(": ")[1].split(", "):
        ...     print(way)
        --max-objects
        max_objects in a config file
        or InputLimits(max_objects=...) in Python.
    """
    return (
        f"If the file is trusted, raise the limit: {option}, {key} in a config "
        f"file, or InputLimits({field}=...) in Python."
    )


def check_size(path: Path) -> None:
    """Refuse a file larger than the active ``max_bytes``.

    Called before each file is read; it also restarts the object count,
    so ``max_objects`` applies to each file on its own.

    Raises:
        Ddi2SdmxError: If the file is too large.
    """
    _COUNT.set([0])
    try:
        size = path.stat().st_size
    except FileNotFoundError:
        raise Ddi2SdmxError(f"File not found: {path}") from None
    cap = active().max_bytes
    if size > cap:
        raise Ddi2SdmxError(
            f"{path.name} is {size / _MB:,.1f} MB, over the input limit of "
            f"{cap / _MB:,.1f} MB. "
            + raise_hint("--max-input-mb", "max_input_mb", "max_bytes")
        )


def count_object() -> None:
    """Count one DDI object read; refuse when over the active limit.

    Raises:
        Ddi2SdmxError: Past ``max_objects``.
    """
    counter = _COUNT.get(None)
    if counter is None:
        counter = [0]
        _COUNT.set(counter)
    counter[0] += 1
    if counter[0] > active().max_objects:
        raise too_many_objects()


def too_many_objects() -> Ddi2SdmxError:
    """The error for a file over ``max_objects``."""
    cap = active().max_objects
    return Ddi2SdmxError(
        f"The input has more than {cap:,} DDI objects, over the input limit. "
        + raise_hint("--max-objects", "max_objects", "max_objects")
    )
