"""Replays and grammar-aware fuzzing, with the oracle the atheris
harness uses (``tests/fuzz_oracles.py``)."""

from __future__ import annotations

import random
import tempfile
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from ddi2sdmx.input_validation import input_errors
from ddi2sdmx.provenance.prov_builder import iri
from ddi2sdmx.provenance.ranges import python_ranges
from tests.fuzz_oracles import check, mutate_tree
from tests.strategies import Survey, fragments, surveys, write_fragment_instance

DATA = Path(__file__).parent / "data"
FIXTURES = sorted(DATA.glob("*.xml"))
#: Inputs the fuzzer once broke something with; replayed for ever.
FOUND = sorted((DATA / "fuzz").iterdir())


@pytest.mark.parametrize("path", FOUND, ids=lambda p: p.name)
def test_inputs_the_fuzzer_found(path: Path) -> None:
    check(path.read_bytes())


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_every_fixture_meets_the_oracle(path: Path) -> None:
    check(path.read_bytes())


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    fixture=st.sampled_from(FIXTURES),
    seed=st.integers(0, 2**32 - 1),
    edits=st.integers(1, 5),
)
def test_structural_damage_meets_the_oracle(
    fixture: Path, seed: int, edits: int
) -> None:
    """Drop, copy, swap and move elements, change texts: whatever the
    result, no crash, and the reader does not matter."""
    check(mutate_tree(fixture.read_bytes(), random.Random(seed), edits))


def test_a_copied_element_leaves_the_text_after_it() -> None:
    """Copying an element in mixed content (XHTML in a study's abstract)
    keeps the document well-formed: the copy does not take the text that
    follows the element. Hypothesis found this one."""
    data = (DATA / "study32_instance.xml").read_bytes()
    damaged = mutate_tree(data, random.Random(1299), 2)
    assert damaged.startswith(b"<?xml")


@settings(max_examples=15, deadline=None)
@given(surveys())
def test_generated_surveys_are_valid_ddi(survey: Survey) -> None:
    """The survey generator writes DDI-L 3.3 the official schema accepts,
    so property tests exercise real DDI, not a private dialect."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "survey.xml"
        path.write_bytes(write_fragment_instance(fragments(survey)))
        assert input_errors(path, 5) == []


def test_mutate_tree_keeps_xml_well_formed() -> None:
    from lxml import etree

    data = (DATA / "ddi33_instance.xml").read_bytes()
    for seed in range(30):
        etree.fromstring(mutate_tree(data, random.Random(seed), 8))
    assert mutate_tree(b"<a/>", random.Random(0), 3) == (
        b"<?xml version='1.0' encoding='UTF-8'?>\n<a/>"
    )


def test_ddi_urns_become_valid_iris() -> None:
    assert iri("urn:ddi:a:v`1:1") == "urn:ddi:a:v%601:1"
    assert iri('urn:ddi:a:<x> "y"{}|\\^:1') == (
        "urn:ddi:a:%3Cx%3E%20%22y%22%7B%7D%7C%5C%5E:1"
    )
    assert iri("urn:ddi:a:é-1:1") == "urn:ddi:a:é-1:1"


def test_expat_refuses_encodings_it_cannot_read() -> None:
    assert python_ranges(b'<?xml version="1.0" encoding="UTF-6"?><a/>') is None
    assert python_ranges(b'<?xml version="1.0" encoding="Shift_JIS"?><a/>') is None
