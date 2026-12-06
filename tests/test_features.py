"""Step definitions for the Gherkin scenarios in ``tests/features/``.

Each ``.feature`` file describes what a user can do, in plain English; the
steps below run it through the real command line (``CliRunner``) or the
Python API, on the fixtures in ``tests/data``. They run with the rest of the
suite, so coverage and mutation testing count them.
"""

from __future__ import annotations

import json
import shlex
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest
from click.testing import CliRunner, Result
from lxml import etree
from pytest_bdd import given, parsers, scenarios, then, when
from rdflib import Graph, URIRef
from rdflib.namespace import PROV, RDF

from ddi2sdmx import convert
from ddi2sdmx.backends import validate_output
from ddi2sdmx.backends.roundtrip import read
from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import InputLimits
from ddi2sdmx.provenance.prov_builder import DDI2SDMX
from ddi2sdmx.registry import ApplyResult, RegistryPlan, apply, plan
from ddi2sdmx.registry.client import FmrRegistry

DATA = Path(__file__).parent / "data"
FEATURES = Path(__file__).parent / "features"

scenarios(str(FEATURES))


@dataclass
class World:
    """What one scenario has done so far."""

    folder: Path
    input: Path | None = None
    config: Path | None = None
    result: Result | None = None
    args: list[str] = field(default_factory=list)
    registry_requests: list[httpx.Request] = field(default_factory=list)
    transport: httpx.MockTransport | None = None
    plan: RegistryPlan | None = None
    applied: ApplyResult | None = None
    error: Ddi2SdmxError | None = None

    @property
    def out(self) -> Path:
        return self.folder / "out.xml"

    @property
    def prov(self) -> Path:
        return self.folder / "out.ttl"

    def ran(self) -> Result:
        assert self.result is not None, "no command has run"
        return self.result

    def message(self) -> StructureMessage:
        return read(self.out.read_bytes())


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(folder=tmp_path)


# -- Given --------------------------------------------------------------------


@given(parsers.parse('the DDI-L file "{name}"'))
def ddi_file(world: World, name: str) -> None:
    world.input = world.folder / name
    shutil.copy(DATA / name, world.input)


@given("the bundled Labour Force Survey file")
def bundled_lfs(world: World, lfs_xml_path: Path) -> None:
    world.input = lfs_xml_path


@given("a path to a file that does not exist")
def missing(world: World) -> None:
    world.input = world.folder / "nothing-here.xml"


@given("a file that is not XML")
def not_xml(world: World) -> None:
    world.input = world.folder / "notes.xml"
    world.input.write_text("these are notes, not XML <<>>", encoding="utf-8")


@given("a DDI-L file with a DOCTYPE")
def with_doctype(world: World) -> None:
    world.input = world.folder / "doctype.xml"
    world.input.write_text(
        '<!DOCTYPE x [<!ENTITY e "boom">]>'
        '<FragmentInstance xmlns="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3">'
        "&e;</FragmentInstance>",
        encoding="utf-8",
    )


@given(parsers.parse('a config file with the key "{key}"'))
def config_with_key(world: World, key: str) -> None:
    world.config = world.folder / "conf.toml"
    physical = (DATA / "ddi33_instance.xml").as_posix()
    world.config.write_text(
        f'physical = "{physical}"\n{key} = ["PROV"]\n', encoding="utf-8"
    )


@given("a registry that holds nothing yet")
def empty_registry(world: World) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        world.registry_requests.append(request)
        return httpx.Response(404, text="not found")

    world.registry_requests.clear()
    world.input = DATA / "series_two_waves.xml"
    world.transport = httpx.MockTransport(answer)


@given(parsers.parse("a DDI-L file with an {size:d} MB label"))
def big_label(world: World, size: int) -> None:
    if sys.platform == "win32":
        pytest.skip("the sandbox needs POSIX resource limits")
    text = (DATA / "series_two_waves.xml").read_text(encoding="utf-8")
    start = text.index(">", text.index("<r:Content")) + 1
    world.input = world.folder / "big_label.xml"
    world.input.write_text(
        text[:start] + "x" * (size * 1_000_000) + text[start:], encoding="utf-8"
    )


