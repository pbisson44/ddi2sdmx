"""Mapping proposals from Claude, checked before you see them.

Some choices need judgment the rules in :mod:`ddi2sdmx.reuse` cannot
make: which variables identify an observation, or that a variable called
``REF_PERIOD_TYPE`` means the SDMX ``FREQ`` concept. ``ddi2sdmx suggest
--ai`` asks Claude, and treats the answer as a proposal only:

- **Constrained.** The answer must follow a JSON Schema whose every ID is
  an ``enum`` of the real candidates, so Claude can only pick among the
  components, codelists and concepts that exist.
- **Checked again.** Each proposal is re-checked here: a reused codelist
  must hold every code the variable uses (as :func:`~ddi2sdmx.reuse.apply_reuse`
  requires), dimensions must be coded variables. Failures are dropped and
  listed.
- **Never applied.** Proposals are printed as config lines with Claude's
  reasons; nothing changes until you paste them.

**What is sent.** Metadata only, to the Anthropic API: the names, labels
and codes of the variables, codelists and concepts, and the candidate
references. No data. Nothing is sent without ``--ai``. Credentials are
read by the ``anthropic`` package from the environment
(``ANTHROPIC_API_KEY``, or an ``ant auth login`` profile). Install with
``pip install 'ddi2sdmx[ai]'``.

---

Propositions de correspondance de Claude, vérifiées avant affichage et
jamais appliquées d'office. Seules des métadonnées sont envoyées.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from ddi2sdmx.backends.structure import OBS_VALUE, TIME_PERIOD, StructureMessage
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.registry.diff import Snapshot

__all__ = ["MODEL", "AiProposal", "AiProposals", "ask_claude", "build_request"]

#: The Claude model asked.
MODEL = "claude-opus-5-5"

#: Placeholder when a list of candidates is empty: an enum cannot be.
_NONE = "-"

#: Most codes shown per codelist; enough to recognise one.
_MAX_CODES = 40

_SYSTEM = """\
You help a statistical agency turn survey metadata (DDI) into an SDMX data
structure definition. You get the components ddi2sdmx planned, with their
names, labels and codes, and reference codelists and concepts that already
exist (the SDMX Content-Oriented Guidelines set and, sometimes, the agency's
own registry).

Propose, only where you are confident:
1. dimensions: the coded variables that together identify one observation
   (classification variables such as sex, age group, region, time-related
   codes); leave out measures, weights, flags and identifiers of a person.
2. codelists: a reference codelist that means the same as a local one. Every
   local code must exist in the reference with the same meaning.
3. concepts: a reference concept that means the same as a component.

