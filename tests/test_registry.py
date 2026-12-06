"""Publishing to FMR and .Stat Suite: diff, semantic versions, submission.

No real registry is reachable from the tests: each test serves the
registry's REST answers from an ``httpx.MockTransport``.
"""

from __future__ import annotations

import base64
import copy
import json
import re
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from click.testing import CliRunner
from hypothesis import given

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.registry import (
    DotStatRegistry,
    FmrRegistry,
    apply,
    make_registry,
    plan,
)
from ddi2sdmx.registry.diff import Item, bump, compare, level_of, snapshot
from tests.helpers import FakeRegistry, found
from tests.strategies import Survey, fragments, surveys, write_fragment_instance

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"
FMR_BASE = "https://fmr.example.org/ws/public/sdmxapi/rest"
NSI_BASE = "https://nsi.example.org/rest"

NSI_PARTIAL = b"""<?xml version="1.0" encoding="utf-8"?>
<message:Error
    xmlns:common="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common"
    xmlns:message="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message">
  <message:ErrorMessage code="160">
    <common:Text xml:lang="en">Codelist CL_SEX is final and cannot change</common:Text>
  </message:ErrorMessage>
</message:Error>"""


def _settings(**overrides: Any) -> dict[str, Any]:  # noqa: ANN401
    """convert() arguments for a small DSD called S."""
    return {
        "physical_path": SERIES,
        "physical_instance": "pi-2025",
        "dsd_id": "S",
        "dataflow": True,
        "lang": ["en", "fr"],
        **overrides,
    }


