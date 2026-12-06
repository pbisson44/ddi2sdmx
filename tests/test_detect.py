"""Tests for ddi2sdmx.parser.detect."""

from __future__ import annotations

from pathlib import Path

import pytest

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.parser.detect import build_ns, detect_ddi_version


def test_detect_returns_33_for_lfs(lfs_xml_path: Path) -> None:
    """LFS.xml is DDI-L 3.3 — detect_ddi_version must return '3.3'."""
    assert detect_ddi_version(lfs_xml_path) == "3.3"


def test_detect_raises_on_garbage(garbage_xml: Path) -> None:
    """A non-XML file must raise Ddi2SdmxError with a clear message."""
    with pytest.raises(Ddi2SdmxError) as exc_info:
        detect_ddi_version(garbage_xml)
    msg_lower = exc_info.value.message.lower()
    assert "valid xml" in msg_lower or "not found" in msg_lower


def test_detect_raises_on_missing_file(missing_file: Path) -> None:
    """A missing file must raise Ddi2SdmxError with 'File not found'."""
    with pytest.raises(Ddi2SdmxError) as exc_info:
        detect_ddi_version(missing_file)
    assert "File not found" in exc_info.value.message


def test_detect_raises_on_unknown_namespace(tmp_path: Path) -> None:
    """XML that uses no known DDI-L namespace raises Ddi2SdmxError."""
    unknown = tmp_path / "unknown.xml"
    unknown.write_text(
        '<?xml version="1.0"?><root xmlns="urn:unknown:ns"><child/></root>',
        encoding="utf-8",
    )
    with pytest.raises(Ddi2SdmxError) as exc_info:
        detect_ddi_version(unknown)
    assert "Unrecognised" in exc_info.value.message


def test_build_ns_returns_dict_for_33() -> None:
    """build_ns('3.3') must return a dict with all expected keys."""
    ns = build_ns("3.3")
    for key in ("r", "lp", "pi", "dc", "inst"):
        assert key in ns
    assert "3_3" in ns["r"]


def test_build_ns_raises_on_unknown() -> None:
    """build_ns with an unknown version must raise Ddi2SdmxError."""
    with pytest.raises(Ddi2SdmxError):
        build_ns("9.9")


def test_detect_version_via_tag_namespace(tmp_path: Path) -> None:
    """detect_ddi_version returns version when root element tag uses r namespace."""
    f = tmp_path / "tagged.xml"
    f.write_text(
        '<r:Root xmlns:r="ddi:reusable:3_3"><r:ID>test</r:ID></r:Root>',
        encoding="utf-8",
    )
    assert detect_ddi_version(f) == "3.3"
