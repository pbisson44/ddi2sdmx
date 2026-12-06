"""Z3 proofs that written IDs and versions fit the SDMX-ML 3.0 schema."""

from __future__ import annotations

import re

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError

z3 = pytest.importorskip("z3")

from ddi2sdmx.proofs import (  # noqa: E402 - after the skip
    THEOREMS,
    Theorem,
    prove,
    prove_all,
    regex,
    xsd_patterns,
)


def test_every_theorem_is_proved() -> None:
    results = prove_all()
    assert len(results) == len(THEOREMS) >= 9
    assert [r.theorem.name for r in results if not r.proved] == []


def test_a_false_theorem_gets_a_counterexample() -> None:
    loose = prove(Theorem("x", r"[A-Za-z0-9_@$\-]+", "NCNameIDType", "test"))
    assert not loose.proved
    assert loose.direction == "too loose"
    assert loose.counterexample is not None
    assert not re.fullmatch(r"[A-Za-z][A-Za-z0-9_\-]*", loose.counterexample)
    strict = prove(Theorem("y", r"[A-Z]+", "IDType", "test", both_ways=True))
    assert not strict.proved
    assert strict.direction == "too strict"


def test_the_old_version_rule_was_too_loose() -> None:
    """The IM-VERSION check before the proofs: 1.2.3.4 passed it."""
    old = (
        r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(\-[0-9A-Za-z\-]+(\.[0-9A-Za-z\-]+)*)?"
        r"|[0-9]+(\.[0-9]+)*"
    )
    result = prove(Theorem("old", old, "VersionType", "test", both_ways=True))
    assert not result.proved
    assert result.direction == "too loose"


def test_patterns_come_from_the_schema() -> None:
    assert xsd_patterns("IDType") == (
        (r"[A-Za-z0-9_@$\-]+(\.[A-Za-z0-9_@$\-]+)*",),
        (r"[A-Za-z0-9_@$\-]+",),
    )
    assert len(xsd_patterns("NCNameIDType")) == 3
    assert len(xsd_patterns("VersionType")) == 1  # a union: one group
    assert len(xsd_patterns("VersionType")[0]) == 2
    with pytest.raises(Ddi2SdmxError, match="No simple type"):
        xsd_patterns("NoSuchType")


PATTERNS = sorted(
    {p for t in THEOREMS for g in xsd_patterns(t.xsd_type) for p in g}
    | {t.produced for t in THEOREMS}
    | {r"a.b", r"[^=]+", r"x{2,3}", r"y{2,}", r"(ab|c)?d"}
)


@settings(max_examples=300, deadline=None)
@given(
    pattern=st.sampled_from(PATTERNS),
    text=st.text(st.sampled_from("aZ09_-.@$=\n1xyCLd"), max_size=12),
)
def test_translation_agrees_with_python(pattern: str, text: str) -> None:
    """The XSD-to-Z3 translation means what the pattern means, so a proof
    is about the real pattern."""
    member = z3.simplify(z3.InRe(z3.StringVal(text), regex(pattern)))
    expected = re.fullmatch(pattern, text) is not None
    assert z3.is_true(member) == expected, (pattern, text)


def test_unsupported_regex_syntax_is_refused() -> None:
    for bad in (r"\w+", "(a", "[ab", "a)b"):
        with pytest.raises(Ddi2SdmxError):
            regex(bad)


def test_cli_prove() -> None:
    run = CliRunner().invoke(main, ["prove"])
    assert run.exit_code == 0, run.output
    assert run.output.count("proved") == len(THEOREMS)


def test_cli_prove_reports_a_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    import ddi2sdmx.proofs as proofs

    monkeypatch.setattr(
        proofs, "THEOREMS", (Theorem("bad", "[0-9]+", "NCNameIDType", "test"),)
    )
    run = CliRunner().invoke(main, ["prove"])
    assert run.exit_code == 1
    assert "FAILS (too loose" in run.output


def test_proofs_need_z3(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    monkeypatch.setitem(sys.modules, "z3", None)
    with pytest.raises(Ddi2SdmxError, match=r"ddi2sdmx\[proofs\]"):
        regex("a")
    run = CliRunner().invoke(main, ["prove"])
    assert run.exit_code == 1
