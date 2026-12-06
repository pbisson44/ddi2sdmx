"""Publishing reference metadata to FMR and the .Stat Suite.

Each test serves the registry from :class:`tests.helpers.FakeRegistry`:
FMR's REST API and metadata endpoint, or the .Stat Suite's NSI and
Transfer service. What FMR's metadata endpoint and the Transfer service
answer is modelled on their documentation; neither is reachable here.
"""

from __future__ import annotations

import json
import re
import warnings
from pathlib import Path
from typing import Any

import httpx
import pytest
from click.testing import CliRunner
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.metadata import MSD_VERSION, msd_urn
from ddi2sdmx.metadata_formats import msd_ml21
from ddi2sdmx.registry import (
    ApplyResult,
    DotStatRegistry,
    FmrRegistry,
    RegistryClient,
    RegistryPlan,
    apply,
    plan,
)
from ddi2sdmx.registry.diff import Snapshot, compare, snapshot
from ddi2sdmx.registry.reference import prune
from ddi2sdmx.transform.validate import metadata_json_errors, parse_message
from tests.helpers import FMR_OK, TRANSFER_ANSWERS, FakeRegistry, found

DATA = Path(__file__).parent / "data"
STUDY = DATA / "study33_instance.xml"
SERIES = DATA / "series_two_waves.xml"
FMR_BASE = "https://fmr.example.org/ws/public/sdmxapi/rest"
FMR_METADATA = "https://fmr.example.org/ws/secure/sdmx/v2/metadata"
NSI_BASE = "https://nsi.example.org/rest"
TRANSFER = "https://transfer.example.org"
AGENCY = "ca.example"
FLOW = f"{AGENCY}:DF_STUDY33_INSTANCE(1.0.0)"
COM21 = "{http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common}"


def _settings(**overrides: Any) -> dict[str, Any]:  # noqa: ANN401
    """convert() arguments for the DDI-L study, with a Dataflow."""
    return {"physical_path": STUDY, "dataflow": True, "lang": ["en", "fr"], **overrides}