Give a short reason for each, naming the evidence (labels, codes). It is
better to propose nothing than something doubtful: a person reviews every
proposal, and a wrong one costs more than a missing one. Never translate or
invent labels."""


@dataclass(frozen=True, slots=True)
class AiProposal:
    """One proposal: what, for which local ID, and why."""

    kind: str  # "dimension", "codelist" or "concept"
    local: str
    reference: str
    reason: str

    def config_line(self) -> str:
        """The config-table entry it would become."""
        return f'{self.local} = "{self.reference}"'


@dataclass(slots=True)
class AiProposals:
    """What Claude proposed, after the checks.

    Attributes:
        proposals: Proposals that passed every check.
        rejected: Proposals dropped, with the reason.
        notes: Claude's own caveats, if any.
        model: The model that answered.
    """

    proposals: list[AiProposal] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)
    notes: str = ""
    model: str = MODEL

    def dimensions(self) -> list[str]:
        """The proposed dimensions, in the order given."""
        return [p.local for p in self.proposals if p.kind == "dimension"]

    def config(self) -> str:
        """The proposals as config lines to paste, with reasons as comments."""
        lines: list[str] = []
        dims = self.dimensions()
        if dims:
            lines.append("dimensions = [" + ", ".join(f'"{d}"' for d in dims) + "]")
        for kind, table in (
            ("codelist", "reuse_codelists"),
            ("concept", "reuse_concepts"),
        ):
            chosen = [p for p in self.proposals if p.kind == kind]
            if chosen:
                lines += [f"# {p.local}: {p.reason}" for p in chosen]
                lines.append(
                    f"{table} = {{ " + ", ".join(p.config_line() for p in chosen) + " }"
                )
        return "\n".join(lines)


def _components(msg: StructureMessage) -> list[str]:
    ids = [c.id for c in (*msg.dimensions, *msg.attributes)]
    if msg.time_dimension:
        ids.append(TIME_PERIOD)
    return [*ids, OBS_VALUE]


def _names(texts: tuple[tuple[str, str], ...]) -> dict[str, str]:
    return {lang or "und": text for lang, text in texts}


def _context(msg: StructureMessage, refs: Snapshot) -> dict[str, Any]:
    """The metadata sent: components, local codelists and references."""
    concepts = {c.id: c for c in msg.concepts}
    codelists = {cl.id: cl for cl in msg.codelists}

    def component(comp_id: str, codelist: str | None) -> dict[str, Any]:
        concept = concepts.get(comp_id)
        return {
            "id": comp_id,
            "names": _names(concept.names) if concept else {},
            "descriptions": _names(concept.descriptions) if concept else {},
            "codelist": codelist,
        }

    return {
        "components": [
            *(component(c.id, c.codelist) for c in (*msg.dimensions, *msg.attributes)),
        ],
        "local_codelists": [
            {
                "id": cl.id,
                "names": _names(cl.names),
                "codes": {c.id: _names(c.names) for c in cl.codes[:_MAX_CODES]},
                "more_codes": max(0, len(cl.codes) - _MAX_CODES),
            }
            for cl in codelists.values()
        ],
        "reference_codelists": [
            {
                "ref": f"{a.agency}:{a.id}({a.version})",
                "names": _names(a.names),
                "codes": {
                    k: _names(i.names) for k, i in list(a.items.items())[:_MAX_CODES]
                },
            }
            for a in refs.artefacts.values()
            if a.kind == "Codelist"
        ],
        "reference_concepts": [
            {"ref": f"{a.agency}:{a.id}({a.version}).{k}", "names": _names(i.names)}
            for a in refs.artefacts.values()
            if a.kind == "ConceptScheme"
            for k, i in a.items.items()
        ],
    }


def _enum(values: list[str]) -> dict[str, Any]:
    return {"type": "string", "enum": values or [_NONE]}


def _schema(context: dict[str, Any], msg: StructureMessage) -> dict[str, Any]:
    """The answer's shape; every ID is one of the real candidates."""
    coded = [c.id for c in (*msg.dimensions, *msg.attributes) if c.codelist]
    local_lists = [cl["id"] for cl in context["local_codelists"]]
    ref_lists = [r["ref"] for r in context["reference_codelists"]]
    ref_concepts = [r["ref"] for r in context["reference_concepts"]]

    def pairs(local: list[str], ref: list[str], key: str) -> dict[str, Any]:
        return {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    key: _enum(local),
                    "reference": _enum(ref),
                    "reason": {"type": "string"},
                },
                "required": [key, "reference", "reason"],
                "additionalProperties": False,
            },
        }

    return {
        "type": "object",
        "properties": {
            "dimensions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "component": _enum(sorted(coded)),
                        "reason": {"type": "string"},
                    },
                    "required": ["component", "reason"],
                    "additionalProperties": False,
                },
            },
            "codelists": pairs(sorted(local_lists), sorted(ref_lists), "local"),
            "concepts": pairs(_components(msg), sorted(ref_concepts), "component"),
            "notes": {"type": "string"},
        },
        "required": ["dimensions", "codelists", "concepts", "notes"],
        "additionalProperties": False,
    }


def build_request(msg: StructureMessage, refs: Snapshot) -> dict[str, Any]:
    """The Messages API request, as keyword arguments.

    The system prompt is fixed and cached; the survey's metadata goes in
    the user turn. The answer is constrained by a JSON Schema
    (``output_config.format``). On a safety decline the API retries on a
    fallback model by itself (``fallbacks: "default"``).

    ---

    La requête à l'API Messages, en arguments nommés.
    """
    context = _context(msg, refs)
    return {
        "model": MODEL,
        "max_tokens": 16000,
        "betas": ["server-side-fallback-2026-07-01"],
        "fallbacks": "default",
        "system": [
            {"type": "text", "text": _SYSTEM, "cache_control": {"type": "ephemeral"}}
        ],
        "messages": [
            {
                "role": "user",
                "content": "Survey metadata and references, as JSON:\n\n"
                + json.dumps(context, ensure_ascii=False, sort_keys=True, indent=1),
            }
        ],
        "output_config": {
            "effort": "medium",
            "format": {"type": "json_schema", "schema": _schema(context, msg)},
        },
    }