# -- When ---------------------------------------------------------------------


@when(parsers.parse('I run "{command}"'))
def run(world: World, command: str) -> None:
    config = world.config or world.folder / "conf.toml"
    # Split before the paths go in: shlex reads a Windows path's
    # backslashes as escapes.
    args = [
        word.format(input=world.input, out=world.out, prov=world.prov, config=config)
        for word in shlex.split(command)
    ]
    world.config = config
    world.args = args
    world.result = CliRunner().invoke(main, args)


@when("I run the same command again into a second file")
def run_again(world: World) -> None:
    second = world.folder / "second.xml"
    args = [str(second) if a == str(world.out) else a for a in world.args]
    world.result = CliRunner().invoke(main, args)


@when(parsers.parse('I plan the conversion of "{name}"'))
def plan_it(world: World, name: str) -> None:
    registry = _registry(world)
    world.plan = plan(registry, **_settings(name))


@when(parsers.parse('I apply the conversion of "{name}" without confirming'))
def apply_unconfirmed(world: World, name: str) -> None:
    registry = _registry(world)
    world.applied = apply(registry, yes=False, create_agency=True, **_settings(name))


@when(
    parsers.parse(
        'I apply the conversion of "{name}" without confirming or credentials'
    )
)
def apply_without_credentials(
    world: World, name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name_ in ("TOKEN", "USER", "PASSWORD"):
        monkeypatch.delenv(f"DDI2SDMX_REGISTRY_{name_}", raising=False)
    registry = _registry(world, signed_in=False)
    try:
        apply(registry, yes=False, create_agency=True, **_settings(name))
    except Ddi2SdmxError as exc:
        world.error = exc


@when(parsers.parse("I convert it in the sandbox with a memory cap of {mb:d} MB"))
def convert_capped(world: World, mb: int) -> None:
    assert world.input is not None
    try:
        convert(world.input, sandbox=True, limits=InputLimits(memory_mb=mb))
    except Ddi2SdmxError as exc:
        world.error = exc


def _registry(world: World, signed_in: bool = True) -> FmrRegistry:
    assert world.transport is not None, "no registry was given"
    return FmrRegistry(
        "https://fmr.example/ws/public/sdmxapi/rest",
        transport=world.transport,
        # A dry run checks there are credentials too.
        token="test-token" if signed_in else None,
    )


def _settings(name: str) -> dict[str, Any]:
    return {
        "physical_path": DATA / name,
        "physical_instance": "pi-2025",
        "dsd_id": "S",
        "dataflow": True,
    }


# -- Then ---------------------------------------------------------------------


@then("the command succeeds")
def succeeds(world: World) -> None:
    result = world.ran()
    assert result.exit_code == 0, result.output


@then(parsers.parse("the command fails with exit code {code:d}"))
def fails(world: World, code: int) -> None:
    assert world.ran().exit_code == code, world.ran().output


@then(parsers.parse('the error mentions "{text}"'))
def mentions(world: World, text: str) -> None:
    assert text in world.ran().output


@then("the SDMX output is valid")
def valid(world: World) -> None:
    msg = world.message()
    validate_output(world.out.read_bytes(), "sdmx-ml-3.0", msg.external())


@then(parsers.parse('the DSD has the dimensions "{names}"'))
def dimensions(world: World, names: str) -> None:
    assert [c.id for c in world.message().dimensions] == names.split(", ")


@then(parsers.parse('the DSD has the attributes "{names}"'))
def attributes(world: World, names: str) -> None:
    assert [c.id for c in world.message().attributes] == names.split(", ")


@then(parsers.parse('the DSD is named "{name}"'))
def dsd_named(world: World, name: str) -> None:
    assert dict(world.message().dsd_names)["en"] == name


def _codelist_names(world: World, codelist: str) -> dict[str, str]:
    msg = world.message()
    cl = next(c for c in msg.codelists if c.id.endswith(codelist))
    return dict(cl.names)


@then(parsers.parse('the codelist "{codelist}" is named "{name}" in English'))
def codelist_english(world: World, codelist: str, name: str) -> None:
    assert _codelist_names(world, codelist)["en"] == name


@then(parsers.parse('the codelist "{codelist}" has a French name'))
def codelist_french(world: World, codelist: str) -> None:
    assert _codelist_names(world, codelist).get("fr")


@then("no name taken from the DDI file is in French")
def no_french_from_ddi(world: World) -> None:
    msg = world.message()
    texts = [dict(cl.names) for cl in msg.codelists]
    texts += [dict(code.names) for cl in msg.codelists for code in cl.codes]
    own = {"OBS_VALUE", "TIME_PERIOD"}
    texts += [dict(c.names) for c in msg.concepts if c.id not in own]
    assert texts
    assert all("fr" not in names for names in texts)


@then("the names ddi2sdmx gives its own artefacts are in both languages")
def own_names_bilingual(world: World) -> None:
    names = dict(world.message().scheme_names)
    assert names.keys() >= {"en", "fr"}


@then(parsers.parse("the output is {kind}"))
def output_kind(world: World, kind: str) -> None:
    data = world.out.read_bytes()
    if kind == "SDMX-JSON 2.0":
        assert json.loads(data)["meta"]["schema"].startswith("https://")
        return
    version = {"SDMX-ML 3.0": "v3_0", "SDMX-ML 2.1": "v2_1"}[kind]
    root = etree.fromstring(data)
    assert f"/schemas/{version}/" in str(root.nsmap.values())


@then("both files are identical")
def identical(world: World) -> None:
    assert world.ran().exit_code == 0, world.ran().output
    assert world.out.read_bytes() == (world.folder / "second.xml").read_bytes()


@then("every SDMX code in the provenance is derived from a DDI item")
def codes_traced(world: World) -> None:
    graph = Graph().parse(world.prov, format="turtle")
    codes = [
        s for s, kind in graph.subject_objects(DDI2SDMX.sdmxType) if str(kind) == "Code"
    ]
    assert codes
    for code in codes:
        sources = list(graph.objects(code, PROV.wasDerivedFrom))
        assert sources, code
        assert all((s, RDF.type, PROV.Entity) in graph for s in sources)
        assert all(isinstance(s, URIRef) for s in sources)


@then(parsers.parse('the provenance names the file "{name}"'))
def names_file(world: World, name: str) -> None:
    assert name in world.prov.read_text(encoding="utf-8")


@then("the plan says the structure is new")
def plan_new(world: World) -> None:
    assert world.plan is not None
    assert world.plan.level == "new"
    assert world.plan.remote_version is None


@then(parsers.parse('the proposed version is "{version}"'))
def proposed(world: World, version: str) -> None:
    assert world.plan is not None
    assert world.plan.proposed_version == version


@then("nothing was sent to the registry")
def nothing_sent(world: World) -> None:
    assert world.applied is not None
    assert world.applied.result is None
    assert not [r for r in world.registry_requests if r.method == "POST"]


@then(parsers.parse('it says it would first add the agency "{agency}"'))
def would_add_agency(world: World, agency: str) -> None:
    assert world.applied is not None
    assert world.applied.agencies == [agency]


@then(parsers.parse('it stops before sending, saying "{text}"'))
def stops_before_sending(world: World, text: str) -> None:
    assert world.error is not None
    assert text in world.error.message
    assert not [r for r in world.registry_requests if r.method == "POST"]


@then("the conversion fails and names the memory limit")
def memory_limit(world: World) -> None:
    assert world.error is not None
    assert "memory limit" in world.error.message or sys.platform != "linux"
