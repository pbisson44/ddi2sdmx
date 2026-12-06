"""A typed mapping file: rules that say what each variable becomes.

Instead of listing dimensions and reuse pairs by hand, a mapping file
states rules once, for every survey that follows them::

    # mapping.toml
    [[rule]]
    when = { name = "FREQ" }
    role = "dimension"
    concept = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"
    codelist = "SDMX:CL_FREQ(1.0)"

    [[rule]]
    when = { name = "AGE*", coded = true }
    role = "dimension"

    [[rule]]
    when = { representation = "Numeric" }
    role = "attribute"

Each variable takes the **first** rule whose ``when`` it meets (every
condition given must hold): ``name`` and ``label`` are shell patterns
(``AGE*``, ``*income*``), compared without case; ``coded`` asks for a
codelist or its absence; ``representation`` is the DDI representation
(``Code``, ``Numeric``, ``Text``, ``DateTime``, in any case). A rule gives the
variable a ``role`` (``dimension`` or ``attribute``) and may reuse an
existing ``concept`` (``AGENCY:SCHEME(VERSION).ID``) and, for a coded
variable, ``codelist`` (``AGENCY:ID(VERSION)``).

**Typed.** The file is checked before anything runs: unknown keys, bad
roles, malformed references and empty ``when`` tables are errors with
the rule number. Against a document, :func:`compile_mapping` also
refuses a codelist on an uncoded variable, lists the rules nothing
matched, and :meth:`Compiled.explain` says which rule decided each
variable. Variables no rule matches become attributes when a
dimension rule matched some variable; otherwise the default applies
(every coded variable a dimension), and :attr:`Compiled.notes` says so.

---

Un fichier de correspondance typé : des règles qui disent ce que devient
chaque variable (rôle, concept et liste de codes réutilisés).
"""

from __future__ import annotations

import fnmatch
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import Variable

if TYPE_CHECKING:
    from ddi2sdmx.transform.sdmx_builder import SdmxComponent

__all__ = ["Compiled", "Mapping", "Rule", "When", "compile_mapping", "load_mapping"]


class When(BaseModel):
    """Conditions a variable must all meet for a rule to apply."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str | None = Field(None, description="Shell pattern on the variable name.")
    label: str | None = Field(None, description="Shell pattern on its label.")
    coded: bool | None = Field(None, description="Has a codelist (or not).")
    representation: Literal["Code", "Numeric", "Text", "DateTime"] | None = None

    @field_validator("representation", mode="before")
    @classmethod
    def _any_case(cls, value: object) -> object:
        """``numeric`` means ``Numeric``: names are compared without case."""
        if isinstance(value, str):
            for known in ("Code", "Numeric", "Text", "DateTime"):
                if value.casefold() == known.casefold():
                    return known
        return value

    @model_validator(mode="after")
    def _not_empty(self) -> When:
        if all(v is None for v in self.model_dump().values()):
            raise ValueError("when needs at least one condition")
        return self

    def matches(self, var: Variable) -> bool:
        """Whether ``var`` meets every condition given."""
        if self.name is not None and not fnmatch.fnmatch(
            var.name.casefold(), self.name.casefold()
        ):
            return False
        if self.label is not None and not fnmatch.fnmatch(
            (var.label or "").casefold(), self.label.casefold()
        ):
            return False
        if self.coded is not None and bool(var.codelist_ref) != self.coded:
            return False
        return self.representation is None or (
            _representation(var).casefold() == self.representation.casefold()
        )


def _representation(var: Variable) -> str:
    return "Code" if var.codelist_ref else (var.representation_type or "Text")


class Rule(BaseModel):
    """What the variables a rule matches become."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    when: When
    role: Literal["dimension", "attribute"]
    concept: str | None = Field(None, description="AGENCY:SCHEME(VERSION).CONCEPT")
    codelist: str | None = Field(None, description="AGENCY:ID(VERSION)")

    @model_validator(mode="after")
    def _references(self) -> Rule:
        from ddi2sdmx.reuse import parse_ref

        try:
            if self.concept is not None:
                parse_ref(self.concept, item=True)
            if self.codelist is not None:
                parse_ref(self.codelist, item=False)
        except Ddi2SdmxError as exc:
            raise ValueError(exc.message) from None
        return self


