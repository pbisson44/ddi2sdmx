"""Reuse codelists and concepts that already exist: the SDMX COG, a registry.

A DSD that uses ``SDMX:CL_FREQ(1.0)`` instead of its own copy of the same
codes is easier to compare and combine with other data. ddi2sdmx never
swaps an artefact on its own: :func:`suggest` proposes, and you choose in
the config file::

    reuse_codelists = { CL_FREQ = "SDMX:CL_FREQ(1.0)" }
    reuse_concepts = { FREQ = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ" }
    reuse_from = ["registry_codelists.xml"]   # more references, optional

The reused codelists and concepts are then left out of the message, and
its components refer to them. :func:`apply_reuse` checks that each target
exists in the references and that a reused codelist has every code the
variable uses.

References come from the SDMX Content-Oriented Guidelines common set
bundled with ddi2sdmx (``CL_DECIMALS``, ``CL_FREQ``, ``CL_CONF_STATUS``,
``CL_OBS_STATUS``, ``CL_UNIT_MULT`` and ``CROSS_DOMAIN_CONCEPTS``, all
version 1.0), and from any SDMX-ML 2.1 or 3.0 structure files you add,
such as an export from your registry.

---

Réutilise des listes de codes et des concepts existants (COG SDMX,
registre) : ddi2sdmx propose, vous choisissez dans la configuration.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from importlib.resources import files
from pathlib import Path

from ddi2sdmx.backends.structure import (
    OBS_VALUE,
    TIME_PERIOD,
    Codelist,
    Localised,
    Ref,
    StructureMessage,
)
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.registry.diff import Artefact, Item, Snapshot, snapshot

__all__ = [
    "Suggestion",
    "apply_reuse",
    "load_references",
    "parse_ref",
    "suggest",
]

_REF = re.compile(
    r"(?P<agency>[A-Za-z][A-Za-z0-9_\-]*(?:\.[A-Za-z][A-Za-z0-9_\-]*)*)"
    r":(?P<id>[A-Za-z0-9_@$\-]+)\((?P<version>[0-9A-Za-z.+\-]+)\)"
    r"(?:\.(?P<item>[A-Za-z0-9_@$\-]+))?"
)


def parse_ref(text: str, item: bool) -> Ref:
    """Read ``AGENCY:ID(VERSION)``, or with ``.ITEM`` when ``item``.

    Raises:
        Ddi2SdmxError: If ``text`` is not written that way.
    """
    found = _REF.fullmatch(text.strip())
    if found is None or (found["item"] is None) == item:
        shape = "AGENCY:SCHEME(VERSION).CONCEPT" if item else "AGENCY:ID(VERSION)"
        raise Ddi2SdmxError(f"{text!r} is not a reference like {shape}.")
    return Ref(found["agency"], found["id"], found["version"], found["item"])


def load_references(paths: Iterable[Path | str] = (), cog: bool = True) -> Snapshot:
    """Codelists and concept schemes that may be reused.

    Args:
        paths: SDMX-ML 2.1 or 3.0 structure files.
        cog: Include the bundled SDMX COG common set.

    Raises:
        Ddi2SdmxError: If a file is missing or not an SDMX structure message.
    """
    sources: list[bytes] = []
    if cog:
        cog_file = files("ddi2sdmx").joinpath(
            "schemas", "sdmx_cog", "common-structure.xml"
        )
        sources.append(cog_file.read_bytes())
    for path in map(Path, paths):
        if not path.exists():
            raise Ddi2SdmxError(f"File not found: {path}")
        sources.append(path.read_bytes())
    merged = Snapshot()
    for data in sources:
        merged.artefacts.update(snapshot(data).artefacts)
    return merged


@dataclass(frozen=True, slots=True)
class Suggestion:
    """A proposed reuse.

    Attributes:
        kind: ``"codelist"`` or ``"concept"``.
        local: The local codelist ID, or the component ID.
        ref: What to reuse instead.
        score: How sure: 1.0 for the same codes or ID.
        why: The evidence, in words.
    """

    kind: str
    local: str
    ref: Ref
    score: float
    why: str

    def config_line(self) -> str:
        """The line to put in the ``reuse_codelists`` or ``reuse_concepts`` table."""
        return f'{self.local} = "{self.ref}"'


def _norm(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", plain.casefold())


def _names(texts: Localised | tuple[tuple[str, str], ...]) -> set[str]:
    return {_norm(t) for _, t in texts if _norm(t)}


def _codelists(refs: Snapshot) -> list[Artefact]:
    return [a for a in refs.artefacts.values() if a.kind == "Codelist"]


def _schemes(refs: Snapshot) -> list[Artefact]:
    return [a for a in refs.artefacts.values() if a.kind == "ConceptScheme"]


def _components(msg: StructureMessage) -> list[str]:
    ids = [c.id for c in (*msg.dimensions, *msg.attributes)]
    if msg.time_dimension:
        ids.append(TIME_PERIOD)
    return [*ids, OBS_VALUE]


def suggest(msg: StructureMessage, refs: Snapshot) -> list[Suggestion]:
    """Codelists and concepts of ``msg`` that the references already have.

    A codelist is proposed when every local code ID is in the reference
    codelist and at least half of the codes have the same name there
    (names compared without case, accents or punctuation), or when the
    code IDs are exactly the same. A concept is proposed when a reference
    concept has the component's ID, or the same name. What ``msg`` already
    reuses is not proposed again.

    Returns:
        The best proposal for each local codelist and component, most
        certain first.

    ---

    Les listes de codes et concepts de ``msg`` que les références ont déjà.
    """
    found: list[Suggestion] = []
    for cl in msg.codelists:
        best = _best(_codelist_match(cl, ref_cl) for ref_cl in _codelists(refs))
        if best is not None:
            found.append(best)
    names = {c.id: _names(c.names) for c in msg.concepts}
    reused = {local for local, _ in msg.concept_refs}
    for comp in [c for c in _components(msg) if c not in reused]:
        best = _best(
            _concept_match(comp, names.get(comp, set()), scheme, concept_id, item)
            for scheme in _schemes(refs)
            for concept_id, item in scheme.items.items()
        )
        if best is not None:
            found.append(best)
    found.sort(key=lambda s: (-s.score, s.kind, s.local))
    return found


def _best(candidates: Iterable[Suggestion | None]) -> Suggestion | None:
    """The first candidate with the highest score, if any."""
    best: Suggestion | None = None
    for candidate in candidates:
        if candidate is not None and (best is None or candidate.score > best.score):
            best = candidate
    return best


def _codelist_match(cl: Codelist, ref_cl: Artefact) -> Suggestion | None:
    """How well the reference codelist ``ref_cl`` can stand for ``cl``."""
    local_ids = {code.id for code in cl.codes}
    if not local_ids or not local_ids <= set(ref_cl.items):
        return None
    same = sum(
        1
        for code in cl.codes
        if _names(code.names) & _names(ref_cl.items[code.id].names)
    )
    agreement = same / len(cl.codes)
    exact = local_ids == set(ref_cl.items)
    if agreement < 0.5 and not exact:
        return None
    # Identical code IDs count for half; names for the rest.
    score = round((1.0 + agreement) / 2 if exact else agreement, 2)
    why = (
        f"all {len(local_ids)} codes are in it"
        + (", exactly" if exact else f" (of {len(ref_cl.items)})")
        + f"; {same} of {len(cl.codes)} names agree"
    )
    return Suggestion(
        "codelist", cl.id, Ref(ref_cl.agency, ref_cl.id, ref_cl.version), score, why
    )


def _concept_match(
    comp: str,
    comp_names: set[str],
    scheme: Artefact,
    concept_id: str,
    item: Item,
) -> Suggestion | None:
    """A reference concept for component ``comp``: same ID, else same name."""
    ref = Ref(scheme.agency, scheme.id, scheme.version, concept_id)
    if concept_id == comp:
        return Suggestion("concept", comp, ref, 1.0, "same ID")
    if comp_names & _names(item.names):
        return Suggestion("concept", comp, ref, 0.8, "same name")
    return None


_NOT_IN_REFS = (
    "it is not in the references. Add a file that defines it to reuse_from "
    "(--reuse-from on the command line)."
)


def apply_reuse(
    msg: StructureMessage,
    refs: Snapshot,
    codelists: Mapping[str, str] | None = None,
    concepts: Mapping[str, str] | None = None,
) -> StructureMessage:
    """Make ``msg`` refer to existing codelists and concepts.

    Args:
        msg: The message to change.
        refs: The references, from :func:`load_references`.
        codelists: Local codelist ID to ``AGENCY:ID(VERSION)``.
        concepts: Component ID to ``AGENCY:SCHEME(VERSION).CONCEPT``.

    Returns:
        The message without the reused artefacts, its components pointing
        at them, and a new content fingerprint as message ID.

    Raises:
        Ddi2SdmxError: If a local codelist or component does not exist, a
            target is not in the references, or a reused codelist lacks
            codes the variable uses.

    ---

    Fait référencer par ``msg`` des listes de codes et concepts existants.
    """
    local_lists = {cl.id: cl for cl in msg.codelists}
    codelist_refs = [
        (local, _codelist_ref(local, text, local_lists, refs))
        for local, text in sorted((codelists or {}).items())
    ]
    known = set(_components(msg))
    concept_refs = [
        (local, _concept_ref(local, text, known, refs))
        for local, text in sorted((concepts or {}).items())
    ]
    if not codelist_refs and not concept_refs:
        return msg
    from ddi2sdmx.backends.structure import fingerprint_source
    from ddi2sdmx.reproducible import content_id

    reused_lists = {local for local, _ in codelist_refs}
    reused_concepts = {local for local, _ in concept_refs}
    body = replace(
        msg,
        message_id="",
        codelists=tuple(cl for cl in msg.codelists if cl.id not in reused_lists),
        concepts=tuple(c for c in msg.concepts if c.id not in reused_concepts),
        codelist_refs=(*msg.codelist_refs, *codelist_refs),
        concept_refs=(*msg.concept_refs, *concept_refs),
    )
    return replace(body, message_id=content_id(fingerprint_source(body)))


def _codelist_ref(
    local: str, text: str, local_lists: Mapping[str, Codelist], refs: Snapshot
) -> Ref:
    """The reference codelist to use for ``local``, checked."""
    ref = parse_ref(text, item=False)
    cl = local_lists.get(local)
    if cl is None:
        raise Ddi2SdmxError(
            f"Cannot reuse a codelist for {local}: there is no codelist "
            f"{local} in this DSD (it has "
            f"{', '.join(sorted(local_lists)) or 'none'})."
        )
    why = f"Cannot reuse codelist {ref} for {local}"
    target = refs.find("Codelist", ref.agency, ref.id)
    if target is None:
        raise Ddi2SdmxError(f"{why}: {_NOT_IN_REFS}")
    if target.version != ref.version:
        raise Ddi2SdmxError(
            f"{why}: the references have version {target.version} only."
        )
    missing = sorted({code.id for code in cl.codes} - set(target.items))
    if missing:
        raise Ddi2SdmxError(
            f"{why}: it lacks codes {', '.join(missing)} that {local} uses."
        )
    return ref


def _concept_ref(local: str, text: str, known: set[str], refs: Snapshot) -> Ref:
    """The reference concept to use for component ``local``, checked."""
    ref = parse_ref(text, item=True)
    if local not in known:
        raise Ddi2SdmxError(
            f"Cannot reuse a concept for {local}: there is no component "
            f"{local} in this DSD."
        )
    why = f"Cannot reuse concept {ref} for {local}"
    scheme = refs.find("ConceptScheme", ref.agency, ref.id)
    if scheme is not None and scheme.version != ref.version:
        raise Ddi2SdmxError(
            f"{why}: the references have {ref.agency}:{ref.id} version "
            f"{scheme.version} only."
        )
    if scheme is None or ref.item not in scheme.items:
        raise Ddi2SdmxError(f"{why}: {_NOT_IN_REFS}")
    return ref
