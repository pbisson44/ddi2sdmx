"""Byte ranges of DDI items: Rust and expat must agree, to the byte."""

from __future__ import annotations

import tempfile
from pathlib import Path
from types import ModuleType

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from lxml import etree
from rdflib import Literal, URIRef

from ddi2sdmx import convert
from ddi2sdmx.provenance.prov_builder import DDI2SDMX
from ddi2sdmx.provenance.ranges import element_ranges, python_ranges
from tests.strategies import Survey, fragments, surveys, write_fragment_instance

DATA = Path(__file__).parent / "data"
EXAMPLES = Path(__file__).parents[1] / "src/ddi2sdmx/examples/lfs"
FILES = sorted(DATA.glob("*.xml")) + sorted(EXAMPLES.glob("*.xml"))

_core: ModuleType | None
try:
    import ddi2sdmx_core as _core
except ImportError:  # pragma: no cover - the gate installs it
    _core = None

needs_core = pytest.mark.skipif(_core is None, reason="Rust reader not installed")

CASES = [
    b'<a><b id="x"/><c id="y" z="a>b"/></a>',
    b'<a><b id="x" /></a>',
    b'\xef\xbb\xbf<a id="r"><b ID="q">t</b></a>',
    b'<a xmlns:r="ddi:reusable:3_3"><v><r:ID>  V1 </r:ID>'
    b"<r:VariableReference><r:ID>V9</r:ID></r:VariableReference></v></a>",
    b'<a xmlns:r="ddi:reusable:3_3"><v>'
    b"<r:ID>A&amp;B&#67;<![CDATA[x\r\ny]]></r:ID></v></a>",
    b'<a xmlns:r="ddi:reusable:3_2"><v id="attr"><r:ID>child</r:ID></v></a>',
    b'<a xmlns:r="urn:other"><v><r:ID>not-ddi</r:ID></v></a>',
    b'<a xmlns:r="ddi:reusable:3_3"><v><r:ID></r:ID></v><w id=""/></a>',
    b"<?xml version='1.0' encoding='UTF-8'?>\r\n<a>\r\n<b id='x'>\r\n</b>\r\n</a>",
    b'<a><!-- c --><?pi x?><b id="x">t</b></a>',
    # An ID element as the root names nothing.
    b'<r:ID xmlns:r="ddi:reusable:3_3">x</r:ID>',
]


@needs_core
@pytest.mark.parametrize("data", CASES)
def test_rust_and_expat_agree_on_edge_cases(data: bytes) -> None:
    assert _core is not None
    assert _core.element_ranges(data) == python_ranges(data)


@needs_core
@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_rust_and_expat_agree_on_every_fixture(path: Path) -> None:
    assert _core is not None
    data = path.read_bytes()
    assert _core.element_ranges(data) == python_ranges(data)


@needs_core
@settings(max_examples=40, deadline=None)
@given(surveys(), st.booleans())
def test_rust_and_expat_agree_on_generated_surveys(
    survey: Survey, pretty: bool
) -> None:
    assert _core is not None
    data = write_fragment_instance(fragments(survey))
    if pretty:
        data = etree.tostring(etree.fromstring(data), pretty_print=True)
    assert _core.element_ranges(data) == python_ranges(data)


def test_each_range_holds_its_element() -> None:
    data = (DATA / "ddi33_instance.xml").read_bytes()
    declared = {
        (prefix, uri)
        for elem in etree.fromstring(data).iter()
        for prefix, uri in elem.nsmap.items()
        if prefix
    }
    wrapper = " ".join(f'xmlns:{p}="{u}"' for p, u in sorted(declared))
    ranges = python_ranges(data)
    assert ranges
    for item, start, end in ranges:
        chunk = data[start:end]
        elem = etree.fromstring(f"<w {wrapper}>".encode() + chunk + b"</w>")[0]
        ids = [(e.text or "").strip() for e in elem if etree.QName(e).localname == "ID"]
        assert item in ids or elem.get("id") == item or elem.get("ID") == item


def test_expected_ranges_on_edge_cases() -> None:
    assert python_ranges(CASES[0]) == [("x", 3, 14), ("y", 14, 33)]
    assert python_ranges(CASES[3]) == [("V1", 30, 113)]
    assert python_ranges(CASES[4]) == [("A&BCx\ny", 30, 78)]
    assert python_ranges(CASES[5]) == [("child", 30, 65)]
    assert python_ranges(CASES[6]) == []
    assert python_ranges(CASES[7]) == []
    assert python_ranges(CASES[2]) == [("q", 13, 28), ("r", 3, 32)]
    assert python_ranges(CASES[-1]) == []


def test_no_ranges_for_doctype_or_malformed_files() -> None:
    assert python_ranges(b'<!DOCTYPE a><a id="x"/>') is None
    assert python_ranges(b'<a id="x">') is None


def _write(tmp_path: Path, data: bytes) -> Path:
    path = tmp_path / "f.xml"
    path.write_bytes(data)
    return path


def test_element_ranges_keeps_the_first_of_each_id(tmp_path: Path) -> None:
    path = _write(tmp_path, b'<a><b id="x"/><c id="x"/></a>')
    assert element_ranges(path) == {"x": (3, 14)}


def test_element_ranges_without_rust(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DDI2SDMX_CORE", "off")
    path = _write(tmp_path, CASES[0])
    assert element_ranges(path) == {"x": (3, 14), "y": (14, 33)}
    assert element_ranges(_write(tmp_path, b"<!DOCTYPE a><a id='x'/>")) == {}


@needs_core
def test_element_ranges_falls_back_to_expat(tmp_path: Path) -> None:
    # Rust refuses another encoding; expat reads it, offsets in bytes.
    latin = b'<?xml version="1.0" encoding="ISO-8859-1"?><a id="\xe9"/>'
    assert element_ranges(_write(tmp_path, latin)) == {"\xe9": (43, 54)}


@needs_core
def test_provenance_is_the_same_with_either_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outputs = []
    for mode in ("on", "off"):
        monkeypatch.setenv("DDI2SDMX_CORE", mode)
        out = tmp_path / f"prov_{mode}.ttl"
        convert(
            DATA / "ddi32_instance.xml",
            output_prov=out,
            prepared=__import__("datetime").datetime(2026, 10, 30),
        )
        outputs.append(out.read_bytes())
    assert outputs[0] == outputs[1]


def test_provenance_records_byte_ranges(tmp_path: Path) -> None:
    out = tmp_path / "prov.ttl"
    result = convert(DATA / "ddi33_instance.xml", output_prov=out)
    graph = result.prov_graph
    assert graph is not None
    data = (DATA / "ddi33_instance.xml").read_bytes()
    starts = list(graph.subject_objects(DDI2SDMX.byteStart))
    assert starts
    for node, start in starts:
        end = graph.value(node, DDI2SDMX.byteEnd)
        assert isinstance(end, Literal)
        assert isinstance(start, Literal)
        chunk = data[int(start) : int(end)]
        assert chunk.startswith(b"<")
        assert chunk.endswith(b">")
        item = str(graph.value(node, DDI2SDMX.ddiId))
        if isinstance(node, URIRef) and str(node).startswith("urn:ddi:"):
            assert str(node).split(":")[3].encode() in chunk
        else:
            assert item.split("/")[0].encode() in chunk


def test_codebook_items_get_ranges_by_id() -> None:
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "prov.ttl"
        result = convert(
            DATA / "ddi_codebook25.xml", output_prov=out, physical_instance="F2025"
        )
    graph = result.prov_graph
    assert graph is not None
    assert any(graph.subject_objects(DDI2SDMX.byteStart))
