"""Writing SDMX-ML 3.0 loses nothing: read(render(m)) == normal_form(m)."""

from __future__ import annotations

import tempfile
import warnings
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from ddi2sdmx import convert
from ddi2sdmx.backends.roundtrip import normal_form, read
from ddi2sdmx.backends.sdmx_ml30 import render
from ddi2sdmx.backends.structure import Ref, StructureMessage
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.store import Store
from tests.strategies import Survey, fragments, surveys, write_fragment_instance

DATA = Path(__file__).parent / "data"
FIXTURES = sorted(DATA.glob("*.xml"))
SETTINGS: list[dict[str, Any]] = [
    {},
    {
        "lang": ["en", "fr"],
        "dataflow": True,
        "time_dimension": True,
        "study_urn": "urn:x",
    },
    {"lang": ["fr", "en", "de"], "artefact_version": "2.1.0-rc.1"},
]


def _message(path: Path, **kwargs: Any) -> StructureMessage:  # noqa: ANN401
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        msg = convert(path, **kwargs).structure
    assert msg is not None
    return msg


def _assert_round_trip(msg: StructureMessage) -> None:
    data = render(msg)
    assert read(data) == normal_form(msg)
    assert render(normal_form(msg)) == data
    assert normal_form(normal_form(msg)) == normal_form(msg)


@pytest.mark.parametrize("kwargs", SETTINGS, ids=["plain", "full", "three-langs"])
@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_round_trip_on_every_fixture(path: Path, kwargs: dict[str, Any]) -> None:
    _assert_round_trip(_message(path, **kwargs))


def test_round_trip_with_reuse() -> None:
    msg = _message(
        DATA / "ddi33_instance.xml",
        reuse_concepts={"PROV": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"},
    )
    first = msg.codelists[0]
    reused = replace(
        msg,
        codelists=msg.codelists[1:],
        codelist_refs=((first.id, Ref("SDMX", "CL_AREA", "1.0")),),
    )
    _assert_round_trip(reused)
    back = read(render(reused))
    assert back.codelist_refs == (("SDMX:CL_AREA(1.0)", Ref("SDMX", "CL_AREA", "1.0")),)
    assert back.concept_refs == (
        ("PROV", Ref("SDMX", "CROSS_DOMAIN_CONCEPTS", "1.0", "FREQ")),
    )


@settings(max_examples=25, deadline=None)
@given(survey=surveys(), bilingual=st.booleans(), dataflow=st.booleans())
def test_round_trip_on_generated_surveys(
    survey: Survey, bilingual: bool, dataflow: bool
) -> None:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "survey.xml"
        path.write_bytes(write_fragment_instance(fragments(survey)))
        msg = _message(
            path,
            lang=["en", "fr"] if bilingual else "en",
            dataflow=dataflow,
            time_dimension=True,
        )
    _assert_round_trip(msg)


@settings(max_examples=15, deadline=None)
@given(survey=surveys())
def test_store_round_trip_keeps_what_is_written(survey: Survey) -> None:
    """A release kept in the store comes back writing the same structures."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "survey.xml"
        path.write_bytes(write_fragment_instance(fragments(survey)))
        msg = _message(path, lang=["en", "fr"], dataflow=True)
    with Store() as store:
        root = store.put_message(msg)
        back = store.load_message(root, msg.prepared)
        assert back.message_id == msg.message_id
        assert render(back) == render(msg)


def test_read_refuses_what_is_not_a_ddi2sdmx_message() -> None:
    with pytest.raises(Ddi2SdmxError, match="well-formed"):
        read(b"<a>")
    with pytest.raises(Ddi2SdmxError, match=r"no .*Header"):
        read(b"<a/>")
