"""Proofs, with the Z3 solver, that what ddi2sdmx writes fits SDMX.

Tests show a rule holds for the inputs they try; a proof shows it holds
for every input. Each :class:`Theorem` here says that every string of one
regular language (the shape of what ddi2sdmx writes) belongs to another
(a pattern of the official SDMX-ML 3.0 schema, read from the bundled
XSD). Z3 decides it over all strings, of any length: either no
counterexample exists, or it gives one.

What the proofs cover, and what they do not:

- The *shapes* are the promises of the ID helpers: :func:`ncname_id`
  returns ``[A-Za-z][A-Za-z0-9_-]*``, and so on. That the code keeps
  them is checked by the contracts of ``tests/contracts_id.py``
  (Hypothesis on every run, CrossHair symbolically).
- The *patterns* are taken from the schema files themselves, so a schema
  update that narrows a pattern breaks a proof, not a release.
- An XSD type derived by restriction must match the patterns of every
  type it derives from; each theorem names all of them.

Run them with ``ddi2sdmx prove``. Install with
``pip install 'ddi2sdmx[proofs]'``.

---

Preuves, avec le solveur Z3, que ce qu'écrit ddi2sdmx respecte SDMX :
chaque forme d'identifiant produite est incluse dans les motifs du schéma
officiel, pour toutes les chaînes possibles.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any

from lxml import etree

from ddi2sdmx import rules as _rules
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = ["THEOREMS", "Result", "Theorem", "prove", "prove_all", "xsd_patterns"]

_XS = "{http://www.w3.org/2001/XMLSchema}"


def _z3() -> Any:  # noqa: ANN401 - z3 is untyped
    try:
        import z3
    except ImportError:
        raise Ddi2SdmxError("Proofs need Z3: pip install 'ddi2sdmx[proofs]'.") from None
    return z3


@cache
def xsd_patterns(type_name: str) -> tuple[tuple[str, ...], ...]:
    """The patterns a value of an SDMX-ML 3.0 simple type must match.

    One group per restriction step, most general type first: a value must
    match one pattern of every group (patterns of one step are
    alternatives; steps add up). A union type is one group of its
    members' patterns.

    Raises:
        Ddi2SdmxError: If the bundled schema has no such type.
    """
    types = _simple_types()
    if type_name not in types:
        raise Ddi2SdmxError(f"No simple type {type_name} in the SDMX-ML 3.0 schema.")
    union = types[type_name].find(f"{_XS}union")
    if union is not None:
        members = (union.get("memberTypes") or "").split()
        return (
            tuple(
                p
                for member in members
                for group in xsd_patterns(member.split(":")[-1])
                for p in group
            ),
        )
    groups: list[tuple[str, ...]] = []
    current = type_name
    while current in types:
        restriction = types[current].find(f"{_XS}restriction")
        if restriction is None:
            break
        found = tuple(str(p.get("value")) for p in restriction.findall(f"{_XS}pattern"))
        if found:
            groups.insert(0, found)
        current = (restriction.get("base") or "").split(":")[-1]
    return tuple(groups)


@cache
def _simple_types() -> dict[str, etree._Element]:
    folder = files("ddi2sdmx").joinpath("schemas", "sdmx_ml30")
    types: dict[str, etree._Element] = {}
    for name in ("SDMXCommonReferences.xsd", "SDMXCommon.xsd"):
        root = etree.parse(str(folder.joinpath(name))).getroot()
        for simple in root.iter(f"{_XS}simpleType"):
            if simple.get("name"):
                types.setdefault(str(simple.get("name")), simple)
    return types


class _Regex:
    r"""Translate the XSD regular expressions SDMX uses into Z3 regexes.

    Covers literals, escapes (``\.``, ``\-``, ``\d``), character
    classes with ranges and ``^``, groups, ``|``, and the quantifiers
    ``* + ?`` and ``{n}``, ``{n,}``, ``{n,m}``. XSD patterns match the
    whole value, so there are no anchors.
    """

    def __init__(self, pattern: str) -> None:
        self.z3 = _z3()
        self.text = pattern
        self.at = 0

    def parse(self) -> Any:  # noqa: ANN401
        result = self._alternation()
        if self.at != len(self.text):
            raise Ddi2SdmxError(f"Unsupported regex syntax at {self.at}: {self.text}")
        return result

    def _peek(self) -> str | None:
        return self.text[self.at] if self.at < len(self.text) else None

    def _alternation(self) -> Any:  # noqa: ANN401
        options = [self._sequence()]
        while self._peek() == "|":
            self.at += 1
            options.append(self._sequence())
        return options[0] if len(options) == 1 else self.z3.Union(*options)

    def _sequence(self) -> Any:  # noqa: ANN401
        parts = []
        while self._peek() not in (None, "|", ")"):
            parts.append(self._quantified())
        if not parts:
            return self.z3.Re(self.z3.StringVal(""))
        return parts[0] if len(parts) == 1 else self.z3.Concat(*parts)

    def _quantified(self) -> Any:  # noqa: ANN401
        z3 = self.z3
        atom = self._atom()
        while (c := self._peek()) in ("*", "+", "?", "{"):
            self.at += 1
            if c == "*":
                atom = z3.Star(atom)
            elif c == "+":
                atom = z3.Plus(atom)
            elif c == "?":
                atom = z3.Option(atom)
            else:
                end = self.text.index("}", self.at)
                low, _, high = self.text[self.at : end].partition(",")
                self.at = end + 1
                if not _:
                    atom = z3.Loop(atom, int(low), int(low))
                elif high:
                    atom = z3.Loop(atom, int(low), int(high))
                else:
                    atom = z3.Concat(z3.Loop(atom, int(low), int(low)), z3.Star(atom))
        return atom

    def _atom(self) -> Any:  # noqa: ANN401
        z3 = self.z3
        c = self.text[self.at]
        self.at += 1
        if c == "(":
            inner = self._alternation()
            if self._peek() != ")":
                raise Ddi2SdmxError(f"Unclosed group in {self.text}")
            self.at += 1
            return inner
        if c == "[":
            return self._class()
        if c == ".":
            return self._not_newline()
        if c == "\\":
            return self._escape(self.text[self.at - 1 : self.at + 1], in_class=False)
        return z3.Re(z3.StringVal(c))

    def _not_newline(self) -> Any:  # noqa: ANN401
        z3 = self.z3
        any_char = z3.AllChar(z3.ReSort(z3.StringSort()))
        newline = z3.Union(z3.Re(z3.StringVal("\n")), z3.Re(z3.StringVal("\r")))
        return z3.Intersect(any_char, z3.Complement(newline))

    def _escape(self, _: str, in_class: bool) -> Any:  # noqa: ANN401
        z3 = self.z3
        c = self.text[self.at]
        self.at += 1
        if c == "d":
            return z3.Range("0", "9")
        if c in ".-\\[]()|*+?{}^$/=:":
            return z3.Re(z3.StringVal(c))
        raise Ddi2SdmxError(f"Unsupported escape \\{c} in {self.text}")

    def _class(self) -> Any:  # noqa: ANN401
        z3 = self.z3
        negate = self._peek() == "^"
        if negate:
            self.at += 1
        members = []
        while (c := self._peek()) != "]":
            if c is None:
                raise Ddi2SdmxError(f"Unclosed class in {self.text}")
            self.at += 1
            if c == "\\":
                members.append(self._escape("", in_class=True))
                continue
            if self._peek() == "-" and self.text[self.at + 1] != "]":
                high = self.text[self.at + 1]
                self.at += 2
                members.append(z3.Range(c, high))
            else:
                members.append(z3.Re(z3.StringVal(c)))
        self.at += 1
        union = members[0] if len(members) == 1 else z3.Union(*members)
        if not negate:
            return union
        return z3.Intersect(
            z3.AllChar(z3.ReSort(z3.StringSort())), z3.Complement(union)
        )


def regex(pattern: str) -> Any:  # noqa: ANN401
    """The Z3 regular expression of an XSD ``pattern``."""
    return _Regex(pattern).parse()


@dataclass(frozen=True, slots=True)
class Theorem:
    """Every string of shape ``produced`` matches every pattern of ``xsd_type``.

    ``xsd_type`` names a simple type of the bundled SDMX-ML 3.0 XSD.

    Attributes:
        name: Short name.
        produced: Regex of what ddi2sdmx writes (XSD regex syntax).
        xsd_type: The SDMX-ML 3.0 simple type it must be valid as.
        source: Which code produces it, for the report.
        both_ways: Also prove the converse: every valid value has the
            shape (for validators, which must be neither looser nor
            stricter than the schema).
    """

    name: str
    produced: str
    xsd_type: str
    source: str
    both_ways: bool = False


@dataclass(frozen=True, slots=True)
class Result:
    """The outcome of one proof.

    Either ``proved``, or a ``counterexample`` with a ``direction``:
    ``"too loose"`` when the shape allows an invalid value, ``"too strict"``
    when it refuses a valid one.
    """

    theorem: Theorem
    proved: bool
    counterexample: str | None
    patterns: tuple[str, ...]
    direction: str | None = None


_NCNAME = r"[A-Za-z][A-Za-z0-9_\-]*"

#: What ddi2sdmx promises about the IDs and versions it writes.
THEOREMS: tuple[Theorem, ...] = (
    Theorem("ncname-ids", _NCNAME, "NCNameIDType", "id_utils.ncname_id / sdmx_id"),
    Theorem("codelist-ids", r"CL_[A-Z0-9_\-]+", "NCNameIDType", "id_utils.cl_id"),
    Theorem("code-ids", r"[A-Za-z0-9_@$\-]+", "IDType", "id_utils.code_id"),
    Theorem(
        "agency-ids",
        rf"{_NCNAME}(\.{_NCNAME})*",
        "NestedNCNameIDType",
        "id_utils.agency_id",
    ),
    Theorem("default-version", r"1\.0\.0", "VersionType", "convert(artefact_version=)"),
    # The checks of ddi2sdmx.rules: exactly the schema's values, no more.
    Theorem("rule-id", _rules.ID.pattern, "IDType", "rules (IM-ID)", True),
    Theorem(
        "rule-ncname", _rules.NCNAME_ID.pattern, "NCNameIDType", "rules (IM-ID)", True
    ),
    Theorem(
        "rule-agency",
        _rules.NESTED_NCNAME_ID.pattern,
        "NestedNCNameIDType",
        "rules (IM-ID)",
        True,
    ),
    Theorem(
        "rule-version",
        _rules.VERSION.pattern,
        "VersionType",
        "rules (IM-VERSION)",
        True,
    ),
)


def prove(theorem: Theorem, timeout_ms: int = 20_000) -> Result:
    """Prove one theorem, or find a string that breaks it.

    Raises:
        Ddi2SdmxError: If Z3 can decide neither way in time.
    """
    z3 = _z3()
    groups = xsd_patterns(theorem.xsd_type)
    valid = (
        z3.Intersect(*[_union_of(g) for g in groups])
        if len(groups) > 1
        else (_union_of(groups[0]))
    )
    shape = regex(theorem.produced)
    checks = [("too loose", shape, valid)]
    if theorem.both_ways:
        checks.append(("too strict", valid, shape))
    flat = tuple(p for group in groups for p in group)
    for direction, inside, outside in checks:
        found = _escapee(inside, outside, timeout_ms, theorem.name)
        if found is not None:
            return Result(theorem, False, found, flat, direction)
    return Result(theorem, True, None, flat)


def _escapee(inside: Any, outside: Any, timeout_ms: int, name: str) -> str | None:  # noqa: ANN401
    """A string in ``inside`` but not in ``outside``, or ``None``."""
    z3 = _z3()
    x = z3.String("x")
    solver = z3.Solver()
    solver.set("timeout", timeout_ms)
    solver.add(z3.InRe(x, inside), z3.Not(z3.InRe(x, outside)))
    verdict = solver.check()
    if verdict == z3.unsat:
        return None
    if verdict == z3.sat:
        return str(solver.model()[x].as_string())
    raise Ddi2SdmxError(f"Z3 could not decide {name} in time.")


def _union_of(group: Sequence[str]) -> Any:  # noqa: ANN401
    z3 = _z3()
    parts = [regex(p) for p in group]
    return parts[0] if len(parts) == 1 else z3.Union(*parts)


def prove_all(theorems: Sequence[Theorem] | None = None) -> list[Result]:
    """Prove every theorem in ``theorems`` (by default :data:`THEOREMS`)."""
    return [prove(t) for t in (THEOREMS if theorems is None else theorems)]