def _registry_copy(**overrides: Any) -> bytes:  # noqa: ANN401
    """What the registry holds: the 2024 wave, as SDMX-ML 2.1, version 1.0."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        settings = {
            "physical_instance": "pi-2024",
            "artefact_version": "1.0",
            "output_format": "sdmx-ml-2.1",
            **overrides,
        }
        return convert(**_settings(**settings)).sdmx_bytes


def _fmr(fake: FakeRegistry, **kwargs: Any) -> FmrRegistry:  # noqa: ANN401
    return FmrRegistry(FMR_BASE, transport=httpx.MockTransport(fake), **kwargs)


def _nsi(fake: FakeRegistry, **kwargs: Any) -> DotStatRegistry:  # noqa: ANN401
    return DotStatRegistry(NSI_BASE, transport=httpx.MockTransport(fake), **kwargs)


# ---------------------------------------------------------------------------
# Versions and diffs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("version", "level", "expected"),
    [
        ("1.2.3", "major", "2.0.0"),
        ("1.2.3", "minor", "1.3.0"),
        ("1.2.3", "patch", "1.2.4"),
        ("1.0", "minor", "1.1.0"),
        ("1.0", "none", "1.0"),
    ],
)
def test_bump(version: str, level: str, expected: str) -> None:
    """Semantic version bumps; SDMX 2.1 two-part versions are accepted."""
    assert bump(version, level) == expected


def test_bump_rejects_non_numbers() -> None:
    """A version like 'draft' cannot be raised."""
    with pytest.raises(Ddi2SdmxError, match="numbers"):
        bump("draft", "minor")


def _snap() -> Any:  # noqa: ANN401
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return snapshot(convert(**_settings()).sdmx_bytes)


def _drop_code(s: Any) -> None:  # noqa: ANN401
    del s.find("Codelist", "ca.example", "CL_SEX").items["1"]


def _add_code(s: Any) -> None:  # noqa: ANN401
    s.find("Codelist", "ca.example", "CL_SEX").items["3"] = Item((("en", "X"),))


def _rename_code(s: Any) -> None:  # noqa: ANN401
    cl = s.find("Codelist", "ca.example", "CL_SEX")
    cl.items["1"] = Item((("en", "Man"),), (), cl.items["1"].detail)


def _move_code(s: Any) -> None:  # noqa: ANN401
    cl = s.find("Codelist", "ca.example", "CL_SEX")
    cl.items["1"] = Item(cl.items["1"].names, (), ("2",))


def _role(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    dsd.items["REGION"] = Item(detail=("attribute", *dsd.items["REGION"].detail[1:]))


def _representation(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    detail = dsd.items["REGION"].detail
    dsd.items["REGION"] = Item(detail=("dimension", "text String", *detail[2:]))


def _position(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    detail = dsd.items["REGION"].detail
    dsd.items["REGION"] = Item(detail=(detail[0], detail[1], "9", *detail[3:]))


def _reconcept(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    detail = dsd.items["REGION"].detail
    dsd.items["REGION"] = Item(detail=(*detail[:3], "OTHER:CS_OTHER.REGION"))


def _add_time(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    dsd.items["TIME_PERIOD"] = Item(detail=("time dimension", "time", ""))


def _add_dimension(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    dsd.items["AGE"] = Item(detail=("dimension", "text Decimal", "3"))


def _add_attribute(s: Any) -> None:  # noqa: ANN401
    dsd = s.find("DataStructure", "ca.example", "S")
    dsd.items["NOTE"] = Item(detail=("attribute", "text String", ""))


def _repoint(s: Any) -> None:  # noqa: ANN401
    s.find("Dataflow", "ca.example", "DF_S").items["structure"] = Item(
        detail=("ca.example:OTHER",)
    )


def _rename_dsd(s: Any) -> None:  # noqa: ANN401
    s.find("DataStructure", "ca.example", "S").names = (("en", "New"),)


def _new_artefact(s: Any) -> None:  # noqa: ANN401
    art = copy.deepcopy(s.find("Codelist", "ca.example", "CL_SEX"))
    art.id = "CL_NEW"
    s.artefacts[art.key] = art


@pytest.mark.parametrize(
    ("change", "level", "words"),
    [
        (_drop_code, "major", "code '1' removed"),
        (_add_code, "minor", "code '3' added"),
        (_rename_code, "patch", "name or description changed"),
        (_move_code, "minor", "moved in the hierarchy"),
        (_role, "major", "became an attribute (was a dimension)"),
        (_representation, "major", "representation is text String"),
        (_position, "major", "moved to position 9"),
        (_reconcept, "major", "concept is OTHER:CS_OTHER.REGION"),
        (_add_time, "major", "time dimension 'TIME_PERIOD' added"),
        (_add_dimension, "major", "dimension 'AGE' added"),
        (_add_attribute, "minor", "attribute 'NOTE' added"),
        (_repoint, "major", "now points at ca.example:OTHER"),
        (_rename_dsd, "patch", "name changed"),
        (_new_artefact, "minor", "new artefact"),
    ],
    ids=lambda v: v.__name__.lstrip("_") if callable(v) else None,
)
def test_each_kind_of_change_is_rated(
    change: Callable[[Any], None], level: str, words: str
) -> None:
    """Removals and meaning changes are major, additions minor, names patch."""
    old = _snap()
    new = copy.deepcopy(old)
    change(new)
    found = compare(old, new)
    assert level_of(found) == level, found
    assert any(words in c.what for c in found), found


def test_no_change_is_rated_none() -> None:
    """A snapshot compared with a copy of itself has no changes."""
    old = _snap()
    assert compare(old, copy.deepcopy(old)) == []
    assert level_of([]) == "none"


@given(surveys())
def test_same_survey_has_no_changes(survey: Survey) -> None:
    """A message compared with itself, in 3.0 or 2.1, has no changes; adding
    a code is never more than minor and removing one is always major."""
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "s.xml"
        path.write_bytes(write_fragment_instance(fragments(survey)))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ml30 = convert(path, dsd_id="S").sdmx_bytes
            ml21 = convert(path, dsd_id="S", output_format="sdmx-ml-2.1").sdmx_bytes
    old = snapshot(ml30)
    assert compare(old, snapshot(ml21)) == []
    codelist = next(a for a in old.artefacts.values() if a.kind == "Codelist")
    added = copy.deepcopy(old)
    added.artefacts[codelist.key].items["ZZ_NEW"] = Item((("en", "new"),))
    assert level_of(compare(old, added)) == "minor"
    removed = copy.deepcopy(old)
    removed.artefacts[codelist.key].items.popitem()
    assert level_of(compare(old, removed)) == "major"


def test_snapshot_refuses_what_is_not_sdmx() -> None:
    """A registry answer that is not SDMX-ML structure is a clear error."""
    with pytest.raises(Ddi2SdmxError, match="not XML"):
        snapshot(b"<oops")
    with pytest.raises(Ddi2SdmxError, match=re.escape("not an SDMX-ML 2.1 or 3.0")):
        snapshot(b"<html/>")


# ---------------------------------------------------------------------------
# plan
# ---------------------------------------------------------------------------


def test_plan_for_a_new_dsd() -> None:
    """Not in the registry yet: publish as the configured version."""
    fake = FakeRegistry(held=None)
    result = plan(_fmr(fake), **_settings(artefact_version="1.0.0"))
    assert (result.level, result.remote_version, result.proposed_version) == (
        "new",
        None,
        "1.0.0",
    )
    get = fake.requests[0]
    assert get.url.path.endswith("/datastructure/ca.example/S/latest")
    assert get.url.params["references"] == "all"
    assert "version=2.1" in get.headers["Accept"]
    assert "not in the registry yet" in str(result)


def test_plan_against_an_older_version() -> None:
    """The registry's 2.1 copy of another wave: major change, 1.0 -> 2.0.0."""
    fake = FakeRegistry(held=_registry_copy())
    result = plan(_nsi(fake), **_settings())
    assert result.remote_version == "1.0"
    assert result.level == "major"
    assert result.proposed_version == "2.0.0"
    whats = [c.what for c in result.changes]
    assert "dimension 'REGION' added" in whats
    assert "attribute 'INCOME' removed" in whats
    text = str(result)
    assert "Version  : 1.0 -> 2.0.0" in text
    data = result.to_dict()
    assert data["level"] == "major"
    assert data["changes"][0]["level"] == "major"