def _check(
    answer: dict[str, Any], msg: StructureMessage, refs: Snapshot
) -> AiProposals:
    """Keep the proposals that pass the same checks as hand-written ones."""
    result = AiProposals(notes=str(answer.get("notes", "")).strip())
    coded = {c.id for c in (*msg.dimensions, *msg.attributes) if c.codelist}
    codes = {cl.id: {c.id for c in cl.codes} for cl in msg.codelists}
    components = set(_components(msg))
    for item in answer.get("dimensions", []):
        comp, why = item.get("component", ""), str(item.get("reason", ""))
        if comp in coded:
            result.proposals.append(AiProposal("dimension", comp, "", why))
        elif comp != _NONE:
            result.rejected.append(f"dimension {comp}: not a coded variable")
    for item in answer.get("codelists", []):
        _sort(result, _check_codelist(item, codes, refs))
    for item in answer.get("concepts", []):
        _sort(result, _check_concept(item, components, refs))
    return result


def _sort(result: AiProposals, outcome: AiProposal | str | None) -> None:
    """File a checked proposal, or the reason it was refused."""
    if isinstance(outcome, AiProposal):
        result.proposals.append(outcome)
    elif outcome is not None:
        result.rejected.append(outcome)


def _check_codelist(
    item: dict[str, Any], codes: dict[str, set[str]], refs: Snapshot
) -> AiProposal | str | None:
    """A codelist proposal, why it is refused, or ``None`` when declined."""
    from ddi2sdmx.reuse import parse_ref

    local, text = item.get("local", ""), item.get("reference", "")
    if _NONE in (local, text):
        return None
    try:
        ref = parse_ref(text, item=False)
    except Ddi2SdmxError:
        return f"codelist {local}: {text!r} is not a reference"
    target = refs.find("Codelist", ref.agency, ref.id)
    if local not in codes or target is None:
        return f"codelist {local} -> {text}: unknown"
    missing = sorted(codes[local] - set(target.items))
    if missing:
        return f"codelist {local} -> {text}: lacks codes {', '.join(missing)}"
    return AiProposal("codelist", local, text, str(item.get("reason", "")))


def _check_concept(
    item: dict[str, Any], components: set[str], refs: Snapshot
) -> AiProposal | str | None:
    """A concept proposal, why it is refused, or ``None`` when declined."""
    from ddi2sdmx.reuse import parse_ref

    comp, text = item.get("component", ""), item.get("reference", "")
    if _NONE in (comp, text):
        return None
    try:
        ref = parse_ref(text, item=True)
    except Ddi2SdmxError:
        return f"concept {comp}: {text!r} is not a reference"
    scheme = refs.find("ConceptScheme", ref.agency, ref.id)
    if comp not in components or scheme is None or ref.item not in scheme.items:
        return f"concept {comp} -> {text}: unknown"
    return AiProposal("concept", comp, text, str(item.get("reason", "")))


def ask_claude(
    msg: StructureMessage,
    refs: Snapshot,
    client: Any = None,  # noqa: ANN401
) -> AiProposals:
    """Ask Claude for mapping proposals, then check them.

    Args:
        msg: The planned message, from ``convert(...).structure``.
        refs: Candidate references, from
            :func:`~ddi2sdmx.reuse.load_references`.
        client: An ``anthropic.Anthropic`` client; one is made from the
            environment's credentials when ``None``.

    Raises:
        Ddi2SdmxError: If ``anthropic`` is not installed, the API call
            fails, or Claude declines or is cut off.

    ---

    Demande des propositions à Claude, puis les vérifie.
    """
    if client is None:
        try:
            import anthropic
        except ImportError:
            raise Ddi2SdmxError(
                "--ai needs the anthropic package: pip install 'ddi2sdmx[ai]'."
            ) from None
        client = anthropic.Anthropic()
    try:
        response = client.beta.messages.create(**build_request(msg, refs))
    except Exception as exc:  # anthropic.APIError and its kin
        raise Ddi2SdmxError(f"Claude could not be reached: {exc}") from exc
    if response.stop_reason == "refusal":
        raise Ddi2SdmxError("Claude declined to answer; no proposals.")
    if response.stop_reason == "max_tokens":
        raise Ddi2SdmxError("Claude's answer was cut off; no proposals.")
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        answer = json.loads(text)
    except json.JSONDecodeError as exc:
        raise Ddi2SdmxError(f"Claude's answer is not JSON: {exc}") from exc
    if not isinstance(answer, dict):
        raise Ddi2SdmxError("Claude's answer has the wrong shape.")
    result = _check(answer, msg, refs)
    result.model = str(getattr(response, "model", MODEL))
    return result
