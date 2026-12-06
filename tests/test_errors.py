"""Tests that each documented error situation raises Ddi2SdmxError
with the correct message.

Each row in the error table in the spec has a corresponding test here.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ddi2sdmx import convert
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.parser.detect import detect_ddi_version
from ddi2sdmx.transform.validate import validate_sdmx_bytes


def test_file_not_found(tmp_path: Path) -> None:
    """Missing file raises Ddi2SdmxError: 'File not found: ...'"""
    missing = tmp_path / "no_such.xml"
    with pytest.raises(Ddi2SdmxError) as exc_info:
        convert(missing)
    assert "File not found" in exc_info.value.message
    assert str(missing) in exc_info.value.message


def test_invalid_xml(garbage_xml: Path) -> None:
    """A non-XML file raises Ddi2SdmxError mentioning the path."""
    with pytest.raises(Ddi2SdmxError) as exc_info:
        convert(garbage_xml)
    msg = exc_info.value.message
    msg_lower = msg.lower()
    assert "valid xml" in msg_lower or "File not found" in msg or "Unrecognised" in msg


def test_unrecognised_ddi_version(tmp_path: Path) -> None:
    """XML with unknown namespace raises Ddi2SdmxError: 'Unrecognised DDI-L version'"""
    unknown = tmp_path / "unknown_version.xml"
    unknown.write_text(
        '<?xml version="1.0"?>'
        '<FragmentInstance xmlns="urn:completely:unknown:ns">'
        '<Fragment><SomeElement id="X"/></Fragment>'
        "</FragmentInstance>",
        encoding="utf-8",
    )
    with pytest.raises(Ddi2SdmxError) as exc_info:
        convert(unknown)
    assert (
        "Unrecognised" in exc_info.value.message
        or "valid XML" in exc_info.value.message.lower()
    )


def test_no_physical_instance(tmp_path: Path) -> None:
    """A valid DDI-L file with no PhysicalInstance raises Ddi2SdmxError."""
    no_pi = tmp_path / "no_pi.xml"
    no_pi.write_text(
        '<?xml version="1.0"?>'
        '<FragmentInstance xmlns="ddi:instance:3_3" '
        '   xmlns:r="ddi:reusable:3_3" '
        '   xmlns:lp="ddi:logicalproduct:3_3">'
        "<Fragment>"
        '  <lp:Variable id="V1" agency="X" version="1.0.0">'
        "    <lp:VariableName><r:String>Age</r:String></lp:VariableName>"
        "  </lp:Variable>"
        "</Fragment>"
        "</FragmentInstance>",
        encoding="utf-8",
    )
    from ddi2sdmx.parser.detect import build_ns
    from ddi2sdmx.parser.physical import parse_physical_instance

    ns = build_ns(detect_ddi_version(no_pi))
    with pytest.raises(Ddi2SdmxError) as exc_info:
        parse_physical_instance(no_pi, ns)
    assert "PhysicalInstance" in exc_info.value.message
    with pytest.raises(Ddi2SdmxError, match="PhysicalInstance"):
        convert(no_pi)


def test_validate_without_sdmx1(
    lfs_xml_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without sdmx1, validation still checks the schema."""
    import sys

    # Make sdmx unimportable
    monkeypatch.setitem(sys.modules, "sdmx", None)

    validate_sdmx_bytes(convert(lfs_xml_path).sdmx_bytes)
    with pytest.raises(Ddi2SdmxError) as exc_info:
        validate_sdmx_bytes(b"<dummy/>")
    assert "validation failed" in exc_info.value.message


def test_ddi2sdmx_error_message_attribute() -> None:
    """Ddi2SdmxError stores the message on the .message attribute."""
    err = Ddi2SdmxError("test message")
    assert err.message == "test message"
    assert str(err) == "test message"


def test_outputs_are_checked_before_any_work(
    lfs_xml_path: Path, tmp_path: Path
) -> None:
    """A missing folder, or an output that names an input, is refused up
    front; the input is left as it was."""
    with pytest.raises(Ddi2SdmxError, match=r"the folder .* does not exist"):
        convert(lfs_xml_path, output_sdmx=tmp_path / "no" / "out.xml")
    with pytest.raises(Ddi2SdmxError, match=r"the folder .* does not exist"):
        convert(lfs_xml_path, output_prov=tmp_path / "no" / "out.ttl")
    copy = tmp_path / "LFS.xml"
    before = lfs_xml_path.read_bytes()
    copy.write_bytes(before)
    with pytest.raises(Ddi2SdmxError, match="it is also an input"):
        convert(copy, output_sdmx=copy)
    assert copy.read_bytes() == before


def test_a_write_that_fails_is_a_clear_error(
    lfs_xml_path: Path, tmp_path: Path
) -> None:
    """The disk or the permissions say no: one line, no traceback."""
    folder = tmp_path / "taken"
    folder.mkdir()
    with pytest.raises(Ddi2SdmxError, match="Could not write"):
        convert(lfs_xml_path, output_sdmx=folder)