def test_plan_with_nothing_changed() -> None:
    """Same content: nothing to publish, and apply sends nothing."""
    fake = FakeRegistry(held=_registry_copy(physical_instance="pi-2025"))
    result = plan(_fmr(fake), **_settings())
    assert result.level == "none"
    assert "nothing to publish" in str(result)
    outcome = apply(_fmr(fake), yes=True, **_settings())
    assert not outcome.submitted
    assert fake.posts == []


@pytest.mark.parametrize(
    ("fake", "message"),
    [
        (FakeRegistry(held=None, fetch_status=500), "refused"),
        (FakeRegistry(held=b"<x/>"), "not an SDMX-ML"),
    ],
)
def test_plan_reports_registry_problems(fake: FakeRegistry, message: str) -> None:
    """HTTP errors and odd answers are explained."""
    with pytest.raises(Ddi2SdmxError, match=message):
        plan(_fmr(fake), **_settings())


def test_plan_when_the_answer_lacks_the_dsd() -> None:
    """An answer without the DSD asked for is an error."""
    fake = FakeRegistry(held=_registry_copy(dsd_id="OTHER"))
    with pytest.raises(Ddi2SdmxError, match="does not contain that DSD"):
        plan(_fmr(fake), **_settings())


def test_unreachable_registry() -> None:
    """Network failures become a Ddi2SdmxError naming the URL."""

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    registry = FmrRegistry(FMR_BASE, transport=httpx.MockTransport(down), token="t")
    with pytest.raises(Ddi2SdmxError, match="Could not reach"):
        plan(registry, **_settings())
    with pytest.raises(Ddi2SdmxError, match="Could not reach"):
        registry.submit(b"<x/>")


# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------


