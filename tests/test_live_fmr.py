"""Publishing to a real Fusion Metadata Registry, end to end.

Skipped unless ``DDI2SDMX_LIVE_FMR`` names an FMR you may write to, e.g.
``http://127.0.0.1:8080``, with ``DDI2SDMX_REGISTRY_USER`` and
``DDI2SDMX_REGISTRY_PASSWORD`` set. Each run uses a new agency, so it can
be repeated against the same registry. See the developer guide.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import pytest

from ddi2sdmx import convert
from ddi2sdmx.metadata import MSD_VERSION
from ddi2sdmx.registry import FmrRegistry, apply, plan
from tests.helpers import found, structure_of

LIVE = os.environ.get("DDI2SDMX_LIVE_FMR", "").rstrip("/")
SERIES = Path(__file__).parent / "data" / "series_two_waves.xml"
STUDY = Path(__file__).parent / "data" / "study33_instance.xml"

pytestmark = [
    pytest.mark.slow,
    pytest.mark.live,
    pytest.mark.skipif(not LIVE, reason="set DDI2SDMX_LIVE_FMR to run"),
]


def _wave(agency: str, wave: str) -> dict[str, Any]:
    return {
        "physical_path": SERIES,
        "physical_instance": wave,
        "agency_id": agency,
        "dsd_id": "LIVE_S",
        "dataflow": True,
        "lang": ["en", "fr"],
    }


def test_publish_two_waves() -> None:
    """New agency, first wave as 1.0.0, then the next wave as 2.0.0 with
    1.0.0 kept; planning again after each finds nothing to publish."""
    agency = f"T{time.time_ns():x}".upper()
    fmr = FmrRegistry(f"{LIVE}/ws/public/sdmxapi/rest")

    first = apply(fmr, yes=True, create_agency=True, **_wave(agency, "pi-2024"))
    assert first.result is not None
    assert first.result.ok, first.result
    assert first.plan.proposed_version == "1.0.0"
    assert plan(fmr, **_wave(agency, "pi-2024")).level == "none"

    second = apply(fmr, yes=True, **_wave(agency, "pi-2025"))
    assert second.result is not None
    assert second.result.ok, second.result
    assert second.plan.level == "major"
    assert second.plan.proposed_version == "2.0.0"
    assert plan(fmr, **_wave(agency, "pi-2025")).level == "none"

    for version in ("1.0.0", "2.0.0"):
        held = fmr.fetch_version("datastructure", agency, version)
        assert held is not None
        assert b'id="LIVE_S"' in held


def test_publish_reference_metadata() -> None:
    """The DSD, then DDI_C_MSD and its metadataflow, then the SDMX-JSON report;
    planned again, every metadata artefact is the same as the registry's."""
    import warnings

    agency = f"M{time.time_ns():x}".upper()
    fmr = FmrRegistry(f"{LIVE}/ws/public/sdmxapi/rest")
    settings: dict[str, Any] = {
        "physical_path": STUDY,
        "agency_id": agency,
        "dataflow": True,
        "lang": ["en", "fr"],
    }
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        outcome = apply(fmr, yes=True, create_agency=True, metadata=True, **settings)
        again = plan(fmr, metadata=True, **settings)
    assert [s.name for s in outcome.steps] == [
        "structures",
        "metadata structures",
        "report",
    ]
    for step in outcome.steps:
        assert found(step.result).ok, (step.name, step.result)
    held = fmr.fetch_version("metadatastructure", agency, MSD_VERSION)
    assert held is not None
    assert b'id="DDI_C_MSD"' in held
    assert again.level == "none"
    assert [state for _, _, state in found(again.metadata).artefacts] == ["same"] * 3


# ---------------------------------------------------------------------------
# FMR as a second opinion on validation
# ---------------------------------------------------------------------------


def _fresh_agency(fmr: FmrRegistry) -> str:
    from ddi2sdmx.registry.client import agency_message

    agency = f"V{time.time_ns():x}".upper()

    answer = fmr.submit_with_action(agency_message(agency), "Merge")
    assert answer.ok, answer
    return agency


def _submit(fmr: FmrRegistry, data: bytes) -> Any:  # noqa: ANN401
    return fmr.submit_with_action(data, "Append")


@pytest.mark.parametrize(
    "path", sorted(SERIES.parent.glob("*.xml")), ids=lambda p: p.name
)
def test_fmr_accepts_what_ddi2sdmx_validates(path: Path) -> None:
    """Every fixture, converted and validated here, is accepted by FMR."""
    import warnings

    fmr = FmrRegistry(f"{LIVE}/ws/public/sdmxapi/rest")
    agency = _fresh_agency(fmr)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = convert(
            path,
            agency_id=agency,
            lang=["en", "fr"],
            dataflow=True,
            time_dimension=True,
            validate=True,
        )
    answer = _submit(fmr, result.sdmx_bytes)
    assert answer.ok, answer.messages


def test_fmr_rejects_what_the_rules_reject() -> None:
    """Broken references that IM-REF-* rules catch, FMR refuses too."""
    import dataclasses
    import warnings

    from ddi2sdmx.backends import sdmx_ml30
    from ddi2sdmx.rules import check_rules

    fmr = FmrRegistry(f"{LIVE}/ws/public/sdmxapi/rest")
    agency = _fresh_agency(fmr)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        msg = structure_of(
            convert(SERIES, agency_id=agency, physical_instance="pi-2025", dsd_id="REJ")
        )
    dim = msg.dimensions[0]
    broken = {
        "IM-REF-CODELIST": dataclasses.replace(
            msg,
            dimensions=(
                dataclasses.replace(dim, codelist="CL_MISSING"),
                *msg.dimensions[1:],
            ),
        ),
        "IM-REF-CONCEPT": dataclasses.replace(
            msg, concepts=tuple(c for c in msg.concepts if c.id != dim.id)
        ),
    }
    for rule, bad in broken.items():
        assert rule in {f.rule for f in check_rules(bad)}
        answer = _submit(fmr, sdmx_ml30.render(bad))
        assert not answer.ok, f"FMR accepted what {rule} rejects"
