"""SDMX information-model rules, checked on the message before writing.

The XML and JSON schemas check the shape of a message; these rules check
what the schemas cannot: that every reference resolves, IDs are unique
where the information model requires it, code hierarchies have no
cycles, and so on. They run on the format-neutral
:class:`~ddi2sdmx.backends.structure.StructureMessage`, so all three
output formats get the same checks. ``convert(..., validate=True)``
runs them.

Each rule has a stable ID, e.g. ``IM-REF-CODELIST``, used in messages and
listed in ``docs/en/mapping.md``.

---

Règles du modèle d'information SDMX, vérifiées sur le message avant
l'écriture : références résolues, IDs uniques, hiérarchies sans cycle.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass

from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Codelist,
    Localised,
    StructureMessage,
)
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = [
    "ID",
    "NCNAME_ID",
    "NESTED_NCNAME_ID",
    "RULES",
    "VERSION",
    "Finding",
    "Rule",
    "check_rules",
    "rule_errors",
]

# SDMX 3.0 common types (SDMXCommonReferences.xsd / SDMXCommon.xsd).
# ddi2sdmx.proofs proves each one accepts exactly the values the schema does.
ID = re.compile(r"[A-Za-z0-9_@$\-]+")
NCNAME_ID = re.compile(r"[A-Za-z][A-Za-z0-9_\-]*")
NESTED_NCNAME_ID = re.compile(r"[A-Za-z][A-Za-z0-9_\-]*(\.[A-Za-z][A-Za-z0-9_\-]*)*")
# VersionType: LegacyVersionNumberType or SemanticVersionNumberType. A
# version like 1.2.3.4 or 01 is not valid SDMX 3.0.
_LEGACY_VERSION = r"(0|[1-9]\d*)(\.(0|[1-9]\d*))?"
_SEMVER_PART = (
    r"(([A-Za-z\-]|([A-Za-z\-][A-Za-z0-9\-]+)|([A-Za-z0-9\-]+[A-Za-z\-][A-Za-z0-9\-]*))"
    r"|(0|[1-9][0-9]*))"
)
_SEMVER = rf"(0|[1-9]\d*)(\.(0|[1-9]\d*)){{2}}(\-{_SEMVER_PART}(\.{_SEMVER_PART})*)?"
VERSION = re.compile(rf"{_LEGACY_VERSION}|{_SEMVER}")
# BCP 47, the forms SDMX messages use: language, script, region, variants.
_LANGUAGE = re.compile(
    r"[a-zA-Z]{2,3}(-[a-zA-Z]{4})?(-([a-zA-Z]{2}|[0-9]{3}))?(-[a-zA-Z0-9]{5,8})*"
)
_TEXT_TYPES = frozenset(
    {"String", "Decimal", "Integer", "Boolean", "DateTime", "ObservationalTimePeriod"}
)


@dataclass(frozen=True, slots=True)
class Finding:
    """One broken rule: its ID and what is wrong."""

    rule: str
    message: str

    def __str__(self) -> str:
        """The finding as one line: ``[RULE] message``."""
        return f"[{self.rule}] {self.message}"


@dataclass(frozen=True, slots=True)
class Rule:
    """One information-model rule.

    Attributes:
        id: Stable ID, e.g. ``"IM-REF-CODELIST"``.
        title: What the rule requires, in English.
        title_fr: The same in French.
        check: Yields a message for each place the rule is broken.
    """

    id: str
    title: str
    title_fr: str
    check: Callable[[StructureMessage], Iterable[str]]


def _components(msg: StructureMessage) -> list[str]:
    ids = [c.id for c in msg.dimensions]
    if msg.time_dimension:
        ids.append(TIME_PERIOD)
    return ids + [c.id for c in msg.attributes] + [OBS_VALUE]


def _maintainables(msg: StructureMessage) -> Iterator[tuple[str, str]]:
    yield "concept scheme", msg.scheme_id
    yield "data structure", msg.dsd_id
    if msg.dataflow_id is not None:
        yield "dataflow", msg.dataflow_id
    for cl in msg.codelists:
        yield "codelist", cl.id


def _check_ids(msg: StructureMessage) -> Iterator[str]:
    if not NESTED_NCNAME_ID.fullmatch(msg.agency):
        yield f"agency {msg.agency!r} is not a valid agency ID"
    if not ID.fullmatch(msg.message_id):
        yield f"message ID {msg.message_id!r} is not a valid ID"
    for kind, artefact_id in _maintainables(msg):
        if not ID.fullmatch(artefact_id):
            yield f"{kind} ID {artefact_id!r} is not a valid ID"
    yield from _check_ncname_ids(msg)
    for cl in msg.codelists:
        for code in cl.codes:
            if not ID.fullmatch(code.id):
                yield f"code {code.id!r} in {cl.id} is not a valid ID"


def _check_ncname_ids(msg: StructureMessage) -> Iterator[str]:
    """Components and concepts need IDs that start with a letter."""
    named = [("component", c) for c in _components(msg)]
    named += [("concept", c.id) for c in msg.concepts]
    for kind, ident in named:
        if not NCNAME_ID.fullmatch(ident):
            yield f"{kind} ID {ident!r} must start with a letter (NCName)"


def _check_version(msg: StructureMessage) -> Iterator[str]:
    if not VERSION.fullmatch(msg.version):
        yield f"version {msg.version!r} is neither semantic (1.0.0) nor legacy (1.0)"


def _check_dimensions(msg: StructureMessage) -> Iterator[str]:
    if not msg.dimensions and not msg.time_dimension:
        yield f"data structure {msg.dsd_id} has no dimension"


def _duplicates(ids: Iterable[str]) -> list[str]:
    return sorted(i for i, n in Counter(ids).items() if n > 1)


def _check_unique(msg: StructureMessage) -> Iterator[str]:
    for dup in _duplicates(_components(msg)):
        yield f"component {dup} appears more than once in {msg.dsd_id}"
    for dup in _duplicates(c.id for c in msg.concepts):
        yield f"concept {dup} appears more than once in {msg.scheme_id}"
    for dup in _duplicates(cl.id for cl in msg.codelists):
        yield f"codelist {dup} is defined more than once"
    for cl in msg.codelists:
        for dup in _duplicates(code.id for code in cl.codes):
            yield f"code {dup} appears more than once in {cl.id}"


def _check_concept_identity(msg: StructureMessage) -> Iterator[str]:
    concepts = {c.id for c in msg.concepts} | {cid for cid, _ in msg.concept_refs}
    for comp in _components(msg):
        if comp not in concepts:
            yield f"component {comp} has no concept {comp} in {msg.scheme_id}"


def _check_representation(msg: StructureMessage) -> Iterator[str]:
    codelists = {cl.id: cl for cl in msg.codelists}
    for comp in (*msg.dimensions, *msg.attributes):
        if comp.codelist is None:
            if comp.text_type not in _TEXT_TYPES:
                yield f"component {comp.id} has unknown text type {comp.text_type!r}"
            continue
        found = codelists.get(comp.codelist)
        if found is None and comp.codelist in dict(msg.codelist_refs):
            continue  # reused from elsewhere
        if found is None:
            yield f"component {comp.id} uses codelist {comp.codelist}, not in message"
        elif not found.codes and comp in msg.dimensions:
            yield f"dimension {comp.id} uses empty codelist {comp.codelist}"


def find_cycle(cl: Codelist) -> list[str]:
    parent = {code.id: code.parent for code in cl.codes}
    for start in parent:
        seen = [start]
        at = parent[start]
        while at is not None and at in parent:
            if at in seen:
                return [*seen[seen.index(at) :], at]
            seen.append(at)
            at = parent[at]
    return []


def _check_hierarchy(msg: StructureMessage) -> Iterator[str]:
    for cl in msg.codelists:
        ids = {code.id for code in cl.codes}
        for code in cl.codes:
            if code.parent is not None and code.parent not in ids:
                yield f"code {code.id} in {cl.id} has unknown parent {code.parent}"
            if code.parent == code.id:
                yield f"code {code.id} in {cl.id} is its own parent"
        loop = find_cycle(cl)
        if loop and len(loop) > 2:
            yield f"codes in {cl.id} form a cycle: {' > '.join(loop)}"


def _named(msg: StructureMessage) -> Iterator[tuple[str, Localised]]:
    yield f"concept scheme {msg.scheme_id}", msg.scheme_names
    yield f"data structure {msg.dsd_id}", msg.dsd_names
    if msg.dataflow_id is not None:
        yield f"dataflow {msg.dataflow_id}", msg.dataflow_names
    for concept in msg.concepts:
        yield f"concept {concept.id}", concept.names
    for cl in msg.codelists:
        yield f"codelist {cl.id}", cl.names
        for code in cl.codes:
            yield f"code {code.id} in {cl.id}", code.names


def _check_names(msg: StructureMessage) -> Iterator[str]:
    for what, names in _named(msg):
        if not names:
            yield f"{what} has no name"
            continue
        for lang, text in names:
            if not text.strip():
                yield f"{what} has an empty {lang} name"
        for dup in _duplicates(lang for lang, _ in names):
            yield f"{what} has two {dup} names"


def _check_languages(msg: StructureMessage) -> Iterator[str]:
    langs = set(msg.languages)
    for _what, names in _named(msg):
        langs.update(lang for lang, _ in names)
    for concept in msg.concepts:
        langs.update(lang for lang, _ in concept.descriptions)
    for lang in sorted(langs):
        if not _LANGUAGE.fullmatch(lang):
            yield f"{lang!r} is not a language tag (BCP 47)"


#: Every rule, in the order they are checked.
RULES: tuple[Rule, ...] = (
    Rule(
        "IM-ID",
        "IDs follow the SDMX ID types",
        "Les IDs suivent les types d'ID SDMX",
        _check_ids,
    ),
    Rule(
        "IM-VERSION",
        "Versions are semantic (1.0.0) or legacy (1.0)",
        "Les versions sont sémantiques (1.0.0) ou anciennes (1.0)",
        _check_version,
    ),
    Rule(
        "IM-DSD-DIMENSION",
        "A data structure has at least one dimension",
        "Une structure de données a au moins une dimension",
        _check_dimensions,
    ),
    Rule(
        "IM-UNIQUE",
        "Components, concepts, codelists and codes are unique",
        "Composantes, concepts, listes de codes et codes sont uniques",
        _check_unique,
    ),
    Rule(
        "IM-REF-CONCEPT",
        "Every component's concept is in the concept scheme",
        "Le concept de chaque composante est dans le schéma de concepts",
        _check_concept_identity,
    ),
    Rule(
        "IM-REF-CODELIST",
        "Every coded component's codelist is in the message, non-empty for dimensions",
        "La liste de codes de chaque composante codée est dans le message",
        _check_representation,
    ),
    Rule(
        "IM-HIERARCHY",
        "Parent codes exist in the same codelist, with no cycle",
        "Les codes parents existent dans la même liste, sans cycle",
        _check_hierarchy,
    ),
    Rule(
        "IM-NAME",
        "Every artefact and item has a non-empty name, one per language",
        "Chaque artefact et élément a un nom non vide, un par langue",
        _check_names,
    ),
    Rule(
        "IM-LANGUAGE",
        "Language tags are BCP 47",
        "Les étiquettes de langue suivent BCP 47",
        _check_languages,
    ),
)


def check_rules(msg: StructureMessage) -> list[Finding]:
    """Every place ``msg`` breaks an information-model rule.

    ---

    Chaque endroit où ``msg`` enfreint une règle du modèle d'information.
    """
    return [Finding(rule.id, message) for rule in RULES for message in rule.check(msg)]


def rule_errors(msg: StructureMessage) -> None:
    """Raise if ``msg`` breaks any information-model rule.

    Raises:
        Ddi2SdmxError: Listing the first findings.
    """
    findings = check_rules(msg)
    if findings:
        shown = "\n  ".join(str(f) for f in findings[:10])
        more = f"\n  ... and {len(findings) - 10} more" if len(findings) > 10 else ""
        raise Ddi2SdmxError(f"SDMX information-model rules broken:\n  {shown}{more}")
