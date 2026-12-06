"""Typed references, canonical output, content IDs, the streaming writer
and the schema-driven cross-check writer."""

from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import warnings
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.backends import sdmx_ml30
from ddi2sdmx.backends.generated import cross_check, message_dict, render_generated
from ddi2sdmx.backends.structure import URN_CLASSES, Code, Ref, StructureMessage
from ddi2sdmx.canonical import canonical, content_ids
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.store import Store
from ddi2sdmx.transform.validate import parse_message, schema_errors
from tests.strategies import Survey, fragments, surveys, write_fragment_instance

DATA = Path(__file__).parent / "data"
FIXTURES = sorted(DATA.glob("*.xml"))
WHEN = datetime(2026, 10, 30, 9, 0, tzinfo=UTC)
FULL = {
    "lang": ["en", "fr"],
    "dataflow": True,
    "time_dimension": True,
    "study_urn": "urn:ddi:ca.example:study:1",
    "prepared": WHEN,
}


def _structure(path: Path, **kwargs: object) -> tuple[StructureMessage, bytes]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = convert(path, **{**FULL, **kwargs})  # type: ignore[arg-type]
    assert result.structure is not None
    return result.structure, result.sdmx_bytes


# -- typed references ---------------------------------------------------------


def test_ref_urn_round_trip() -> None:
    for kind in URN_CLASSES:
        items = ("Code", "Concept", "Dimension", "TimeDimension", "DataAttribute")
        item = "X" if kind in items else None
        ref = Ref("SDMX", "CL_FREQ", "1.0", item)
        assert Ref.from_urn(ref.urn(kind)) == (kind, ref)
    assert (
        Ref("SDMX", "CL_FREQ", "1.0").urn("Codelist")
        == "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=SDMX:CL_FREQ(1.0)"
    )


def test_ref_urn_needs_an_item_exactly_for_item_kinds() -> None:
    with pytest.raises(ValueError, match="needs"):
        Ref("A", "CS", "1.0").urn("Concept")
    with pytest.raises(ValueError, match="takes no"):
        Ref("A", "CL", "1.0", "X").urn("Codelist")
    with pytest.raises(ValueError, match="not an SDMX URN"):
        Ref.from_urn("urn:sdmx:org.sdmx.infomodel.base.Agency=SDMX:AGENCIES(1.0).X")
    with pytest.raises(ValueError, match="takes no"):
        Ref.from_urn("urn:sdmx:org.sdmx.infomodel.codelist.Codelist=A:CL(1.0).X")


def test_message_urns_use_typed_refs() -> None:
    _msg, data = _structure(DATA / "ddi33_instance.xml")
    root = parse_message(data)
    urns = [e.text for e in root.iter() if e.text and e.text.startswith("urn:sdmx")]
    assert urns
    for urn in urns:
        kind, ref = Ref.from_urn(urn)
        assert ref.urn(kind) == urn


# -- canonical output -----------------------------------------------------------


def test_canonical_xml_ignores_layout() -> None:
    a = (
        b'<?xml version="1.0" encoding="UTF-8"?>\n<p:a xmlns:p="urn:x" '
        b'xmlns:q="urn:unused">\n  <p:b  y="2" x="1">t</p:b>\n  <p:c/>\n</p:a>\n'
    )
    b = b"<p:a xmlns:p='urn:x'><p:b x='1' y='2'>t</p:b><p:c></p:c></p:a>"
    assert canonical(a) == canonical(b)
    assert canonical(b) == (
        b'<p:a xmlns:p="urn:x"><p:b x="1" y="2">t</p:b><p:c></p:c></p:a>'
    )


def test_canonical_json_sorts_keys() -> None:
    assert canonical(b'{"b": 1,\n "a": [2, 3]}', "sdmx-json-2.0") == (
        b'{"a":[2,3],"b":1}'
    )


