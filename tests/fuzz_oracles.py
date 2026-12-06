"""What must hold for every input file, however broken.

:func:`check` is the oracle shared by the atheris harness
(``fuzz/fuzz_ddi.py``) and the test suite (``tests/test_fuzz.py``):

1. **No crash.** ``convert`` either succeeds or raises ``Ddi2SdmxError``;
   any other exception is a bug.
2. **The reader does not matter.** With the Rust reader and without it,
   the output bytes are identical, or both runs fail with the same
   message.
3. **Byte ranges agree.** Whenever both the Rust indexer and expat
   accept the file, they give the same ranges; and the provenance file,
   which carries them, is the same with either reader (rule 2).
4. **Canonical form is stable.** Canonicalising an output twice changes
   nothing.

:func:`mutate_tree` damages a DDI file the way a schema-unaware tool
might: it drops, duplicates, swaps and moves elements and changes their
text, so the file stays well-formed and the reader's logic, not the XML
parser, is what gets tested.
"""

from __future__ import annotations

import os
import random
import tempfile
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.canonical import canonical
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.provenance.ranges import python_ranges

_core: ModuleType | None
try:
    import ddi2sdmx_core as _core
except ImportError:  # pragma: no cover - the gate installs it
    _core = None

WHEN = datetime(2026, 10, 31, tzinfo=UTC)

_TEXTS = ["", " ", "x", "0", "1.5", "é", "A B", "-", "_", "<", "&", "9" * 40]


@contextmanager
def _reader(mode: str) -> Iterator[None]:
    before = os.environ.get("DDI2SDMX_CORE")
    os.environ["DDI2SDMX_CORE"] = mode
    try:
        yield
    finally:
        if before is None:
            del os.environ["DDI2SDMX_CORE"]
        else:
            os.environ["DDI2SDMX_CORE"] = before


def _run(path: Path, mode: str) -> tuple[str, bytes | str, str]:
    prov = path.with_name(f"prov_{mode}.ttl")
    with _reader(mode), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            result = convert(
                path,
                prepared=WHEN,
                lang=["en", "fr"],
                dataflow=True,
                output_prov=prov,
            )
        except Ddi2SdmxError as exc:
            return "error", exc.message, ""
    return "ok", result.sdmx_bytes, prov.read_text(encoding="utf-8")


def check(data: bytes) -> None:
    """Raise ``AssertionError`` if ``data`` breaks one of the four rules."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "input.xml"
        path.write_bytes(data)
        python = _run(path, "off")
        if _core is not None:
            rust = _run(path, "on")
            assert rust == python, f"readers differ: {rust!r:.200} / {python!r:.200}"
    if _core is not None:
        try:
            fast = _core.element_ranges(data)
        except _core.Fallback:
            fast = None
        slow = python_ranges(data)
        if fast is not None and slow is not None:
            assert fast == slow, "byte ranges differ"
    if python[0] == "ok":
        assert isinstance(python[1], bytes)
        once = canonical(python[1])
        assert canonical(once) == once, "canonical form is not stable"


def mutate_tree(data: bytes, rng: random.Random, edits: int) -> bytes:
    """``data`` with ``edits`` structural changes; still well-formed XML."""
    root = etree.fromstring(data)
    for _ in range(edits):
        elements = [e for e in root.iter() if isinstance(e.tag, str) and e is not root]
        if not elements:
            break
        elem = rng.choice(elements)
        parent = elem.getparent()
        assert parent is not None
        choice = rng.randrange(6)
        if choice == 0:
            parent.remove(elem)
        elif choice == 1:
            parent.insert(parent.index(elem), _copy(elem))
        elif choice == 2 and len(parent) > 1:
            other = rng.choice(list(parent))
            i, j = parent.index(elem), parent.index(other)
            parent.insert(j, elem)
            parent.insert(i, other)
        elif choice == 3:
            target = rng.choice(elements)
            if target is not elem and elem not in target.iterancestors():
                target.append(elem)
        elif choice == 4:
            elem.text = rng.choice(_TEXTS)
        elif elem.attrib:
            del elem.attrib[rng.choice(list(elem.attrib))]
    result: bytes = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
    return result


def _copy(elem: etree._Element) -> etree._Element:
    """``elem`` alone: the text after it (its tail) stays where it is."""
    return etree.fromstring(etree.tostring(elem, with_tail=False))
