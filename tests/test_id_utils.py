"""ID helpers: SDMX IDs from DDI names."""

from __future__ import annotations

from ddi2sdmx.transform.id_utils import sdmx_id


def test_sdmx_id_empty_string() -> None:
    """sdmx_id('') returns 'EMPTY', a valid NCName ID."""
    assert sdmx_id("") == "EMPTY"