def test_canonical_refuses_malformed_input() -> None:
    with pytest.raises(Ddi2SdmxError, match="Not well-formed XML"):
        canonical(b"<a>")
    with pytest.raises(Ddi2SdmxError, match="Not well-formed JSON"):
        canonical(b"{", "sdmx-json-2.0")


@pytest.mark.parametrize("fmt", ["sdmx-ml-3.0", "sdmx-ml-2.1", "sdmx-json-2.0"])
def test_convert_canonical_is_valid_and_stable(fmt: str) -> None:
    path = DATA / "ddi32_instance.xml"
    plain = _structure(path, output_format=fmt)[1]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = convert(path, output_format=fmt, canonical=True, validate=True, **FULL)  # type: ignore[arg-type]
    assert result.sdmx_bytes == canonical(plain, fmt)
    assert canonical(result.sdmx_bytes, fmt) == result.sdmx_bytes  # idempotent
    if fmt == "sdmx-json-2.0":
        json.loads(result.sdmx_bytes)
    else:
        assert not result.sdmx_bytes.startswith(b"<?xml")
        assert b"\n" not in result.sdmx_bytes


def test_cli_canonical(tmp_path: Path) -> None:
    out = tmp_path / "out.xml"
    run = CliRunner().invoke(
        main,
        [
            "convert",
            "--physical",
            str(DATA / "ddi33_instance.xml"),
            "--output-sdmx",
            str(out),
            "--canonical",
            "--prepared",
            "2026-10-30T09:00:00Z",
        ],
    )
    assert run.exit_code == 0, run.output
    assert canonical(out.read_bytes()) == out.read_bytes()


# -- content IDs --------------------------------------------------------------


def test_content_ids_match_the_store_and_ignore_the_header() -> None:
    msg, _ = _structure(DATA / "series_two_waves.xml")
    ids = content_ids(msg)
    with Store() as store:
        assert ids.root == store.put_message(msg)
    assert set(ids.artefacts) >= {"conceptscheme", "datastructure", "dataflow"}
    later = replace(msg, message_id="OTHER", prepared=datetime(2030, 1, 1, tzinfo=UTC))
    assert content_ids(later) == ids
    renamed = replace(msg, dsd_names=(("en", "Another name"),))
    changed = content_ids(renamed)
    assert changed.root != ids.root
    assert changed.artefacts["datastructure"] != ids.artefacts["datastructure"]
    assert changed.artefacts["conceptscheme"] == ids.artefacts["conceptscheme"]


def test_content_ids_are_the_same_in_every_format() -> None:
    path = DATA / "ddi31_instance.xml"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        roots = {
            convert(path, output_format=fmt, **FULL).content_ids().root  # type: ignore[arg-type]
            for fmt in ("sdmx-ml-3.0", "sdmx-ml-2.1", "sdmx-json-2.0")
        }
    assert len(roots) == 1


def test_result_without_structure_has_no_content_ids() -> None:
    from ddi2sdmx import ConversionResult

    result = convert(DATA / "ddi33_instance.xml")
    bare = ConversionResult(result.sdmx_bytes, None, result.stats)
    with pytest.raises(Ddi2SdmxError, match="no structure"):
        bare.content_ids()


# -- streaming writer -----------------------------------------------------------


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_stream_has_the_canonical_form_of_render(path: Path) -> None:
    msg, data = _structure(path)
    buf = io.BytesIO()
    sdmx_ml30.render_stream(msg, buf)
    streamed = buf.getvalue()
    assert streamed.startswith(b"<?xml version='1.0' encoding='UTF-8'?>")
    assert canonical(streamed) == canonical(data)
    assert schema_errors(parse_message(streamed)) == []


def test_stream_without_codelists_or_dataflow() -> None:
    msg, _ = _structure(DATA / "ddi33_instance.xml", dataflow=False)
    bare = replace(msg, codelists=())
    buf = io.BytesIO()
    sdmx_ml30.render_stream(bare, buf)
    assert canonical(buf.getvalue()) == canonical(sdmx_ml30.render(bare))
    assert b"Codelists" not in buf.getvalue()
    assert b"Dataflows" not in buf.getvalue()


