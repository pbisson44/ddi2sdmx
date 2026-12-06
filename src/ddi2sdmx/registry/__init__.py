"""Publish to an SDMX registry: see what would change, then submit it.

:func:`plan` converts the DDI file, fetches the registry's latest
version of the same DSD with the artefacts it uses, lists the changes
and proposes the next version by SDMX semantic versioning.
:func:`apply` converts again with that version, in the format the
registry accepts, validates, and submits — only when asked to.

With ``metadata=True``, both also cover the conversion's reference
metadata (:mod:`ddi2sdmx.registry.reference`): its metadata structure,
then the report, each in the form the registry takes. :func:`apply`
then sends a sequence of requests, :class:`ApplyStep`, and stops at the
first the registry refuses.

Supported registries: Fusion Metadata Registry (``fmr``) and the
.Stat Suite's NSI web service (``dotstat``); see
:mod:`ddi2sdmx.registry.client`.

---

Publier dans un registre SDMX : voir ce qui changerait, puis le
soumettre, avec la version suivante proposée selon le versionnage
sémantique.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.registry.client import (
    REGISTRY_TYPES,
    DotStatRegistry,
    FmrRegistry,
    RegistryClient,
    SubmitResult,
    make_registry,
)
from ddi2sdmx.registry.diff import Change, bump, compare, level_of, snapshot
from ddi2sdmx.registry.reference import MetadataPlan, metadata_plan, prune

if TYPE_CHECKING:
    from ddi2sdmx import ConversionResult

#: Sends one step, given the answer to the step before it.
_Sender = Callable[[SubmitResult | None], SubmitResult]

#: Every output file of a conversion, unset: what plan, and apply without
#: ``yes``, convert with.
_NO_FILES: dict[str, None] = dict.fromkeys(
    ("output_sdmx", "output_prov", "output_msd", "output_metadata")
)

__all__ = [
    "REGISTRY_TYPES",
    "ApplyResult",
    "ApplyStep",
    "DotStatRegistry",
    "FmrRegistry",
    "MetadataPlan",
    "RegistryClient",
    "RegistryPlan",
    "SubmitResult",
    "apply",
    "make_registry",
    "plan",
]


@dataclass(slots=True)
class RegistryPlan:
    """What publishing would change.

    Attributes:
        registry: Where it was compared, e.g. ``"fmr https://..."``.
        dsd: The DSD, ``agency:id``.
        remote_version: The registry's latest version, or ``None`` if the
            registry does not have this DSD yet.
        changes: Every difference, most serious first.
        level: ``"new"``, ``"major"``, ``"minor"``, ``"patch"`` or
            ``"none"`` (nothing to publish).
        proposed_version: The version to publish with.
        metadata: What publishing the reference metadata would send, when
            asked for (``metadata=True``).

    ---

    Ce que la publication changerait.
    """

    registry: str
    dsd: str
    remote_version: str | None
    changes: list[Change] = field(default_factory=list)
    level: str = "new"
    proposed_version: str = "1.0.0"
    metadata: MetadataPlan | None = None

    def __str__(self) -> str:
        """The plan as the ``plan`` command prints it."""
        have = (
            f"registry has {self.remote_version}"
            if self.remote_version
            else "not in the registry yet"
        )
        lines = [f"Registry : {self.registry}", f"DSD      : {self.dsd} ({have})"]
        if self.level == "none":
            lines.append("Changes  : none; nothing to publish.")
        elif self.level == "new":
            lines.append(f"Changes  : new DSD; publish as {self.proposed_version}.")
        else:
            lines.append(f"Changes  : {len(self.changes)} ({self.level})")
            lines += [f"  {c}" for c in self.changes]
            lines.append(f"Version  : {self.remote_version} -> {self.proposed_version}")
        if self.metadata is not None:
            lines += self.metadata.lines()
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        """The plan as plain data, for JSON."""
        return {
            "registry": self.registry,
            "dsd": self.dsd,
            "remote_version": self.remote_version,
            "level": self.level,
            "proposed_version": self.proposed_version,
            "changes": [
                {"level": c.level, "artefact": c.artefact, "what": c.what}
                for c in self.changes
            ],
            **({"metadata": self.metadata.to_dict()} if self.metadata else {}),
        }


@dataclass(slots=True)
class ApplyStep:
    """One request :func:`apply` sends, or would send.

    Attributes:
        name: ``"structures"`` (the DSD and what it uses),
            ``"metadata structures"``, ``"initialisation"`` (of the
            Dataflow, on the .Stat Suite), ``"report"`` or ``"status"``
            (of the report's import, on the .Stat Suite).
        url: Where it goes.
        data: What it sends; ``b""`` for a request with no body.
        result: The registry's answer, once sent.

    ---

    Une requête qu'envoie (ou enverrait) :func:`apply`.
    """

    name: str
    url: str
    data: bytes = b""
    result: SubmitResult | None = None


@dataclass(slots=True)
class ApplyResult:
    """What :func:`apply` did.

    Attributes:
        plan: The plan it followed.
        submitted: ``True`` when the steps were sent.
        result: The registry's answer to the structures, when sent.
        data: The structure message that was (or would be) sent; ``b""``
            when the DSD is not sent.
        agencies: Agencies added to the registry's agency scheme first
            (``create_agency``), or that would be added without ``yes``.
        steps: Every request, in order: those sent, up to the first the
            registry refused, or those that would be sent without ``yes``.
    """

    plan: RegistryPlan
    submitted: bool
    result: SubmitResult | None = None
    data: bytes = b""
    agencies: list[str] = field(default_factory=list)
    steps: list[ApplyStep] = field(default_factory=list)


def plan(
    registry: RegistryClient,
    metadata: bool = False,
    **convert_kwargs: Any,  # noqa: ANN401
) -> RegistryPlan:
    """Compare a conversion with what the registry has.

    Args:
        registry: The registry, e.g. ``FmrRegistry("https://host/ws/public/sdmxapi/rest")``.
        metadata: Also plan the reference metadata
            (:attr:`RegistryPlan.metadata`), at the proposed version.
        **convert_kwargs: Arguments for :func:`ddi2sdmx.convert`, e.g.
            from :func:`ddi2sdmx.config.load_config`. Nothing is written
            to disk, whatever output files they name.

    Raises:
        Ddi2SdmxError: If the conversion fails or the registry cannot be
            read, or the reference metadata cannot be published (see
            :func:`ddi2sdmx.registry.reference.metadata_plan`).

    ---

    Compare une conversion avec ce que le registre contient ; avec
    ``metadata=True``, prévoit aussi les métadonnées de référence.
    """
    result = _convert(convert_kwargs, **_NO_FILES)
    the_plan = _plan_for(registry, result)
    if metadata:
        with_metadata = _convert(
            convert_kwargs,
            artefact_version=the_plan.proposed_version,
            metadata=True,
            **_NO_FILES,
        )
        the_plan.metadata = metadata_plan(registry, with_metadata, the_plan)
    return the_plan


def apply(
    registry: RegistryClient,
    yes: bool = False,
    create_agency: bool = False,
    metadata: bool = False,
    wait: float = 0.0,
    **convert_kwargs: Any,  # noqa: ANN401
) -> ApplyResult:
    """Publish a conversion with the version :func:`plan` proposes.

    The conversion is redone with that version, in the format the
    registry accepts (SDMX-ML 3.0 for FMR, 2.1 for .Stat), and validated.
    Nothing is sent unless ``yes`` is ``True``, and nothing is sent when
    the registry already has the same content. The same checks run with
    or without ``yes`` (:meth:`RegistryClient.check_credentials` and
    :meth:`RegistryClient.before_submit`): there must be credentials,
    content already published at the same version is never overwritten,
    and on FMR a missing agency is an error unless ``create_agency`` is
    true. Without ``yes`` nothing is written to disk either; with it, the
    files of the conversion are written as ``convert`` would
    (``output_sdmx``, ``output_prov``, ``output_msd``, ``output_metadata``)
    when they are set.

    With ``metadata``, the reference metadata is published too, after the
    DSD on FMR (its metadata structures, then the SDMX-JSON report), and
    on the .Stat Suite as its Data Lifecycle Manager does it: the
    metadata structure, the DSD with a ``METADATA`` annotation (sent
    again at the same version if only the annotation is missing), the
    Dataflow's initialisation, then the SDMX-CSV report. ``output_sdmx``
    holds the DSD as converted, without that annotation.

    Args:
        registry: The registry.
        yes: Really send.
        create_agency: On FMR, add a missing agency first.
        metadata: Publish the reference metadata too.
        wait: On the .Stat Suite, follow the report's import for up to
            this many seconds; ``0`` returns once it is registered.
        **convert_kwargs: Arguments for :func:`ddi2sdmx.convert`.

    Raises:
        Ddi2SdmxError: If the conversion, validation or submission fails
            to run (a refusal by the registry is reported in the result).

    ---

    Publie une conversion avec la version proposée par :func:`plan`.
    Rien n'est envoyé ni écrit sans ``yes=True``, mais les mêmes
    vérifications ont lieu. Avec ``metadata=True``, publie aussi les
    métadonnées de référence.
    """
    first = _convert(convert_kwargs, **_NO_FILES)
    the_plan = _plan_for(registry, first)
    if the_plan.level == "none" and not metadata:
        return ApplyResult(the_plan, submitted=False)
    final = _convert(
        convert_kwargs,
        artefact_version=the_plan.proposed_version,
        output_format=registry.submit_format,
        validate=True,
        metadata=metadata,
        **({} if yes else _NO_FILES),
    )
    if metadata:
        the_plan.metadata = metadata_plan(registry, final, the_plan)
    steps = _steps(registry, the_plan, final, wait)
    registry.check_credentials()
    dsd_step = next((step for step, _ in steps if step.name == "structures"), None)
    data = dsd_step.data if dsd_step else b""
    added = (
        registry.before_submit(data, the_plan.level == "new", create_agency, send=yes)
        if dsd_step
        else []
    )
    if not yes or not steps:
        return ApplyResult(
            the_plan, False, data=data, agencies=added, steps=[s for s, _ in steps]
        )
    sent: list[ApplyStep] = []
    answer: SubmitResult | None = None
    for step, send in steps:
        answer = step.result = send(answer)
        sent.append(step)
        if not answer.ok:
            break
    result = dsd_step.result if dsd_step else None
    return ApplyResult(the_plan, True, result, data, added, sent)


def _steps(
    registry: RegistryClient,
    the_plan: RegistryPlan,
    final: ConversionResult,
    wait: float,
) -> list[tuple[ApplyStep, _Sender]]:
    """The requests that publish ``final``, in order, each with its sender."""
    meta = the_plan.metadata
    if isinstance(registry, DotStatRegistry) and meta is not None:
        return _dotstat_steps(registry, the_plan, final, meta, wait)
    data = final.sdmx_bytes
    steps: list[tuple[ApplyStep, _Sender]] = []
    if the_plan.level != "none":
        steps.append(
            (
                ApplyStep("structures", registry.submit_url, data),
                lambda _: registry.submit(data),
            )
        )
    if isinstance(registry, FmrRegistry) and meta is not None:
        steps += _fmr_metadata_steps(registry, meta)
    return steps


def _fmr_metadata_steps(
    registry: FmrRegistry, meta: MetadataPlan
) -> list[tuple[ApplyStep, _Sender]]:
    """The metadata structures (added, never replaced), then the report."""
    steps: list[tuple[ApplyStep, _Sender]] = []
    if meta.structures:
        steps.append(
            (
                ApplyStep("metadata structures", registry.submit_url, meta.structures),
                lambda _: registry.submit_with_action(meta.structures, "Append"),
            )
        )
    if meta.report:
        steps.append(
            (
                ApplyStep("report", registry.metadata_url, meta.report),
                lambda _: registry.submit_metadata(meta.report),
            )
        )
    return steps


def _dotstat_steps(
    registry: DotStatRegistry,
    the_plan: RegistryPlan,
    final: ConversionResult,
    meta: MetadataPlan,
    wait: float,
) -> list[tuple[ApplyStep, _Sender]]:
    """The .Stat Suite's order: MSD, linked DSD, initialisation, report."""
    from ddi2sdmx.metadata import msd_urn
    from ddi2sdmx.metadata_formats import link_dsd_to_msd

    msg = final.structure
    if msg is None:  # pragma: no cover - convert() always sets it
        raise Ddi2SdmxError("The conversion produced no structure.")
    flow = f"{msg.agency}:{msg.dataflow_id}({msg.version})"
    steps: list[tuple[ApplyStep, _Sender]] = []
    if meta.structures:
        steps.append(
            (
                ApplyStep("metadata structures", registry.submit_url, meta.structures),
                lambda _: registry.submit(meta.structures),
            )
        )
    dsd = b""
    if the_plan.level != "none" or meta.link == "missing":
        dsd = link_dsd_to_msd(final.sdmx_bytes, msd_urn(msg.agency))
    if the_plan.level == "none" and dsd:
        others = [key for key in snapshot(dsd).artefacts if key[0] != "DataStructure"]
        dsd = prune(dsd, others)
    if dsd:
        steps += [
            (
                ApplyStep("structures", registry.submit_url, dsd),
                lambda _: registry.submit(dsd),
            ),
            (
                ApplyStep(
                    "initialisation", registry.transfer_endpoint("init/dataflow")
                ),
                lambda _: registry.init_dataflow(flow),
            ),
        ]
    if not meta.report:
        return steps
    lang = (final.metadata.langs[:1] if final.metadata else ()) or ("en",)
    steps.append(
        (
            ApplyStep(
                "report", registry.transfer_endpoint("import/sdmxFile"), meta.report
            ),
            lambda _: registry.import_metadata(
                meta.report.decode("utf-8"), flow, lang[0]
            ),
        )
    )
    if wait > 0:
        steps.append(
            (
                ApplyStep("status", registry.transfer_endpoint("status/request")),
                lambda before: _follow(registry, before, wait),
            )
        )
    return steps


def _follow(
    registry: DotStatRegistry, before: SubmitResult | None, wait: float
) -> SubmitResult:
    """Follow the import the report step registered, if it named one."""
    if before is None or not before.request_id:
        return SubmitResult(
            True, 0, ["The Transfer service named no request to follow."]
        )
    return registry.wait_for(before.request_id, wait)


def _convert(kwargs: dict[str, Any], **overrides: Any) -> ConversionResult:  # noqa: ANN401
    from ddi2sdmx import convert

    return convert(**{**kwargs, **overrides})


def _plan_for(registry: RegistryClient, result: ConversionResult) -> RegistryPlan:
    from ddi2sdmx.backends import sdmx_ml30

    msg = result.structure
    if msg is None:  # pragma: no cover - convert() always sets it
        raise Ddi2SdmxError("The conversion produced no structure.")
    where = f"{registry.kind} {registry.base_url}"
    dsd = f"{msg.agency}:{msg.dsd_id}"
    remote = registry.fetch_structure(msg.agency, msg.dsd_id)
    if remote is None:
        return RegistryPlan(where, dsd, None, [], "new", msg.version)

    old = snapshot(remote)
    remote_dsd = old.find("DataStructure", msg.agency, msg.dsd_id)
    if remote_dsd is None:
        raise Ddi2SdmxError(
            f"The registry's answer for {dsd} does not contain that DSD."
        )
    changes = compare(old, snapshot(sdmx_ml30.render(msg)))
    level = level_of(changes)
    return RegistryPlan(
        where, dsd, remote_dsd.version, changes, level, bump(remote_dsd.version, level)
    )