def test_fmr_apply_needs_yes_then_replaces(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without yes nothing is sent; with it, SDMX-ML 3.0 goes to the secure
    endpoint with Basic auth from the environment. A new version of a DSD
    FMR holds goes with Action: Replace (FMR refuses Append for it)."""
    monkeypatch.delenv("DDI2SDMX_REGISTRY_TOKEN", raising=False)
    monkeypatch.setenv("DDI2SDMX_REGISTRY_USER", "phil")
    monkeypatch.setenv("DDI2SDMX_REGISTRY_PASSWORD", "secret")
    fake = FakeRegistry(held=_registry_copy())

    dry = apply(_fmr(fake), **_settings())
    assert not dry.submitted
    assert fake.posts == []
    assert b'version="2.0.0"' in dry.data
    assert b"v3_0" in dry.data

    done = apply(_fmr(fake), yes=True, **_settings())
    assert done.submitted
    assert done.result is not None
    assert done.result.ok
    post = fake.posts[0]
    assert str(post.url) == "https://fmr.example.org/ws/secure/sdmxapi/rest"
    assert post.headers["Action"] == "Replace"
    assert (
        post.headers["Authorization"]
        == "Basic " + base64.b64encode(b"phil:secret").decode()
    )
    assert b'version="2.0.0"' in post.content
    assert done.result.messages[0].startswith("Success urn:sdmx:")


def test_fmr_new_dsd_appends(monkeypatch: pytest.MonkeyPatch) -> None:
    """A DSD the registry does not have goes with Action: Append."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    fake = FakeRegistry(held=None)
    done = apply(_fmr(fake), yes=True, **_settings())
    assert done.submitted
    assert fake.posts[0].headers["Action"] == "Append"


def test_fmr_missing_agency(monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing agency stops apply with a hint, unless create_agency is
    set: then it is merged into SDMX:AGENCIES first."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    fake = FakeRegistry(held=None, agencies=["OTHER"])
    with pytest.raises(Ddi2SdmxError, match=r"no agency ca\.example.*--create-agency"):
        apply(_fmr(fake), yes=True, **_settings())
    assert fake.posts == []

    done = apply(_fmr(fake), yes=True, create_agency=True, **_settings())
    assert done.submitted
    agency_post, structures = fake.posts
    assert agency_post.headers["Action"] == "Merge"
    assert b'<str:Agency id="ca.example">' in agency_post.content
    assert b'agencyID="SDMX"' in agency_post.content
    assert structures.headers["Action"] == "Append"

    fake = FakeRegistry(held=None, agencies=[])
    with pytest.raises(Ddi2SdmxError, match=re.escape("no agency ca.example")):
        apply(_fmr(fake), yes=True, **_settings())


def test_fmr_agency_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """If FMR refuses the new agency, nothing else is sent."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")

    class Refuses(FakeRegistry):
        def __call__(self, request: httpx.Request) -> httpx.Response:
            if request.method == "POST":
                self.requests.append(request)
                return httpx.Response(403, text="Forbidden")
            return super().__call__(request)

    fake = Refuses(held=None, agencies=["OTHER"])
    with pytest.raises(
        Ddi2SdmxError, match=re.escape("Could not add agency ca.example")
    ):
        apply(_fmr(fake), yes=True, create_agency=True, **_settings())
    assert len(fake.posts) == 1


@pytest.mark.parametrize("registry", ["fmr", "dotstat"])
def test_never_overwrites_a_published_version(
    monkeypatch: pytest.MonkeyPatch, registry: str
) -> None:
    """If the registry already holds an artefact at the version apply
    would publish, with other content, nothing is sent. The same content
    at that version is fine."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    make = _fmr if registry == "fmr" else _nsi
    # A stray CL_SEX(2.0.0) with other codes, as a manual upload might leave.
    stray = _registry_copy(artefact_version="2.0.0", lang=["fr"])
    fake = FakeRegistry(
        held=_registry_copy(), versions={"codelist/ca.example/2.0.0": stray}
    )
    for yes in (False, True):  # a dry run stops on it too
        with pytest.raises(Ddi2SdmxError, match=r"overwrite it: Codelist ca\.example:"):
            apply(make(fake), yes=yes, **_settings())
    assert fake.posts == []

    same = apply(make(FakeRegistry(held=_registry_copy())), **_settings()).data
    fake = FakeRegistry(
        held=_registry_copy(), versions={"codelist/ca.example/2.0.0": same}
    )
    assert apply(make(fake), yes=True, **_settings()).submitted


def test_bearer_token_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    """A token from the environment is used before user and password."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    monkeypatch.setenv("DDI2SDMX_REGISTRY_USER", "phil")
    monkeypatch.setenv("DDI2SDMX_REGISTRY_PASSWORD", "secret")
    fake = FakeRegistry(held=None)
    apply(_fmr(fake, action="Replace"), yes=True, **_settings())
    assert fake.posts[0].headers["Authorization"] == "Bearer abc"
    assert fake.posts[0].headers["Action"] == "Replace"


def test_dotstat_apply_sends_21_and_reports_partial_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """.Stat gets SDMX-ML 2.1 at {base}/structure; a 207 answer with an
    error is reported as not accepted."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    fake = FakeRegistry(
        held=_registry_copy(), submit_status=207, submit_body=NSI_PARTIAL
    )
    done = apply(_nsi(fake), yes=True, **_settings())
    post = fake.posts[0]
    assert str(post.url) == f"{NSI_BASE}/structure"
    assert b"v2_1" in post.content
    assert b'version="2.0.0"' in post.content
    assert "Action" not in post.headers
    assert done.result is not None
    assert not done.result.ok
    assert done.result.status_code == 207
    assert done.result.messages == [
        "Error 160 Codelist CL_SEX is final and cannot change"
    ]


def test_submit_without_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    """No token and no user/password: nothing is sent."""
    for name in ("TOKEN", "USER", "PASSWORD"):
        monkeypatch.delenv(f"DDI2SDMX_REGISTRY_{name}", raising=False)
    with pytest.raises(Ddi2SdmxError, match="No registry credentials"):
        _nsi(FakeRegistry(held=None)).submit(b"<x/>")


def test_http_error_without_sdmx_body() -> None:
    """A plain HTTP error still gives a readable message."""
    fake = FakeRegistry(held=None, submit_status=401, submit_body=b"Unauthorized")
    answer = _nsi(fake, token="t").submit(b"<x/>")
    assert not answer.ok
    assert answer.messages == ["HTTP 401 Unauthorized"]


def test_registry_types() -> None:
    """make_registry builds each type; bad types and FMR actions are named."""
    assert isinstance(make_registry("fmr", FMR_BASE), FmrRegistry)
    nsi = make_registry("dotstat", NSI_BASE + "/")
    assert isinstance(nsi, DotStatRegistry)
    assert nsi.submit_url == f"{NSI_BASE}/structure"
    assert make_registry("fmr", "https://h/api").submit_url == "https://h/api"
    with pytest.raises(Ddi2SdmxError, match="fmr or dotstat"):
        make_registry("ckan", FMR_BASE)
    with pytest.raises(Ddi2SdmxError, match="Append, Merge or Replace"):
        FmrRegistry(FMR_BASE, action="Delete")


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


@pytest.fixture
def cli_registry(monkeypatch: pytest.MonkeyPatch) -> FakeRegistry:
    """Route the CLI's registry through a fake one."""
    import ddi2sdmx.registry as registry_module

    fake = FakeRegistry(held=_registry_copy())
    real = registry_module.make_registry

    def fake_make(kind: str, base_url: str, **kwargs: Any) -> Any:  # noqa: ANN401
        return real(kind, base_url, transport=httpx.MockTransport(fake), **kwargs)

    monkeypatch.setattr(registry_module, "make_registry", fake_make)
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "abc")
    return fake