# -- schema-driven writer ---------------------------------------------------------

#: The schema-driven writer needs the crosscheck extra (xmlschema).
needs_xmlschema = pytest.mark.skipif(
    importlib.util.find_spec("xmlschema") is None,
    reason="needs xmlschema (ddi2sdmx[crosscheck])",
)


@needs_xmlschema
@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_both_writers_agree_on_every_fixture(path: Path) -> None:
    msg, data = _structure(path)
    assert cross_check(msg, data) == []
    assert cross_check(msg) == []
    assert schema_errors(parse_message(render_generated(msg))) == []


@needs_xmlschema
def test_both_writers_agree_with_reused_artefacts() -> None:
    msg, _ = _structure(DATA / "ddi33_instance.xml")
    local = msg.codelists[0].id
    reused = replace(
        msg,
        codelists=msg.codelists[1:],
        codelist_refs=((local, Ref("SDMX", "CL_AREA", "1.0")),),
        concept_refs=((msg.dimensions[0].id, Ref("SDMX", "CDC", "1.0", "AREA")),),
    )
    data = sdmx_ml30.render(reused)
    assert b"Codelist=SDMX:CL_AREA(1.0)" in data
    assert cross_check(reused, data) == []


@needs_xmlschema
def test_cross_check_finds_a_difference(monkeypatch: pytest.MonkeyPatch) -> None:
    msg, data = _structure(DATA / "ddi33_instance.xml")
    first = msg.codelists[0]
    changed = replace(
        msg,
        codelists=(
            replace(first, codes=(*first.codes, Code("ZZ", (("en", "Extra"),)))),
            *msg.codelists[1:],
        ),
    )
    found = cross_check(changed, data)
    assert any("str:Code" in line and "items against" in line for line in found)
    renamed = replace(msg, sender="someone_else")
    assert any("mes:Sender/@id" in line for line in cross_check(renamed, data))

    def drop_annotation(m: StructureMessage) -> dict[str, object]:
        d = message_dict(m)
        dsd = d["mes:Structures"]["str:DataStructures"]["str:DataStructure"][0]
        del dsd["com:Annotations"]
        return d

    monkeypatch.setattr("ddi2sdmx.backends.generated.message_dict", drop_annotation)
    assert any("missing from the generated" in line for line in cross_check(msg, data))


@needs_xmlschema
def test_generated_writer_refuses_what_the_schema_refuses() -> None:
    msg, _ = _structure(DATA / "ddi33_instance.xml")
    with pytest.raises(Ddi2SdmxError, match="schema refuses"):
        render_generated(replace(msg, dsd_id="not an id"))


def test_generated_writer_needs_xmlschema(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    from ddi2sdmx.backends import generated

    generated.official_schema.cache_clear()
    monkeypatch.setitem(sys.modules, "xmlschema", None)
    try:
        with pytest.raises(Ddi2SdmxError, match="crosscheck"):
            generated.official_schema()
    finally:
        generated.official_schema.cache_clear()


@needs_xmlschema
@settings(max_examples=15, deadline=None)
@given(surveys())
def test_both_writers_agree_on_generated_surveys(survey: Survey) -> None:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "survey.xml"
        path.write_bytes(write_fragment_instance(fragments(survey)))
        msg, data = _structure(path)
    assert cross_check(msg, data) == []
    buf = io.BytesIO()
    sdmx_ml30.render_stream(msg, buf)
    assert canonical(buf.getvalue()) == canonical(data)


def test_canonical_drops_comments() -> None:
    root = etree.fromstring(b"<a><!-- note --><b/></a>")
    assert canonical(etree.tostring(root)) == b"<a><b></b></a>"