def _quiet(func: Any, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
    """Call ``func`` without the unmapped-text warnings of the study."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return func(*args, **kwargs)


def _converted(**overrides: Any) -> Any:  # noqa: ANN401
    """The study converted with reference metadata."""
    return _quiet(convert, metadata=True, **_settings(**overrides))


def _same_dsd(**overrides: Any) -> bytes:  # noqa: ANN401
    """What a registry holding this very DSD at 1.0.0 answers (SDMX-ML 2.1)."""
    result = _quiet(convert, output_format="sdmx-ml-2.1", **_settings(**overrides))
    data: bytes = result.sdmx_bytes
    return data


def _fmr(fake: FakeRegistry, base: str = FMR_BASE, **kwargs: Any) -> FmrRegistry:  # noqa: ANN401
    return FmrRegistry(base, transport=httpx.MockTransport(fake), **kwargs)


def _nsi(fake: FakeRegistry, **kwargs: Any) -> DotStatRegistry:  # noqa: ANN401
    options = {"transfer_url": TRANSFER, "dataspace": "design", **kwargs}
    return DotStatRegistry(NSI_BASE, transport=httpx.MockTransport(fake), **options)


def _plan(registry: Any, **overrides: Any) -> RegistryPlan:  # noqa: ANN401
    result: RegistryPlan = _quiet(
        plan, registry, metadata=True, **_settings(**overrides)
    )
    return result


def _apply(registry: Any, **kwargs: Any) -> ApplyResult:  # noqa: ANN401
    settings = {**_settings(), **kwargs}
    result: ApplyResult = _quiet(apply, registry, metadata=True, **settings)
    return result


@pytest.fixture(autouse=True)
def _token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    monkeypatch.delenv("DDI2SDMX_REGISTRY_USER", raising=False)
    monkeypatch.delenv("DDI2SDMX_REGISTRY_PASSWORD", raising=False)


# --- FMR ----------------------------------------------------------------------


def test_fmr_plan_lists_the_metadata() -> None:
    """plan --metadata names each artefact, its state, and the report."""
    the_plan = _plan(_fmr(FakeRegistry(None)))
    text = str(the_plan)
    assert f"MSD      : {AGENCY}:DDI_C_MSD({MSD_VERSION}) - not in the registry" in text
    assert f"Concepts : {AGENCY}:CS_DDI_C_MSD({MSD_VERSION}) - not in" in text
    assert f"Flow     : {AGENCY}:MDF_DF_STUDY33_INSTANCE(1.0.0) - not in" in text
    assert (
        f"Report   : {AGENCY}:MDS_DF_STUDY33_INSTANCE(1.0.0), 55 values from "
        f"StudyUnit {AGENCY}:su-travel, for Dataflow {FLOW}"
    ) in text
    assert re.search(r"Unmapped : \d+ kinds of DDI text", text)
    assert "DSD link" not in text
    assert "Joined" not in text
    data = the_plan.to_dict()["metadata"]
    assert data["report"]["format"] == "SDMX-JSON"
    assert data["link"] is None
    assert [a["state"] for a in data["artefacts"]] == ["new", "new", "new"]


def test_plan_without_metadata_is_unchanged() -> None:
    """Without metadata=True, the plan has no metadata part, in text or JSON."""
    the_plan = _quiet(plan, _fmr(FakeRegistry(None)), **_settings())
    assert the_plan.metadata is None
    assert "metadata" not in the_plan.to_dict()
    assert "MSD" not in str(the_plan)


def test_fmr_apply_sends_dsd_then_metadata_structures_then_report() -> None:
    """The DSD first, then the metadata structures (Append), then the JSON."""
    fake = FakeRegistry(None)
    outcome = _apply(_fmr(fake), yes=True)
    assert [s.name for s in outcome.steps] == [
        "structures",
        "metadata structures",
        "report",
    ]
    assert all(found(s.result).ok for s in outcome.steps)
    dsd, structures, report = fake.posts
    assert dsd.headers["Action"] == "Append"
    assert b"DataStructure" in dsd.content
    assert structures.headers["Action"] == "Append"
    assert b"MetadataStructure" in structures.content
    assert b"Metadataflow" in structures.content
    assert str(report.url) == FMR_METADATA
    assert report.headers["Content-Type"] == "application/json"
    assert metadata_json_errors(report.content) == []
    assert report.headers["Authorization"] == "Bearer abc"
    assert outcome.result is found(outcome.steps[0].result)


def test_fmr_identical_metadata_structure_is_not_sent_again() -> None:
    """FMR's copy of DDI_C_MSD 1.0.0, read back in 2.1, matches: only the flow goes."""
    held = msd_ml21(_converted().structure)
    versions = {
        f"metadatastructure/{AGENCY}/{MSD_VERSION}": held,
        f"conceptscheme/{AGENCY}/{MSD_VERSION}": held,
    }
    fake = FakeRegistry(None, versions=versions)
    outcome = _apply(_fmr(fake), yes=True)
    text = str(outcome.plan)
    assert (
        "MSD      : ca.example:DDI_C_MSD(1.0.0) - same in the registry; not sent"
        in text
    )
    sent = snapshot(fake.posts[1].content)
    assert [key[0] for key in sent.artefacts] == ["Metadataflow"]


def test_fmr_changed_metadata_structure_is_refused() -> None:
    """A different DDI_C_MSD 1.0.0 in the registry was edited by hand: refused."""
    held = msd_ml21(_converted().structure).replace(
        b'maxOccurs="unbounded"', b'maxOccurs="1"', 1
    )
    fake = FakeRegistry(None, versions={f"metadatastructure/{AGENCY}/1.0.0": held})
    with pytest.raises(Ddi2SdmxError, match="changed by hand") as caught:
        _plan(_fmr(fake))
    assert "MetadataStructure ca.example:DDI_C_MSD(1.0.0)" in str(caught.value)
    assert not fake.posts


def test_fmr_unchanged_dsd_sends_only_the_metadata() -> None:
    """When the DSD has not changed, only the metadata goes."""
    fake = FakeRegistry(_same_dsd())
    outcome = _apply(_fmr(fake), yes=True)
    assert outcome.plan.level == "none"
    assert [s.name for s in outcome.steps] == ["metadata structures", "report"]
    assert outcome.result is None
    assert outcome.data == b""


def test_fmr_refused_dsd_stops_before_the_metadata() -> None:
    """The first refusal ends apply: the metadata is not sent."""
    fake = FakeRegistry(None, submit_status=400, submit_body=b"no")
    outcome = _apply(_fmr(fake), yes=True)
    assert [s.name for s in outcome.steps] == ["structures"]
    assert len(fake.posts) == 1


def test_fmr_needs_a_metadata_url_when_it_cannot_tell() -> None:
    """Without /ws/ in the base URL, the metadata endpoint must be given."""
    fake = FakeRegistry(None)
    with pytest.raises(Ddi2SdmxError, match="pass --metadata-url"):
        _apply(_fmr(fake, "https://fmr.example.org/sdmx"))
    given = "https://fmr.example.org/metadata"
    outcome = _apply(_fmr(fake, "https://fmr.example.org/sdmx", metadata_url=given))
    assert outcome.steps[-1].url == given
    assert not outcome.submitted
    assert not fake.posts


@pytest.mark.parametrize(
    ("answer", "ok", "line"),
    [
        (
            (400, {"errors": [{"code": 100, "title": "Bad set"}]}),
            False,
            "Error 100 Bad set",
        ),
        ((400, {"errors": ["no"]}), False, "Error no"),
        ((500, {}), False, "HTTP 500"),
        ((201, {"meta": {}}), True, None),
        ((200, FMR_OK), True, "Success"),
    ],
)
def test_fmr_metadata_answers(
    answer: tuple[int, Any], ok: bool, line: str | None
) -> None:
    """FMR's answer to a report: SDMX-JSON errors, or an SDMX-ML status."""
    fake = FakeRegistry(_same_dsd(), metadata_answer=answer)
    outcome = _apply(_fmr(fake), yes=True)
    result = found(outcome.steps[-1].result)
    assert result.ok is ok
    if line:
        assert any(line in m for m in result.messages)


def test_nothing_to_send() -> None:
    """Same DSD, same metadata structures and flow, no study text: no step."""
    settings: dict[str, Any] = {
        "physical_path": SERIES,
        "physical_instance": "pi-2025",
        "dsd_id": "S",
        "dataflow": True,
        "lang": ["en", "fr"],
    }
    meta = _quiet(convert, metadata=True, **settings)
    held = _quiet(convert, output_format="sdmx-ml-2.1", **settings).sdmx_bytes
    structure = meta.metadata.structure
    versions = {
        f"{kind}/{AGENCY}/1.0.0": structure
        for kind in ("metadatastructure", "conceptscheme", "metadataflow")
    }
    fake = FakeRegistry(held, versions=versions)
    outcome = _quiet(apply, _fmr(fake), yes=True, metadata=True, **settings)
    assert outcome.steps == []
    assert not outcome.submitted
    assert "Report   : no study text to report; nothing sent" in str(outcome.plan)


# --- .Stat Suite --------------------------------------------------------------


def test_dotstat_plan_lists_the_link_and_joined_values() -> None:
    """On .Stat: no flow, a DSD link line, SDMX-CSV, and the joined attributes."""
    text = str(_plan(_nsi(FakeRegistry(None))))
    assert "Flow" not in text
    assert "DSD link : the new DSD version names DDI_C_MSD" in text
    assert "as SDMX-CSV (action R)" in text
    assert "Joined   : " in text
    assert "CITATION.AUTH_ENTY" in text


def test_dotstat_sequence() -> None:
    """MSD (2.1), the DSD with its METADATA annotation, init, then the CSV."""
    fake = FakeRegistry(None, submit_status=201, submit_body=b"")
    outcome = _apply(_nsi(fake), yes=True)
    assert [s.name for s in outcome.steps] == [
        "metadata structures",
        "structures",
        "initialisation",
        "report",
    ]
    msd, dsd, init, report = fake.posts
    assert str(msd.url) == f"{NSI_BASE}/structure"
    assert b"v2_1" in msd.content
    assert b"MetadataStructure" in msd.content
    root = parse_message(dsd.content)
    titles = [
        a.findtext(f"{COM21}AnnotationTitle")
        for a in root.iter(f"{COM21}Annotation")
        if a.findtext(f"{COM21}AnnotationType") == "METADATA"
    ]
    assert titles == [msd_urn(AGENCY)]
    assert str(init.url) == f"{TRANSFER}/3/init/dataflow"
    assert init.content.decode() == f"dataspace=design&dataflow={FLOW}".replace(
        ":", "%3A"
    ).replace("(", "%28").replace(")", "%29")
    assert str(report.url) == f"{TRANSFER}/3/import/sdmxFile"
    assert report.headers["Authorization"] == "Bearer abc"
    body = report.content
    assert b'name="dataspace"\r\n\r\ndesign' in body
    assert f'name="dataflow"\r\n\r\n{FLOW}'.encode() in body
    assert b'name="lang"\r\n\r\nen' in body
    assert b'filename="DF_STUDY33_INSTANCE_metadata.csv"' in body
    assert b"Content-Type: text/csv" in body
    assert b"STRUCTURE,STRUCTURE_ID,ACTION,DEST,DOC_CITATION.DOC_TITL," in body
    assert found(outcome.steps[-1].result).request_id == "42"


def test_dotstat_wait_follows_the_import() -> None:
    """--wait asks the Transfer service for the request's status until it ends."""
    running = (200, {"executionStatus": "InProgress", "outcome": "None"})
    transfer = {"status/request": [running, TRANSFER_ANSWERS["status/request"]]}
    fake = FakeRegistry(None, submit_status=201, submit_body=b"", transfer=transfer)
    registry = _nsi(fake)
    registry.poll_seconds = 0.001
    outcome = _apply(registry, yes=True, wait=5)
    status = outcome.steps[-1]
    assert status.name == "status"
    assert found(status.result).messages == [
        "Request 42: Completed Success",
        "1 metadata row imported.",
    ]
    asked = [r for r in fake.posts if r.url.path.endswith("status/request")]
    assert len(asked) == 2
    assert asked[0].content == b"dataspace=design&id=42"


def test_dotstat_wait_gives_up_in_time() -> None:
    """A request still running after --wait is not a failure: it says so."""
    running = (200, {"executionStatus": "InProgress"})
    fake = FakeRegistry(
        None, submit_status=201, submit_body=b"", transfer={"status/request": [running]}
    )
    registry = _nsi(fake)
    registry.poll_seconds = 0.001
    outcome = _apply(registry, yes=True, wait=0.002)
    result = found(outcome.steps[-1].result)
    assert result.ok
    assert result.messages[-1].startswith("Still running after 0.002 s")


@pytest.mark.parametrize(
    ("import_answer", "status_answer", "line"),
    [
        ((200, {"success": True, "message": "Registered."}), None, "named no request"),
        (
            (200, {"success": True, "message": "Request ID: 7 queued"}),
            (500, b"oops"),
            "HTTP 500",
        ),
        (
            (200, {"message": "Request 7"}),
            (200, {"executionStatus": "Completed", "outcome": "Error"}),
            "Completed Error",
        ),
    ],
)
def test_dotstat_status_answers(
    import_answer: tuple[int, Any], status_answer: tuple[int, Any] | None, line: str
) -> None:
    """The status step copes with no request ID, an error, and a failed import."""
    transfer = {"import/sdmxFile": [import_answer]}
    if status_answer:
        transfer["status/request"] = [status_answer]
    fake = FakeRegistry(None, submit_status=201, submit_body=b"", transfer=transfer)
    outcome = _apply(_nsi(fake), yes=True, wait=1)
    result = found(outcome.steps[-1].result)
    assert any(line in m for m in result.messages)
    assert result.ok is (status_answer is None)


@pytest.mark.parametrize(
    ("answer", "line"),
    [
        ((400, {"success": False, "message": "Bad file"}), "Bad file"),
        ((502, b"Bad gateway"), "HTTP 502 Bad gateway"),
    ],
)
def test_dotstat_refused_report(answer: tuple[int, Any], line: str) -> None:
    """A refused import ends apply with the Transfer service's message."""
    fake = FakeRegistry(
        None, submit_status=201, submit_body=b"", transfer={"import/sdmxFile": [answer]}
    )
    outcome = _apply(_nsi(fake), yes=True, wait=1)
    assert outcome.steps[-1].name == "report"
    result = found(outcome.steps[-1].result)
    assert not result.ok
    assert result.messages == [line]


def test_dotstat_initialisation_already_running() -> None:
    """HTTP 409 on init: another initialisation runs; apply says to wait."""
    fake = FakeRegistry(
        None,
        submit_status=201,
        submit_body=b"",
        transfer={"init/dataflow": [(409, {"success": False})]},
    )
    with pytest.raises(Ddi2SdmxError, match="run apply again in a minute"):
        _apply(_nsi(fake), yes=True)


@pytest.mark.parametrize(
    ("kwargs", "env", "message"),
    [
        ({"transfer_url": None}, {}, "pass --transfer-url"),
        ({"dataspace": None}, {}, "Pass --dataspace"),
        ({}, {"DDI2SDMX_REGISTRY_TOKEN": ""}, "needs a Bearer token"),
    ],
)
def test_dotstat_prerequisites(
    monkeypatch: pytest.MonkeyPatch,
    kwargs: dict[str, Any],
    env: dict[str, str],
    message: str,
) -> None:
    """The Transfer service needs its URL, the dataspace and a token, even dry."""
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("DDI2SDMX_REGISTRY_USER", "u")
    monkeypatch.setenv("DDI2SDMX_REGISTRY_PASSWORD", "p")
    with pytest.raises(Ddi2SdmxError, match=message):
        _apply(_nsi(FakeRegistry(None), **kwargs))


def test_dotstat_needs_a_dataflow() -> None:
    """The .Stat Suite attaches reference metadata to a Dataflow."""
    with pytest.raises(Ddi2SdmxError, match="to a Dataflow"):
        _plan(_nsi(FakeRegistry(None)), dataflow=False)


def _linked(title: str) -> bytes:
    """The registry's copy of the DSD, linked to the metadata structure ``title``."""
    root = parse_message(_same_dsd())
    dsd = next(root.iter("{*}DataStructure"))
    holder = etree.Element(f"{COM21}Annotations")
    dsd.insert(0, holder)
    note = etree.SubElement(holder, f"{COM21}Annotation")
    etree.SubElement(note, f"{COM21}AnnotationTitle").text = title
    etree.SubElement(note, f"{COM21}AnnotationType").text = "METADATA"
    data: bytes = etree.tostring(root)
    return data


def test_dotstat_without_study_text_sends_the_structures_only() -> None:
    """No text to report: the metadata structure and the linked DSD still go."""
    fake = FakeRegistry(None, submit_status=201, submit_body=b"")
    settings = {"physical_path": SERIES, "physical_instance": "pi-2025", "dsd_id": "S"}
    outcome = _apply(_nsi(fake), yes=True, wait=1, **settings)
    assert [s.name for s in outcome.steps] == [
        "metadata structures",
        "structures",
        "initialisation",
    ]


def test_other_registry_types_take_no_metadata() -> None:
    """Only FMR and the .Stat Suite are known to take reference metadata."""

    class Other(RegistryClient):
        kind = "other"

        def _default_submit_url(self) -> str:
            return self.base_url

    registry = Other(FMR_BASE, transport=httpx.MockTransport(FakeRegistry(None)))
    with pytest.raises(Ddi2SdmxError, match="fmr and dotstat registries only"):
        _plan(registry)


def test_dotstat_dsd_linked_to_another_structure() -> None:
    """A DSD that names another metadata structure is left alone: refused."""
    other = "urn:sdmx:org.sdmx.infomodel.metadatastructure.MetadataStructure=X:MSD(1.0)"
    fake = FakeRegistry(
        _same_dsd(), versions={f"datastructure/{AGENCY}/1.0.0": _linked(other)}
    )
    with pytest.raises(Ddi2SdmxError, match="names another metadata structure, urn"):
        _plan(_nsi(fake))


def test_dotstat_missing_link_sends_the_dsd_alone() -> None:
    """Same DSD without the annotation: it goes again, alone, then init."""
    fake = FakeRegistry(
        _same_dsd(),
        submit_status=201,
        submit_body=b"",
        versions={f"datastructure/{AGENCY}/1.0.0": _same_dsd()},
    )
    outcome = _apply(_nsi(fake), yes=True)
    assert "DSD link : the DSD does not name DDI_C_MSD yet" in str(outcome.plan)
    assert [s.name for s in outcome.steps] == [
        "metadata structures",
        "structures",
        "initialisation",
        "report",
    ]
    sent = snapshot(outcome.steps[1].data)
    assert [key[0] for key in sent.artefacts] == ["DataStructure"]


def test_dotstat_present_link_sends_no_dsd() -> None:
    """Same DSD, already linked, same metadata structure: only the report goes."""
    held = msd_ml21(_converted().structure)
    versions = {
        f"datastructure/{AGENCY}/1.0.0": _linked(msd_urn(AGENCY)),
        f"metadatastructure/{AGENCY}/{MSD_VERSION}": held,
        f"conceptscheme/{AGENCY}/{MSD_VERSION}": held,
    }
    fake = FakeRegistry(
        _same_dsd(), submit_status=201, submit_body=b"", versions=versions
    )
    outcome = _apply(_nsi(fake))
    assert "DSD link : the DSD already names DDI_C_MSD" in str(outcome.plan)
    assert [s.name for s in outcome.steps] == ["report"]


# --- Diff, prune and reads ----------------------------------------------------


def test_metadata_structure_changes_are_named() -> None:
    """Each part of a metadata attribute that differs is one change."""
    data = msd_ml21(_converted().structure)
    old = snapshot(data)
    changed = data.replace(b'maxOccurs="unbounded"', b'maxOccurs="1"', 1)
    found_changes = compare(old, snapshot(changed))
    assert [(c.level, c.what) for c in found_changes] == [
        ("major", "metadata attribute 'DOC_IDNO' maxOccurs is '1' (was 'unbounded')")
    ]


def test_metadataflow_pointing_elsewhere_is_major() -> None:
    """A metadataflow pointing at another metadata structure is a major change."""
    structure = _converted().metadata.structure
    flows = snapshot(structure)
    moved = snapshot(
        structure.replace(
            b"DDI_C_MSD(1.0.0)</str:Structure>", b"X(1.0.0)</str:Structure>"
        )
    )
    key = next(k for k in flows.artefacts if k[0] == "Metadataflow")
    changes = compare(
        Snapshot({key: flows.artefacts[key]}), Snapshot({key: moved.artefacts[key]})
    )
    assert [c.what for c in changes] == [
        f"now points at {AGENCY}:X (was {AGENCY}:DDI_C_MSD)"
    ]


def test_prune() -> None:
    """Artefacts are taken out with the lists they empty; nothing left gives b''."""
    data = _converted().metadata.structure.replace(
        b"<str:MetadataStructures>", b"<!-- kept --><str:MetadataStructures>", 1
    )
    keys = list(snapshot(data).artefacts)
    msd = [k for k in keys if k[0] == "MetadataStructure"]
    left = prune(data, msd)
    assert sorted(snapshot(left).artefacts) == sorted(k for k in keys if k not in msd)
    assert b"MetadataStructures" not in left
    assert b"<!-- kept -->" in left
    assert prune(data, keys) == b""


def test_a_406_is_asked_again_in_sdmx_ml_30() -> None:
    """An artefact the registry cannot give in 2.1 is read in 3.0."""
    accepts: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        accepts.append(request.headers["Accept"])
        if "version=2.1" in request.headers["Accept"]:
            return httpx.Response(406, text="not acceptable")
        return httpx.Response(200, content=b"<x/>")

    registry = FmrRegistry(FMR_BASE, transport=httpx.MockTransport(answer))
    assert registry.fetch_version("metadatastructure", AGENCY, "1.0.0") == b"<x/>"
    assert accepts == [
        "application/vnd.sdmx.structure+xml;version=2.1",
        "application/vnd.sdmx.structure+xml;version=3.0.0",
    ]


# --- Command line -------------------------------------------------------------


@pytest.fixture
def cli_fake(monkeypatch: pytest.MonkeyPatch) -> FakeRegistry:
    """Route the CLI's registry through a fake one that has nothing yet."""
    import ddi2sdmx.registry as registry_module

    fake = FakeRegistry(None, submit_status=201, submit_body=FMR_OK)
    real = registry_module.make_registry

    def fake_make(kind: str, base_url: str, **kwargs: Any) -> Any:  # noqa: ANN401
        return real(kind, base_url, transport=httpx.MockTransport(fake), **kwargs)

    monkeypatch.setattr(registry_module, "make_registry", fake_make)
    return fake


def _config(tmp_path: Path, **extra: str) -> Path:
    cfg = tmp_path / "conv.toml"
    lines = [
        f'physical = "{STUDY.as_posix()}"',
        "dataflow = true",
        'lang = ["en", "fr"]',
    ]
    lines += [f'{key} = "{value}"' for key, value in extra.items()]
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return cfg


def _run(*args: str) -> Any:  # noqa: ANN401
    return CliRunner().invoke(main, list(args))


def test_cli_plan_metadata(cli_fake: FakeRegistry, tmp_path: Path) -> None:
    """plan --metadata prints the metadata lines; --json has them too."""
    cfg = str(_config(tmp_path))
    common = ["plan", "--config", cfg, "--registry", FMR_BASE, "--registry-type", "fmr"]
    result = _run(*common, "--metadata")
    assert result.exit_code == 0, result.output
    assert "MSD      : ca.example:DDI_C_MSD(1.0.0)" in result.stdout
    as_json = json.loads(_run(*common, "--metadata", "--json").stdout)
    assert as_json["metadata"]["report"]["values"] == 55


def test_cli_apply_metadata_dry_run_lists_the_steps(
    cli_fake: FakeRegistry, tmp_path: Path
) -> None:
    """Without --yes, apply --metadata lists each step and writes nothing."""
    out = tmp_path / "out.xml"
    cfg = str(_config(tmp_path, output_sdmx=out.as_posix()))
    result = _run(
        "apply", "--config", cfg, "--registry", NSI_BASE, "--registry-type", "dotstat",
        "--metadata", "--transfer-url", TRANSFER, "--dataspace", "design",
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert "Nothing sent. Run again with --yes to send, in order:" in result.stderr
    assert re.search(
        r"1\. metadata structures: \d+ bytes to https://nsi", result.stderr
    )
    assert f"3. initialisation: {TRANSFER}/3/init/dataflow" in result.stderr
    assert not out.exists()
    assert not cli_fake.posts


def test_cli_apply_metadata_sends(cli_fake: FakeRegistry, tmp_path: Path) -> None:
    """With --yes, each step's URL and answer are printed, then what was published."""
    cfg = str(_config(tmp_path))
    result = _run(
        "apply", "--config", cfg, "--registry", NSI_BASE, "--registry-type", "dotstat",
        "--metadata", "--transfer-url", TRANSFER, "--dataspace", "design", "--yes",
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert f"report: {TRANSFER}/3/import/sdmxFile" in result.stderr
    assert (
        "Published ca.example:STUDY33_INSTANCE 1.0.0, the metadata structure and "
        "the reference metadata (55 values)."
    ) in result.stderr
    assert "importing the report as request 42" in result.stderr


def test_cli_apply_metadata_waits(cli_fake: FakeRegistry, tmp_path: Path) -> None:
    """--wait follows the import and prints its outcome, not the request ID."""
    cfg = str(_config(tmp_path))
    result = _run(
        "apply", "--config", cfg, "--registry", NSI_BASE, "--registry-type", "dotstat",
        "--metadata", "--transfer-url", TRANSFER, "--dataspace", "design", "--yes",
        "--wait", "1",
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert "  Request 42: Completed Success" in result.stderr
    assert "importing the report" not in result.stderr


def test_cli_apply_metadata_adds_the_agency(
    cli_fake: FakeRegistry, tmp_path: Path
) -> None:
    """A missing agency is named in the dry run, then added before the steps."""
    cli_fake.agencies = []
    cfg = str(_config(tmp_path))
    common = ["apply", "--config", cfg, "--registry", FMR_BASE, "--registry-type"]
    dry = _run(*common, "fmr", "--metadata", "--create-agency")
    assert "It would first add agency ca.example" in dry.stderr
    sent = _run(*common, "fmr", "--metadata", "--create-agency", "--yes")
    assert sent.exit_code == 0, sent.output
    assert "Added agency ca.example" in sent.stderr


def test_cli_apply_without_changes_or_metadata(
    cli_fake: FakeRegistry, tmp_path: Path
) -> None:
    """Without --metadata, an unchanged DSD prints the plan and nothing else."""
    cli_fake.held = _same_dsd()
    cfg = str(_config(tmp_path))
    result = _run(
        "apply", "--config", cfg, "--registry", FMR_BASE, "--registry-type", "fmr"
    )
    assert result.exit_code == 0, result.output
    assert "Changes  : none; nothing to publish." in result.stdout
    assert result.stderr == ""


def test_cli_apply_metadata_refused(cli_fake: FakeRegistry, tmp_path: Path) -> None:
    """A refused step ends apply with exit code 1, naming the step."""
    cli_fake.metadata_answer = (400, {"errors": [{"title": "Bad set"}]})
    cfg = str(_config(tmp_path))
    result = _run(
        "apply", "--config", cfg, "--registry", FMR_BASE, "--registry-type", "fmr",
        "--metadata", "--yes",
    )  # fmt: skip
    assert result.exit_code == 1
    assert "  Error Bad set" in result.stderr
    assert "The registry did not accept the report (HTTP 400)." in result.stderr


def test_cli_apply_metadata_nothing_to_send(
    cli_fake: FakeRegistry, tmp_path: Path
) -> None:
    """When everything is there already and there is no text, nothing is sent."""
    settings = {"physical_path": SERIES, "physical_instance": "pi-2025", "dsd_id": "S"}
    common = {"dataflow": True, "lang": ["en", "fr"], **settings}
    meta = _quiet(convert, metadata=True, **common)
    cli_fake.held = _quiet(convert, output_format="sdmx-ml-2.1", **common).sdmx_bytes
    for kind in ("metadatastructure", "conceptscheme", "metadataflow"):
        cli_fake.versions[f"{kind}/{AGENCY}/1.0.0"] = meta.metadata.structure
    cfg = tmp_path / "conv.toml"
    cfg.write_text(
        f'physical = "{SERIES.as_posix()}"\nphysical_instance = "pi-2025"\n'
        'dsd_id = "S"\ndataflow = true\nlang = ["en", "fr"]\n',
        encoding="utf-8",
    )
    result = _run(
        "apply", "--config", str(cfg), "--registry", FMR_BASE, "--registry-type", "fmr",
        "--metadata", "--yes",
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert "Nothing to send." in result.stderr


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (
            ["--registry-type", "fmr", "--transfer-url", TRANSFER],
            "--transfer-url is for --registry-type dotstat, not fmr",
        ),
        (
            ["--registry-type", "dotstat", "--action", "Replace"],
            "--action is for --registry-type fmr",
        ),
        (
            ["--registry-type", "fmr", "--metadata-url", "https://x"],
            "--metadata-url goes with --metadata",
        ),
        (["--registry-type", "dotstat", "--wait", "3"], "--wait goes with --metadata"),
    ],
)
def test_cli_apply_refuses_misplaced_options(
    tmp_path: Path, args: list[str], message: str
) -> None:
    """Options of the other registry type, or meant for --metadata, are refused."""
    cfg = str(_config(tmp_path))
    result = _run("apply", "--config", cfg, "--registry", "https://x", *args)
    assert result.exit_code == 2
    assert message in result.stderr
