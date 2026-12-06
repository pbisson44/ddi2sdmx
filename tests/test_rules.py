"""SDMX information-model rules on the format-neutral message."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings

from ddi2sdmx import convert
from ddi2sdmx.backends.structure import Code, Codelist, Component, StructureMessage
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.rules import RULES, Finding, Rule, check_rules, rule_errors
from tests.helpers import structure_of
from tests.strategies import fragments, surveys, write_fragment_instance

DATA = Path(__file__).parent / "data"

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


@pytest.fixture(scope="module")
def message() -> StructureMessage:
    """A real message: two languages, codes, a Dataflow, TIME_PERIOD."""
    return structure_of(
        convert(
            DATA / "series_two_waves.xml",
            physical_instance="pi-2025",
            lang=["en", "fr"],
            dataflow=True,
            time_dimension=True,
        )
    )


def _ids(msg: StructureMessage) -> set[str]:
    return {f.rule for f in check_rules(msg)}


def test_rules_are_documented() -> None:
    """Rule IDs are unique, and each has an English and a French title."""
    assert len({r.id for r in RULES}) == len(RULES)
    assert all(r.id.startswith("IM-") and r.title and r.title_fr for r in RULES)


@pytest.mark.parametrize("path", sorted(DATA.glob("*.xml")), ids=lambda p: p.name)
def test_every_fixture_follows_the_rules(path: Path) -> None:
    """What ddi2sdmx writes breaks no rule."""
    msg = convert(path, lang=["en", "fr"], dataflow=True, time_dimension=True)
    assert check_rules(structure_of(msg)) == []


def _codelist(msg: StructureMessage, **changes: Any) -> StructureMessage:  # noqa: ANN401
    first = dataclasses.replace(msg.codelists[0], **changes)
    return dataclasses.replace(msg, codelists=(first, *msg.codelists[1:]))


def _broken(msg: StructureMessage) -> list[tuple[str, StructureMessage]]:
    cl = msg.codelists[0]
    dim = msg.dimensions[0]
    two = cl.codes[:2]
    return [
        ("IM-ID", dataclasses.replace(msg, agency="1BAD")),
        ("IM-ID", dataclasses.replace(msg, dsd_id="has space")),
        ("IM-ID", _codelist(msg, codes=(Code("a b", (("en", "x"),)),))),
        (
            "IM-ID",
            dataclasses.replace(
                msg, dimensions=(dataclasses.replace(dim, id="9LIVES"),)
            ),
        ),
        ("IM-ID", dataclasses.replace(msg, message_id="no spaces allowed")),
        (
            "IM-UNIQUE",
            dataclasses.replace(msg, concepts=(msg.concepts[0], *msg.concepts)),
        ),
        ("IM-VERSION", dataclasses.replace(msg, version="v1")),
        (
            "IM-DSD-DIMENSION",
            dataclasses.replace(msg, dimensions=(), time_dimension=False),
        ),
        ("IM-UNIQUE", dataclasses.replace(msg, attributes=(dim,))),
        ("IM-UNIQUE", _codelist(msg, codes=(cl.codes[0], cl.codes[0]))),
        ("IM-UNIQUE", dataclasses.replace(msg, codelists=(cl, cl))),
        ("IM-REF-CONCEPT", dataclasses.replace(msg, concepts=msg.concepts[1:])),
        (
            "IM-REF-CODELIST",
            dataclasses.replace(
                msg,
                dimensions=(
                    dataclasses.replace(dim, codelist="CL_MISSING"),
                    *msg.dimensions[1:],
                ),
            ),
        ),
        ("IM-REF-CODELIST", _codelist(msg, codes=())),
        (
            "IM-REF-CODELIST",
            dataclasses.replace(
                msg,
                attributes=(Component("X", None, "Colour"), *msg.attributes),
            ),
        ),
        (
            "IM-HIERARCHY",
            _codelist(msg, codes=(dataclasses.replace(two[0], parent="NOPE"), two[1])),
        ),
        (
            "IM-HIERARCHY",
            _codelist(msg, codes=(dataclasses.replace(two[0], parent=two[0].id),)),
        ),
        (
            "IM-HIERARCHY",
            _codelist(
                msg,
                codes=(
                    dataclasses.replace(two[0], parent=two[1].id),
                    dataclasses.replace(two[1], parent=two[0].id),
                ),
            ),
        ),
        ("IM-NAME", dataclasses.replace(msg, dsd_names=())),
        ("IM-NAME", dataclasses.replace(msg, dsd_names=(("en", " "),))),
        ("IM-NAME", dataclasses.replace(msg, dsd_names=(("en", "a"), ("en", "b")))),
        ("IM-LANGUAGE", dataclasses.replace(msg, languages=("english",))),
    ]


def test_each_rule_catches_its_case(message: StructureMessage) -> None:
    """Breaking the message one way at a time trips the matching rule."""
    assert check_rules(message) == []
    for rule, broken in _broken(message):
        assert rule in _ids(broken), rule


def test_rule_errors_lists_findings(message: StructureMessage) -> None:
    """rule_errors raises naming the rules, and counts what it cut."""
    rule_errors(message)
    many = dataclasses.replace(
        message,
        codelists=tuple(
            dataclasses.replace(cl, names=()) for cl in message.codelists * 6
        ),
    )
    with pytest.raises(Ddi2SdmxError, match=r"(?s)\[IM-NAME\].*\.\.\. and \d+ more"):
        rule_errors(many)
    assert str(Finding("IM-X", "why")) == "[IM-X] why"


def test_convert_validate_runs_the_rules(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """validate=True checks the rules before writing."""
    import ddi2sdmx.rules as rules

    always = Rule("IM-TEST", "t", "t", lambda _msg: ["always broken"])
    monkeypatch.setattr(rules, "RULES", (*rules.RULES, always))
    with pytest.raises(Ddi2SdmxError, match=r"\[IM-TEST\] always broken"):
        convert(DATA / "ddi33_instance.xml", validate=True)
    convert(DATA / "ddi33_instance.xml")  # without validate: not checked


def test_cycle_detection_ignores_unknown_parents() -> None:
    """A chain leaving the codelist is not a cycle (IM-HIERARCHY reports
    the unknown parent separately)."""
    from ddi2sdmx.rules import find_cycle

    cl = Codelist(
        "CL", (("en", "c"),), (Code("A", (("en", "a"),), "B"), Code("B", (), "Z"))
    )
    assert find_cycle(cl) == []


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(survey=surveys())
def test_random_surveys_follow_the_rules(survey: Any, tmp_path_factory: Any) -> None:  # noqa: ANN401
    """Whatever the survey, what ddi2sdmx writes breaks no rule."""
    path = tmp_path_factory.mktemp("rules") / "s.xml"
    path.write_bytes(write_fragment_instance(fragments(survey)))
    msg = convert(path, lang=["en", "fr"], dataflow=True, time_dimension=True)
    assert check_rules(structure_of(msg)) == []
