"""The Rust reader (``ddi2sdmx-core``) gives the same document as lxml.

Every test reads a file with both readers and compares the documents
field by field, line numbers included. Where the Rust reader hands a file
back (``Fallback``), the Python reader must be the one that decides, so
results and error messages never depend on which reader is installed.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from ddi2sdmx import _json as orjson  # orjson when installed, else json
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends import ddi_lifecycle, read_document
from ddi2sdmx.limits import InputLimits, applied
from ddi2sdmx.model import DdiDocument, decode_document
from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.document import parse_document
from tests.strategies import fragments, surveys, write_fragment_instance

core = pytest.importorskip("ddi2sdmx_core")

ROOT = Path(__file__).parents[1]
FIXTURES = [
    *sorted((ROOT / "tests" / "data").glob("ddi3*.xml")),
    ROOT / "tests" / "data" / "series_two_waves.xml",
    *sorted((ROOT / "src" / "ddi2sdmx" / "examples" / "lfs").glob("*.xml")),
]
IRELAND = ROOT / "demo" / "Ireland_LFS_Series.xml"
NS33 = build_ns("3.3")


def _rust(data: bytes, lang: str | None, ns: dict[str, str] = NS33) -> DdiDocument:
    return decode_document(orjson.loads(core.parse_lifecycle(data, ns, lang, 10**9)))


def _python(path: Path, lang: str | None, ns: dict[str, str] = NS33) -> DdiDocument:
    return parse_document(path, ns, lang)


def _both(path: Path, lang: str | None) -> tuple[DdiDocument, DdiDocument]:
    ns = build_ns(detect_ddi_version(path))
    return _python(path, lang, ns), _rust(path.read_bytes(), lang, ns)


@pytest.mark.parametrize("lang", ["en", "fr", None])
@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_same_document_on_every_fixture(path: Path, lang: str | None) -> None:
    """Both readers agree on every DDI-L fixture, in every language."""
    python, rust = _both(path, lang)
    assert rust == python


@pytest.mark.slow
@pytest.mark.skipif(not IRELAND.exists(), reason="needs the 66 MB demo file")
def test_same_document_on_a_large_series() -> None:
    """1.48 million lines: line numbers past 65535 follow libxml2."""
    python, rust = _both(IRELAND, "en")
    assert rust == python
    assert max(v.line for v in rust.variables) > 65535


@settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(survey=surveys())
def test_same_document_on_random_surveys(survey: Any, tmp_path_factory: Any) -> None:  # noqa: ANN401
    """Random surveys (odd names, accents, missing translations) agree."""
    path = tmp_path_factory.mktemp("core") / "survey.xml"
    path.write_bytes(write_fragment_instance(fragments(survey)))
    for lang in ("en", "fr"):
        assert _rust(path.read_bytes(), lang) == _python(path, lang)


# Pieces that make well-formed and malformed XML, and the odd corners of
# well-formed XML that a reader may get wrong.
_EDITS = [
    "<",
    ">",
    "&",
    "&amp;",
    "&lt;",
    "&#233;",
    "&#x10FFFF;",
    "&#1;",
    "&bogus;",
    '"',
    "'",
    "=",
    "/",
    "</x>",
    "<x/>",
    "<!-- c -->",
    "<!-- a -- b -->",
    "<?pi data?>",
    "<![CDATA[ <c> & ]]>",
    "\r\n",
    "\r",
    "\n",
    "\t",
    " ",
    "é",
    "€",
    "\U0001f600",
    "￾",
    "\x01",
    'xml:lang="fr" ',
    'r:x="1" ',
    'q:x="1" ',
    "<r:Agency>a</r:Agency>",
    "<!DOCTYPE x>",
    "]]>",
]


def _mutate(data: str, rng: random.Random, edits: int) -> str:
    for _ in range(edits):
        at = rng.randrange(len(data) + 1)
        choice = rng.random()
        if choice < 0.6:
            data = data[:at] + rng.choice(_EDITS) + data[at:]
        elif choice < 0.85:
            data = data[:at] + data[at + rng.randrange(1, 8) :]
        else:
            other = rng.randrange(len(data) + 1)
            data = data[:at] + data[min(at, other) : max(at, other)] + data[at:]
    return data


@settings(max_examples=300, deadline=None)
@given(
    fixture=st.sampled_from(FIXTURES[:5]),
    seed=st.integers(0, 2**32 - 1),
    edits=st.integers(1, 4),
)
def test_rust_reads_only_what_lxml_reads_the_same(
    fixture: Path,
    seed: int,
    edits: int,
    tmp_path_factory: Any,  # noqa: ANN401
) -> None:
    """Damage a fixture at random. Whenever the Rust reader returns a
    document, lxml must read the file too, and give the same document."""
    text = fixture.read_text(encoding="utf-8")
    damaged = _mutate(text, random.Random(seed), edits).encode("utf-8")
    ns = build_ns(detect_ddi_version(fixture))
    try:
        rust = _rust(damaged, "en", ns)
    except core.Fallback:
        return  # lxml decides
    path = tmp_path_factory.mktemp("damaged") / "x.xml"
    path.write_bytes(damaged)
    assert rust == _python(path, "en", ns)


@pytest.mark.parametrize(
    "body",
    [
        # Past line 65535 lxml's sourceline comes from neighbouring nodes.
        "<l:Variable>\n\n<r:ID>v</r:ID></l:Variable>",
        "<l:Variable><!--c--><r:ID>v</r:ID></l:Variable>",
        "<l:Variable><!--c--><r:ID/><r:ID>w</r:ID></l:Variable>",
        "<l:Variable><r:ID>v</r:ID><l:VariableName><r:String>n\n</r:String>"
        "</l:VariableName></l:Variable>",
        "<l:CodeList><r:ID>c</r:ID><l:Code><r:Value>1</r:Value></l:Code>"
        "<l:Code codeValue='2'/>\n<l:Code><l:Code><r:Value>3</r:Value></l:Code>"
        "<r:Value>4</r:Value></l:Code></l:CodeList>",
        "<l:Variable><a><b><c><d><e>\nx</e></d></c></b></a><r:ID>v</r:ID></l:Variable>",
    ],
)
@pytest.mark.parametrize("pad", [65530, 70000])
def test_line_numbers_near_and_past_65535(tmp_path: Path, body: str, pad: int) -> None:
    """Small documents placed around libxml2's 16-bit line limit."""
    path = tmp_path / "lines.xml"
    path.write_text(
        '<i:FragmentInstance xmlns:i="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"'
        ' xmlns:l="ddi:logicalproduct:3_3">'
        + "\n" * pad
        + body
        + "</i:FragmentInstance>",
        encoding="utf-8",
    )
    try:
        rust = _rust(path.read_bytes(), "en")
    except core.Fallback:
        pytest.skip("handed back to lxml")
    assert rust == _python(path, "en")