class Mapping(BaseModel):
    """A mapping file: its rules, in order."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    rule: list[Rule] = Field(default_factory=list)

    @property
    def rules(self) -> list[Rule]:
        """The rules, in the order they are tried."""
        return self.rule


def load_mapping(path: Path | str) -> Mapping:
    """Read and check a mapping file.

    Raises:
        Ddi2SdmxError: If the file is missing, not TOML, or breaks a type;
            the message names the rule and the key.
    """
    path = Path(path)
    if not path.is_file():
        raise Ddi2SdmxError(f"Mapping file not found: {path}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise Ddi2SdmxError(f"{path.name} is not valid TOML: {exc}") from exc
    try:
        return Mapping.model_validate(data)
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first["loc"])
        if where.startswith("rule."):
            parts = where.split(".")
            where = f"rule {int(parts[1]) + 1}" + (
                f", {'.'.join(parts[2:])}" if len(parts) > 2 else ""
            )
        message = str(first["msg"]).removeprefix("Value error, ")
        raise Ddi2SdmxError(f"{path.name}: {where}: {message}") from None


@dataclass
class Compiled:
    """A mapping applied to one document's variables.

    Attributes:
        dimensions: Names of the variables that become dimensions, or
            ``None`` to keep the default.
        decided: Variable name to the number (from 1) of the rule that
            decided it; variables no rule matched are absent.
        concepts: Variable name to the concept it reuses.
        codelists: Variable name to the codelist it reuses.
        unused: Numbers of the rules no variable matched.
        notes: Why roles the rules give were not used: no dimension rule
            matched, or there is none, so the default applies.
    """

    dimensions: list[str] | None
    decided: dict[str, int] = field(default_factory=dict)
    concepts: dict[str, str] = field(default_factory=dict)
    codelists: dict[str, str] = field(default_factory=dict)
    unused: list[int] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def explain(self, variables: Sequence[Variable]) -> list[str]:
        """One line per variable: what it became and why."""
        dims = set(self.dimensions or ())
        lines = []
        for var in variables:
            rule = self.decided.get(var.name)
            role = "dimension" if var.name in dims else "attribute"
            if self.dimensions is None:
                role = "default"
            why = f"rule {rule}" if rule else "no rule"
            extra = "".join(
                f"  {kind} {ref[var.name]}"
                for kind, ref in (
                    ("concept", self.concepts),
                    ("codelist", self.codelists),
                )
                if var.name in ref
            )
            lines.append(f"{var.name:20} {role:9}  {why}{extra}")
        return lines

    def reuse(
        self, components: Sequence[SdmxComponent]
    ) -> tuple[dict[str, str], dict[str, str]]:
        """Reuse settings for :func:`ddi2sdmx.convert` from the planned ``components``.

        They are keyed by component ID, and by local codelist ID.
        """
        concepts: dict[str, str] = {}
        codelists: dict[str, str] = {}
        for comp in components:
            name = comp.variable.name
            if name in self.concepts:
                concepts[comp.id] = self.concepts[name]
            if name in self.codelists and comp.codelist_id:
                codelists[comp.codelist_id] = self.codelists[name]
        return concepts, codelists


def compile_mapping(mapping: Mapping, variables: Sequence[Variable]) -> Compiled:
    """Decide each variable's role and reuse from ``mapping``.

    Raises:
        Ddi2SdmxError: If a rule reuses a codelist for an uncoded variable.
    """
    names_dimension = any(r.role == "dimension" for r in mapping.rules)
    result = Compiled(dimensions=[] if names_dimension else None)
    used: set[int] = set()
    for var in variables:
        for number, rule in enumerate(mapping.rules, start=1):
            if not rule.when.matches(var):
                continue
            used.add(number)
            if var.name in result.decided:
                break  # the same name in another wave: first decision holds
            result.decided[var.name] = number
            if rule.codelist and not var.codelist_ref:
                raise Ddi2SdmxError(
                    f"Rule {number} reuses codelist {rule.codelist} for "
                    f"{var.name}, which has no codelist."
                )
            if rule.role == "dimension" and result.dimensions is not None:
                result.dimensions.append(var.name)
            if rule.concept:
                result.concepts[var.name] = rule.concept
            if rule.codelist:
                result.codelists[var.name] = rule.codelist
            break
    result.unused = [n for n in range(1, len(mapping.rules) + 1) if n not in used]
    result.notes = _notes(mapping, result)
    if result.dimensions == []:
        result.dimensions = None  # no dimension rule matched: the default
    return result


_DEFAULT = "the default applies (every coded variable is a dimension)."


def _notes(mapping: Mapping, result: Compiled) -> list[str]:
    """Say when the roles the rules give are not used, and why."""
    attribute_rules = [
        n for n, r in enumerate(mapping.rules, start=1) if r.role == "attribute"
    ]
    if result.dimensions == []:
        return [f"No dimension rule matches a variable, so {_DEFAULT}"]
    if result.dimensions is None and attribute_rules:
        numbers = ", ".join(map(str, attribute_rules))
        return [
            f"Attribute rules ({numbers}) change nothing without a dimension "
            f"rule, so {_DEFAULT}"
        ]
    return []