def _config(tmp_path: Path) -> Path:
    cfg = tmp_path / "conv.toml"
    cfg.write_text(
        f'physical = "{SERIES.as_posix()}"\n'
        'physical_instance = "pi-2025"\n'
        'dsd_id = "S"\n'
        "dataflow = true\n",
        encoding="utf-8",
    )
    return cfg


def test_cli_plan_and_apply(cli_registry: FakeRegistry, tmp_path: Path) -> None:
    """plan prints the changes; apply needs --yes; then it publishes."""
    cfg = _config(tmp_path)
    runner = CliRunner()
    common = ["--config", str(cfg), "--registry", FMR_BASE, "--registry-type", "fmr"]

    result = runner.invoke(main, ["plan", *common])
    assert result.exit_code == 0, result.output
    assert "Version  : 1.0 -> 2.0.0" in result.stdout

    result = runner.invoke(main, ["plan", *common, "--json"])
    assert json.loads(result.stdout)["proposed_version"] == "2.0.0"

    result = runner.invoke(main, ["apply", *common])
    assert result.exit_code == 0, result.output
    assert "Run again with --yes" in result.stderr
    assert cli_registry.posts == []

    result = runner.invoke(main, ["apply", *common, "--yes"])
    assert result.exit_code == 0, result.output
    assert "Published ca.example:S 2.0.0" in result.stderr


