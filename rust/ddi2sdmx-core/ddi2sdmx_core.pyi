"""Fast DDI-Lifecycle reader for ddi2sdmx (Rust)."""

__version__: str

class Fallback(Exception):  # noqa: N818 - the name says what to do
    """Read this file with lxml instead."""

class TooManyObjects(Exception):  # noqa: N818
    """The file has more DDI objects than ``max_objects``."""

def parse_lifecycle(
    data: bytes, ns: dict[str, str], lang: str | None, max_objects: int
) -> bytes:
    """Read a DDI-L file's bytes; return the document as JSON."""

def element_ranges(data: bytes) -> list[tuple[str, int, int]]:
    """Byte ranges ``(id, start, end)`` of the identified elements."""
