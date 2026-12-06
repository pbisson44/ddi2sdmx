"""Where each DDI item sits in its file, to the byte.

:func:`element_ranges` maps the ID of every identified element of a DDI
file to the byte range of that element: from the ``<`` of its start tag
to just after the ``>`` of its end tag. An element is identified by the
text of its ``ID`` child in a DDI reusable namespace (DDI-L 3.2, 3.3),
else by its ``id`` attribute (DDI-L 3.1), else by its ``ID`` attribute
(DDI-Codebook); ``...Reference`` elements only point at an item and are
skipped. When an ID appears on several elements, the first to end wins.

The Rust reader computes the ranges when it is installed; otherwise
expat does. Both give the same ranges (``tests/test_ranges.py`` checks
it), so provenance never depends on which reader ran. A file with a
DOCTYPE gets no ranges.

---

Où se trouve chaque élément DDI dans son fichier, à l'octet près.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from xml.parsers import expat
from xml.parsers.expat import XMLParserType

__all__ = ["element_ranges"]


class _RefusedError(Exception):
    """A DOCTYPE: no ranges for this file."""


def _tag_end(data: bytes, start: int) -> int:
    """Just after the ``>`` closing the tag that starts at ``start``."""
    quote = 0
    for i in range(start, len(data)):
        c = data[i]
        if quote:
            if c == quote:
                quote = 0
        elif c in (0x22, 0x27):  # " or '
            quote = c
        elif c == 0x3E:  # >
            return i + 1
    raise ValueError("unclosed tag")  # pragma: no cover - expat checked it


@dataclass(slots=True)
class _Frame:
    start: int
    is_id: bool
    is_reference: bool
    attr_id: str | None
    text: list[str] = field(default_factory=list)
    child_id: str | None = None


def python_ranges(data: bytes) -> list[tuple[str, int, int]] | None:
    """The ranges, found by expat.

    ``None`` for a DOCTYPE, an unknown encoding or a malformed file.
    """
    parser = expat.ParserCreate(namespace_separator=" ")
    handler = _Handler(data, parser)
    parser.StartElementHandler = handler.start
    parser.EndElementHandler = handler.end
    parser.CharacterDataHandler = handler.chars
    parser.StartDoctypeDeclHandler = handler.doctype
    try:
        parser.Parse(data, True)
    # LookupError: unknown encoding; ValueError: a multi-byte one.
    except (_RefusedError, expat.ExpatError, LookupError, ValueError):
        return None
    return handler.found


class _Handler:
    """expat callbacks that collect ``(item, start, end)`` byte ranges."""

    def __init__(self, data: bytes, parser: XMLParserType) -> None:
        self.data = data
        self.parser = parser
        self.stack: list[_Frame] = []
        self.found: list[tuple[str, int, int]] = []

    def start(self, name: str, attrs: dict[str, str]) -> None:
        uri, _, local = name.rpartition(" ")
        self.stack.append(
            _Frame(
                self.parser.CurrentByteIndex,
                local == "ID" and uri.startswith("ddi:reusable:"),
                local.endswith("Reference"),
                attrs.get("id", attrs.get("ID")),
            )
        )

    def end(self, _name: str) -> None:
        frame = self.stack.pop()
        if frame.is_id:
            if self.stack and self.stack[-1].child_id is None:
                self.stack[-1].child_id = "".join(frame.text).strip()
            return
        if frame.is_reference:
            return
        item = frame.child_id if frame.child_id is not None else frame.attr_id
        if item:
            self.found.append((item, frame.start, self._end_of(frame.start)))

    def _end_of(self, start: int) -> int:
        """Where the element that starts at ``start`` ends, exclusive."""
        # An empty element ends with its own start tag; otherwise expat
        # points at the "</" of the end tag.
        head = _tag_end(self.data, start)
        if self.data[head - 2 : head] == b"/>":
            return head
        return _tag_end(self.data, self.parser.CurrentByteIndex)

    def chars(self, text: str) -> None:
        if self.stack and self.stack[-1].is_id:
            self.stack[-1].text.append(text)

    def doctype(self, *_: object) -> None:
        raise _RefusedError


def element_ranges(path: Path | str) -> dict[str, tuple[int, int]]:
    """The byte range of each identified element of a DDI file, by ID.

    Raises:
        Ddi2SdmxError: If the file is larger than the input limit.

    ---

    La plage d'octets de chaque élément identifié d'un fichier DDI.
    """
    from ddi2sdmx.frontends.ddi_lifecycle import core
    from ddi2sdmx.limits import check_size

    path = Path(path)
    check_size(path)
    data = path.read_bytes()
    module = core()
    ranges: list[tuple[str, int, int]] | None = None
    if module is not None and hasattr(module, "element_ranges"):
        try:
            ranges = module.element_ranges(data)
        except module.Fallback:
            ranges = None
    if ranges is None:
        ranges = python_ranges(data) or []
    out: dict[str, tuple[int, int]] = {}
    for item, begin, finish in ranges:
        out.setdefault(item, (begin, finish))
    return out