def test_cli_apply_without_yes_writes_nothing_and_checks(
    cli_registry: FakeRegistry, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A dry run leaves output_sdmx alone, says which agency it would add,
    and stops on the checks a real run would stop on."""
    cfg = _config(tmp_path)
    out = tmp_path / "out.xml"
    cfg.write_text(
        cfg.read_text(encoding="utf-8") + f'output_sdmx = "{out.as_posix()}"\n',
        encoding="utf-8",
    )
    cli_registry.agencies = ["OTHER"]
    common = ["--config", str(cfg), "--registry", FMR_BASE, "--registry-type", "fmr"]
    runner = CliRunner()

    result = runner.invoke(main, ["apply", *common])
    assert result.exit_code == 1
    assert "no agency ca.example" in result.stderr

    result = runner.invoke(main, ["apply", *common, "--create-agency"])
    assert result.exit_code == 0, result.output
    assert "It would first add agency ca.example" in result.stderr
    assert cli_registry.posts == []
    assert not out.exists()

    result = runner.invoke(main, ["apply", *common, "--create-agency", "--yes"])
    assert result.exit_code == 0, result.output
    assert "Added agency ca.example to the registry's agency" in result.stderr
    assert b'version="2.0.0"' in out.read_bytes()

    monkeypatch.delenv("DDI2SDMX_REGISTRY_TOKEN")
    result = runner.invoke(main, ["apply", *common, "--create-agency"])
    assert result.exit_code == 1
    assert "No registry credentials" in result.stderr


def test_cli_apply_refused(cli_registry: FakeRegistry, tmp_path: Path) -> None:
    """A refusal exits with 1 and shows the registry's message."""
    cli_registry.submit_status = 409
    cli_registry.submit_body = NSI_PARTIAL
    result = CliRunner().invoke(
        main,
        [
            "apply",
            "--config",
            str(_config(tmp_path)),
            "--registry",
            NSI_BASE,
            "--registry-type",
            "dotstat",
            "--yes",
        ],
    )
    assert result.exit_code == 1
    assert "Error 160" in result.stderr
    assert "HTTP 409" in result.stderr


def test_cli_registry_errors(tmp_path: Path) -> None:
    """A broken config is reported by plan and apply."""
    cfg = tmp_path / "bad.toml"
    cfg.write_text("nonsense = 1\n", encoding="utf-8")
    for command in ("plan", "apply"):
        result = CliRunner().invoke(
            main,
            [
                command,
                "--config",
                str(cfg),
                "--registry",
                FMR_BASE,
                "--registry-type",
                "fmr",
            ],
        )
        assert result.exit_code == 1
        assert "Unknown key" in result.stderr


# ---------------------------------------------------------------------------
# What snapshot() reads from real messages
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fmt", ["sdmx-ml-3.0", "sdmx-ml-2.1"])
def test_snapshot_reads_every_detail(fmt: str) -> None:
    """Names, descriptions, code parents, roles, representations,
    positions, the time dimension, the measure and the Dataflow target are
    read the same from SDMX-ML 3.0 and 2.1."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        data = convert(
            DATA / "ddi33_instance.xml",
            lang=["en", "fr"],
            time_dimension=True,
            dataflow=True,
            output_format=fmt,
        ).sdmx_bytes
    snap = snapshot(data)
    geo = snap.find("Codelist", "ca.example", "CL_GEOGRAPHY")
    assert geo is not None
    assert geo.version == "1.0.0"
    assert geo.names == (("en", "Geography"), ("fr", "Géographie"))
    assert geo.items["E"] == Item(
        (("en", "Eastern Canada"), ("fr", "Est du Canada")), (), ("",)
    )
    assert geo.items["12"].detail == ("E",)

    scheme = snap.find("ConceptScheme", "ca.example", "CS_DDI33_INSTANCE")
    assert scheme is not None
    prov = scheme.items["PROV"]
    assert prov.names == (
        ("en", "Province of residence"),
        ("fr", "Province de résidence"),
    )
    assert prov.descriptions == (
        ("en", "In which province do you live?"),
        ("fr", "Dans quelle province habitez-vous?"),
    )

    dsd = snap.find("DataStructure", "ca.example", "DDI33_INSTANCE")
    assert dsd is not None
    assert dsd.names[0] == ("en", "Example Health Survey 2025")
    cs = "ca.example:CS_DDI33_INSTANCE."  # the concept, without its version
    assert {k: v.detail for k, v in dsd.items.items()} == {
        "PROV": ("dimension", "codelist ca.example:CL_GEOGRAPHY", "1", cs + "PROV"),
        "GENHLTH": (
            "dimension",
            "codelist ca.example:CL_HEALTH_RATING",
            "2",
            cs + "GENHLTH",
        ),
        "TIME_PERIOD": ("time dimension", "time", "", cs + "TIME_PERIOD"),
        "AGE": ("attribute", "text Decimal", "", cs + "AGE"),
        "OBS_VALUE": ("measure", "", "", cs + "OBS_VALUE"),
    }
    flow = snap.find("Dataflow", "ca.example", "DF_DDI33_INSTANCE")
    assert flow is not None
    assert flow.items["structure"].detail == ("ca.example:DDI33_INSTANCE",)
    assert str(flow) == "Dataflow ca.example:DF_DDI33_INSTANCE(1.0.0)"


def test_snapshot_finds_the_namespace_inside_and_defaults_the_version() -> None:
    """The structure namespace may be declared below the root; a missing
    version reads as 1.0; SDMX-ML 2.0 is not read."""
    s30 = "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"
    message = (
        "<m:Structure xmlns:m='http://www.sdmx.org/resources/sdmxml/schemas/"
        "v3_0/message'><m:Structures>"
        f"<s:Codelists xmlns:s='{s30}'><s:Codelist id='CL' agencyID='A'>"
        "<s:Code id='X'/></s:Codelist></s:Codelists></m:Structures></m:Structure>"
    ).encode()
    snap = snapshot(message)
    codelist = snap.find("Codelist", "A", "CL")
    assert codelist is not None
    assert codelist.version == "1.0"
    assert list(codelist.items) == ["X"]
    old = message.replace(b"v3_0", b"v2_0")
    with pytest.raises(Ddi2SdmxError, match=re.escape("not an SDMX-ML 2.1 or 3.0")):
        snapshot(old)


FMR_FAILURE = b"""<?xml version="1.0" encoding="UTF-8"?>
<mes:RegistryInterface
    xmlns:mes="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message"
    xmlns:reg="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/registry"
    xmlns:com="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/common">
  <mes:SubmitStructureResponse>
    <reg:SubmissionResult>
      <reg:SubmittedStructure action="Append">
        <reg:MaintainableObject urn="urn:x:DSD=A:S(2.0.0)"/>
      </reg:SubmittedStructure>
      <reg:StatusMessage status="Failure">
        <reg:MessageText>
          <com:Text xml:lang="en">already exists</com:Text>
        </reg:MessageText>
      </reg:StatusMessage>
    </reg:SubmissionResult>
  </mes:SubmitStructureResponse>
</mes:RegistryInterface>"""


def test_fmr_failure_status_is_not_ok() -> None:
    """HTTP 200 with a Failure status is a refusal, with its reason."""
    fake = FakeRegistry(held=None, submit_body=FMR_FAILURE)
    answer = _fmr(fake, token="t").submit(b"<x/>")
    assert not answer.ok
    assert answer.messages == ["Failure urn:x:DSD=A:S(2.0.0) already exists"]


def test_dotstat_201_is_ok() -> None:
    """.Stat answers 201 Created with no body on success."""
    fake = FakeRegistry(held=None, submit_status=201, submit_body=b"")
    answer = _nsi(fake, token="t").submit(b"<x/>")
    assert answer.ok
    assert answer.status_code == 201
    assert answer.messages == []


def test_user_without_password_is_not_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    """Basic auth needs both a user and a password."""
    for name in ("TOKEN", "PASSWORD"):
        monkeypatch.delenv(f"DDI2SDMX_REGISTRY_{name}", raising=False)
    monkeypatch.setenv("DDI2SDMX_REGISTRY_USER", "phil")
    with pytest.raises(Ddi2SdmxError, match="No registry credentials"):
        _fmr(FakeRegistry(held=None)).submit(b"<x/>")


def test_bad_request_on_read_is_an_error() -> None:
    """Any 4xx other than 404 is reported, with the URL."""
    with pytest.raises(Ddi2SdmxError, match="HTTP 400 boom"):
        plan(_fmr(FakeRegistry(held=None, fetch_status=400)), **_settings())


def _web_page_404(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        404,
        headers={"Content-Type": "text/html; charset=utf-8"},
        text="<html><body>Page not found</body></html>",
    )


@pytest.mark.parametrize("command", [plan, apply])
def test_a_web_page_404_is_not_an_empty_registry(
    command: Any,  # noqa: ANN401
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A wrong address answers with a web page: that is an error, not "new"."""
    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "t")
    registry = FmrRegistry(FMR_BASE, transport=httpx.MockTransport(_web_page_404))
    with pytest.raises(Ddi2SdmxError, match=r"404 with a web page.*check --registry"):
        command(registry, **_settings())


