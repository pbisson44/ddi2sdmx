"""Hostile or unexpected input fails safely and clearly."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx import __version__, convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.parser.detect import detect_ddi_version
from ddi2sdmx.transform.validate import validate_sdmx_bytes

_OPEN = (
    '<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"'
    ' xmlns:lp="ddi:logicalproduct:3_3" xmlns:pi="ddi:physicalinstance:3_3">'
    "<Fragment><pi:PhysicalInstance><r:ID>PI</r:ID></pi:PhysicalInstance>"
    "</Fragment>"
)


def _write(tmp_path: Path, text: str, name: str = "in.xml") -> Path:
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_external_entity_is_not_read(tmp_path: Path) -> None:
    """An XXE payload never pulls a local file into the output."""
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP-SECRET", encoding="utf-8")
    f = _write(
        tmp_path,
        f'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY s SYSTEM "{secret.as_uri()}">]>'
        + _OPEN
        + "<Fragment><lp:Variable><r:ID>V1</r:ID>"
        "<lp:VariableName><r:String>V</r:String></lp:VariableName>"
        "<r:Label><r:Content>&s;</r:Content></r:Label></lp:Variable></Fragment>"
        "</FragmentInstance>",
    )
    with pytest.raises(Ddi2SdmxError, match="declares XML entities") as caught:
        convert(f, time_dimension=True)
    assert "TOP-SECRET" not in caught.value.message


def test_entity_bomb_fails_cleanly(tmp_path: Path) -> None:
    """A "billion laughs" file raises Ddi2SdmxError instead of hanging."""
    ents = '<!ENTITY a0 "lol">' + "".join(
        f'<!ENTITY a{i} "{f"&a{i - 1};" * 10}">' for i in range(1, 10)
    )
    f = _write(
        tmp_path,
        f'<?xml version="1.0"?><!DOCTYPE x [{ents}]>'
        + _OPEN
        + "<Fragment><lp:Variable><r:ID>V1</r:ID>"
        "<r:Label><r:Content>&a9;</r:Content></r:Label></lp:Variable></Fragment>"
        "</FragmentInstance>",
    )
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        convert(f)


@pytest.mark.parametrize("sandbox", [False, True])
def test_entities_are_refused_wherever_the_file_is_read(
    tmp_path: Path, sandbox: bool
) -> None:
    """A questionnaire, the schema check and the sandbox refuse them too,
    rather than dropping the text the entity stood for."""
    from ddi2sdmx.input_validation import input_errors
    from ddi2sdmx.sandbox import available

    if sandbox and not available():
        pytest.skip("the sandbox needs POSIX")
    good = Path(__file__).parent / "data" / "ddi33_instance.xml"
    text = good.read_text(encoding="utf-8")
    declaration, rest = text.split("\n", 1)
    hostile = _write(
        tmp_path, declaration + '\n<!DOCTYPE x [<!ENTITY e "Sex">]>\n' + rest
    )
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        convert(hostile, sandbox=sandbox)
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        convert(good, questionnaire_path=hostile, sandbox=sandbox)
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        input_errors(hostile)


_BOMB = '<!ENTITY a0 "lol">' + "".join(
    f'<!ENTITY a{i} "{f"&a{i - 1};" * 10}">' for i in range(1, 10)
)


@pytest.mark.parametrize(
    ("entities", "used"),
    [(_BOMB, "&a9;"), ('<!ENTITY a "&b;"><!ENTITY b "&a;">', "&a;")],
    ids=["bomb", "loop"],
)
def test_entities_the_parser_stops_get_the_same_answer(
    tmp_path: Path, entities: str, used: str
) -> None:
    """From lxml 6.2 on, libxml2 can stop a bomb or a loop before the first
    element: the file is still refused for its entities, not called
    invalid XML."""
    from ddi2sdmx.input_validation import input_errors

    good = Path(__file__).parent / "data" / "ddi33_instance.xml"
    text = good.read_text(encoding="utf-8")
    declaration, rest = text.split("\n", 1)
    tag = '<r:Content xml:lang="en">'
    rest = rest.replace(tag, tag + used, 1)
    hostile = _write(tmp_path, declaration + f"\n<!DOCTYPE x [{entities}]>\n" + rest)
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        convert(hostile)
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        convert(good, questionnaire_path=hostile)
    with pytest.raises(Ddi2SdmxError, match="declares XML entities"):
        input_errors(hostile)


def test_a_document_too_deep_is_still_invalid_xml(tmp_path: Path) -> None:
    """libxml2 gives depth the same error code as entity amplification:
    only the latter is reported as entities."""
    f = _write(tmp_path, _OPEN + "<a>" * 300 + "</a>" * 300 + "</FragmentInstance>")
    with pytest.raises(Ddi2SdmxError, match="Excessive depth"):
        convert(f)


def test_a_doctype_that_only_names_a_dtd_is_read(tmp_path: Path) -> None:
    """Some exports name an external DTD. It is never loaded, so the file
    reads as if it had none."""
    good = Path(__file__).parent / "data" / "ddi33_instance.xml"
    text = good.read_text(encoding="utf-8")
    declaration, rest = text.split("\n", 1)
    named = _write(
        tmp_path,
        declaration
        + '\n<!DOCTYPE FragmentInstance SYSTEM "http://x.invalid/a.dtd">\n'
        + rest,
        good.name,  # the DSD is named after the file
    )
    when = datetime(2026, 1, 1, tzinfo=UTC)
    assert (
        convert(named, prepared=when).sdmx_bytes
        == convert(good, prepared=when).sdmx_bytes
    )


def test_truncated_file_fails_instead_of_losing_data(tmp_path: Path) -> None:
    """Malformed XML is an error, not silently skipped content."""
    f = _write(tmp_path, _OPEN + "<Fragment><lp:Variable><r:ID>V1</r:ID>")
    with pytest.raises(Ddi2SdmxError, match="valid XML"):
        convert(f)


def test_validator_does_not_expand_entities() -> None:
    """validate_sdmx_bytes refuses entity tricks in the SDMX it checks."""
    bomb = (
        b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "x">]>'
        b"<mes:Structure xmlns:mes='http://www.sdmx.org/resources/sdmxml/"
        b"schemas/v3_0/message'>&a;</mes:Structure>"
    )
    with pytest.raises(Ddi2SdmxError):
        validate_sdmx_bytes(bomb)


@pytest.mark.parametrize(
    ("root", "expected"),
    [
        ('<codeBook xmlns="ddi:codebook:2_5"/>', "DDI-Codebook"),
        ('<DDIInstance xmlns="ddi:instance:3_0" xmlns:r="ddi:reusable:3_0"/>', "3.0"),
        (
            "<Structure xmlns="
            '"http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message"/>',
            "SDMX-ML",
        ),
    ],
)
def test_unsupported_formats_are_named(
    tmp_path: Path, root: str, expected: str
) -> None:
    """Files in other standards get a message naming the standard."""
    f = _write(tmp_path, root)
    with pytest.raises(Ddi2SdmxError, match=expected):
        detect_ddi_version(f)


def test_cli_version() -> None:
    """ddi2sdmx --version prints the package version."""
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_cli_prints_warnings_cleanly(tmp_path: Path) -> None:
    """Warnings appear once as a plain 'Warning:' line, without file paths."""
    f = _write(
        tmp_path,
        _OPEN + "<Fragment><lp:Variable><r:ID>V1</r:ID></lp:Variable></Fragment>"
        "</FragmentInstance>",
    )
    result = CliRunner().invoke(main, ["convert", "--physical", str(f)])
    assert result.exit_code == 0
    lines = [ln for ln in result.stderr.splitlines() if ln.startswith("Warning:")]
    assert len(lines) == 1
    assert "no dimensions" in lines[0]
    assert ".py:" not in result.stderr