# ---------------------------------------------------------------------------
# How ddi2sdmx chooses the reader
# ---------------------------------------------------------------------------


def test_files_the_rust_reader_hands_back(tmp_path: Path) -> None:
    """A DOCTYPE or another encoding: lxml reads it, the result is the same."""
    source = (ROOT / "tests" / "data" / "ddi33_instance.xml").read_text(
        encoding="utf-8"
    )
    body = source.split("?>", 1)[1] if source.startswith("<?xml") else source
    latin = tmp_path / "latin.xml"
    latin.write_bytes(
        ('<?xml version="1.0" encoding="ISO-8859-1"?>' + body).encode(
            "latin-1", "replace"
        )
    )
    doctype = tmp_path / "doctype.xml"
    doctype.write_text("<!DOCTYPE x>" + body, encoding="utf-8")
    for path in (latin, doctype):
        with pytest.raises(core.Fallback):
            core.parse_lifecycle(path.read_bytes(), NS33, "en", 10**9)
        _fmt, doc = read_document(path, "en")
        assert doc == _python(path, "en")


def test_reader_choice(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """DDI2SDMX_CORE picks the reader; on fails without the Rust one."""
    path = FIXTURES[0]
    calls: list[int] = []
    real = core.parse_lifecycle

    def counting(*args: Any) -> bytes:  # noqa: ANN401
        calls.append(1)
        return bytes(real(*args))

    monkeypatch.setattr(core, "parse_lifecycle", counting)
    for mode, used in (("auto", 1), ("on", 1), ("off", 0), ("", 1)):
        calls.clear()
        monkeypatch.setenv("DDI2SDMX_CORE", mode or "auto")
        read_document(path)
        assert len(calls) == used, mode
    monkeypatch.setenv("DDI2SDMX_CORE", "maybe")
    with pytest.raises(Ddi2SdmxError, match="auto, on or off"):
        read_document(path)

    import builtins

    real_import = builtins.__import__

    def no_core(name: str, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        if name == "ddi2sdmx_core":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_core)
    monkeypatch.setenv("DDI2SDMX_CORE", "auto")
    assert ddi_lifecycle.core() is None
    monkeypatch.setenv("DDI2SDMX_CORE", "on")
    with pytest.raises(Ddi2SdmxError, match="not installed"):
        ddi_lifecycle.core()


def test_large_files_stream_through_lxml(monkeypatch: pytest.MonkeyPatch) -> None:
    """Files over CORE_MAX_BYTES are not loaded into memory whole."""
    monkeypatch.setattr(ddi_lifecycle, "CORE_MAX_BYTES", 10)
    monkeypatch.setattr(core, "parse_lifecycle", None)  # would fail if called
    _fmt, doc = read_document(FIXTURES[0])
    assert doc.variables


def test_object_limit_message_is_the_same() -> None:
    """Past max_objects, both readers raise the same error."""
    messages = []
    for mode in ("on", "off"):
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("DDI2SDMX_CORE", mode)
            with (
                applied(InputLimits(max_objects=3)),
                pytest.raises(Ddi2SdmxError) as caught,
            ):
                read_document(FIXTURES[0])
        messages.append(caught.value.message)
    assert messages[0] == messages[1]
    assert "more than 3 DDI objects" in messages[0]
