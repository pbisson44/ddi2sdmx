"""Publishing reference metadata to a real .Stat Suite, end to end.

Skipped unless these name a .Stat Suite you may write to:

- ``DDI2SDMX_LIVE_DOTSTAT_NSI``: its NSI web service, e.g.
  ``https://nsi-design.example.org/rest``;
- ``DDI2SDMX_LIVE_DOTSTAT_TRANSFER``: its Transfer service, e.g.
  ``https://transfer.example.org``;
- ``DDI2SDMX_LIVE_DOTSTAT_DATASPACE``: the Transfer service's name for
  that NSI's data space, e.g. ``design``;
- ``DDI2SDMX_LIVE_DOTSTAT_AGENCY``: an agency the NSI knows
  (``ddi2sdmx`` by default);

with a Keycloak token in ``DDI2SDMX_REGISTRY_TOKEN``. Each run publishes
a DSD with a new ID. See the developer guide.
"""

from __future__ import annotations

import os
import time
import warnings
from pathlib import Path
from typing import Any

import pytest

from ddi2sdmx.metadata import msd_urn
from ddi2sdmx.registry import DotStatRegistry, apply, plan
from tests.helpers import found

NSI = os.environ.get("DDI2SDMX_LIVE_DOTSTAT_NSI", "").rstrip("/")
TRANSFER = os.environ.get("DDI2SDMX_LIVE_DOTSTAT_TRANSFER", "")
DATASPACE = os.environ.get("DDI2SDMX_LIVE_DOTSTAT_DATASPACE", "")
AGENCY = os.environ.get("DDI2SDMX_LIVE_DOTSTAT_AGENCY", "ddi2sdmx")
STUDY = Path(__file__).parent / "data" / "study33_instance.xml"

pytestmark = [
    pytest.mark.slow,
    pytest.mark.live,
    pytest.mark.skipif(
        not (NSI and TRANSFER and DATASPACE),
        reason="set DDI2SDMX_LIVE_DOTSTAT_NSI, _TRANSFER and _DATASPACE to run",
    ),
]


def test_publish_reference_metadata() -> None:
    """DDI_C_MSD, the DSD naming it, the Dataflow's initialisation, then the
    SDMX-CSV report, imported; planned again, the link is there."""
    registry = DotStatRegistry(NSI, transfer_url=TRANSFER, dataspace=DATASPACE)
    settings: dict[str, Any] = {
        "physical_path": STUDY,
        "agency_id": AGENCY,
        "dsd_id": f"LIVE_{time.time_ns():x}".upper(),
        "dataflow": True,
        "lang": ["en", "fr"],
    }
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        outcome = apply(registry, yes=True, metadata=True, wait=300, **settings)
        again = plan(registry, metadata=True, **settings)
    names = [s.name for s in outcome.steps]
    assert names[-4:] == ["structures", "initialisation", "report", "status"]
    for step in outcome.steps:
        assert found(step.result).ok, (step.name, step.result)
    assert "Completed" in found(outcome.steps[-1].result).messages[0]
    assert found(again.metadata).link == "present"
    held = registry.fetch_version("datastructure", AGENCY, again.proposed_version)
    assert held is not None
    assert msd_urn(AGENCY).encode() in held