def test_plan_writes_nothing(tmp_path: Path) -> None:
    """Even with outputs in the settings, plan writes no file."""
    out, prov = tmp_path / "dsd.xml", tmp_path / "prov.ttl"
    plan(_fmr(FakeRegistry(held=None)), **_settings(output_sdmx=out, output_prov=prov))
    assert not out.exists()
    assert not prov.exists()


_OUTPUTS = ("output_sdmx", "output_prov", "output_msd", "output_metadata")


def test_only_apply_yes_writes_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """plan and a dry run write no file, reference metadata included;
    apply --yes writes each file once."""
    import ddi2sdmx

    monkeypatch.setenv("DDI2SDMX_REGISTRY_TOKEN", "t")
    real = ddi2sdmx.convert
    written: list[str] = []

    def counting(**kwargs: Any) -> Any:  # noqa: ANN401
        written.extend(k for k in _OUTPUTS if kwargs.get(k) is not None)
        return real(**kwargs)

    monkeypatch.setattr(ddi2sdmx, "convert", counting)
    paths = {k: tmp_path / f"{k}.out" for k in _OUTPUTS}
    settings = _settings(
        physical_path=DATA / "ddi_codebook25_study.xml",
        physical_instance=None,
        **paths,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        plan(_fmr(FakeRegistry(held=None)), **settings)
        apply(_fmr(FakeRegistry(held=None)), **settings)
        assert written == []
        assert not any(p.exists() for p in paths.values())
        apply(_fmr(FakeRegistry(held=None)), yes=True, **settings)
    assert sorted(written) == sorted(_OUTPUTS)
    assert all(p.stat().st_size for p in paths.values())


_S30 = "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure"
_M30 = "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message"


def _message(structures: str) -> bytes:
    return (
        f'<mes:Structure xmlns:mes="{_M30}" xmlns:str="{_S30}">'
        f"<mes:Structures>{structures}</mes:Structures></mes:Structure>"
    ).encode()


def test_snapshot_reads_sparse_artefacts() -> None:
    """A DSD with no components, a Dataflow with no structure, a dimension
    with no representation, and comments: read without error."""
    snap = snapshot(
        _message(
            "<!-- from a registry -->"
            '<str:DataStructures><str:DataStructure agencyID="A" id="EMPTY" '
            'version="1.0"/><str:DataStructure agencyID="A" id="S" version="1.0">'
            "<str:DataStructureComponents><str:DimensionList>"
            '<str:Dimension id="D"/></str:DimensionList>'
            "</str:DataStructureComponents></str:DataStructure></str:DataStructures>"
            '<str:Dataflows><str:Dataflow agencyID="A" id="DF" version="1.0"/>'
            "</str:Dataflows>"
        )
    )
    assert found(snap.find("DataStructure", "A", "EMPTY")).items == {}
    dsd = found(snap.find("DataStructure", "A", "S"))
    assert dsd.items["D"].detail == ("dimension", "", "1", "")
    dataflow = found(snap.find("Dataflow", "A", "DF"))
    assert dataflow.items["structure"].detail == ("",)


def test_fetch_follows_a_redirect_and_asks_for_sdmx_ml() -> None:
    """A registry behind a moved address still answers; the request asks
    for SDMX-ML 2.1 and keeps its query."""
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if not request.url.path.startswith("/moved/"):
            return httpx.Response(
                301, headers={"Location": f"/moved{request.url.path}?references=all"}
            )
        return httpx.Response(200, content=b"<held/>")

    fmr = FmrRegistry(FMR_BASE, transport=httpx.MockTransport(answer))
    assert fmr.fetch_structure("ca.example", "S") == b"<held/>"
    assert [r.url.path for r in seen] == [
        "/ws/public/sdmxapi/rest/datastructure/ca.example/S/latest",
        "/moved/ws/public/sdmxapi/rest/datastructure/ca.example/S/latest",
    ]
    assert seen[0].url.params["references"] == "all"
    assert "sdmx" in seen[0].headers["Accept"]
