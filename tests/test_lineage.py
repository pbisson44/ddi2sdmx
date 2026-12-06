"""Merkle lineage, the SPARQL provenance store and Sigstore signing."""

from __future__ import annotations

import json
import re
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from click.testing import CliRunner
from rdflib import Graph, Literal
from rdflib.namespace import RDF

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.lineage import build_lineage, check_inputs, node_id
from ddi2sdmx.provenance.prov_builder import DDI2SDMX, PROV
from ddi2sdmx.store import Store
from tests.helpers import found

DATA = Path(__file__).parent / "data"
WHEN = datetime(2026, 10, 30, 9, 0, tzinfo=UTC)


def _convert(path: Path, **kwargs: Any) -> Any:  # noqa: ANN401
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return convert(path, prepared=WHEN, **kwargs)


# -- lineage --------------------------------------------------------------------


def _lineage(path: Path, settings: dict[str, Any] | None = None) -> Any:  # noqa: ANN401
    result = _convert(path)
    return build_lineage(
        [path], settings or {"lang": "en"}, result.structure, result.sdmx_bytes, "x"
    )


def test_lineage_is_a_merkle_dag(tmp_path: Path) -> None:
    source = tmp_path / "in.xml"
    source.write_bytes((DATA / "ddi33_instance.xml").read_bytes())
    lineage = _lineage(source)
    assert lineage == _lineage(source)  # same inputs, same root
    for name, node in lineage.nodes.items():
        assert node_id(node) == name
        assert all(parent in lineage.nodes for parent in node["parents"])
    kinds = [node["kind"] for _, node in lineage.walk()]
    assert kinds[0] == "output"
    assert kinds[1] == "message"
    assert {"artefact", "settings", "input"} <= set(kinds)
    assert len(kinds) == len(lineage.nodes)

    assert _lineage(source, {"lang": "fr"}).root != lineage.root
    source.write_bytes(source.read_bytes() + b"\n")
    assert _lineage(source).root != lineage.root


def test_store_keeps_and_walks_lineage(tmp_path: Path) -> None:
    source = tmp_path / "in.xml"
    source.write_bytes((DATA / "ddi32_instance.xml").read_bytes())
    lineage = _lineage(source)
    with Store() as store:
        assert store.put_lineage(lineage) == lineage.root
        walked = store.lineage(lineage.root)
        assert walked == lineage.walk()
        assert store.verify() == []
        assert check_inputs(walked, [source]) == {"in.xml": "matches"}
        other = tmp_path / "other.xml"
        other.write_text("<a/>", encoding="utf-8")
        source.write_text("<changed/>", encoding="utf-8")
        assert check_inputs(walked, [source, other]) == {
            "in.xml": "changed",
            "other.xml": "not an input",
        }
        with pytest.raises(Ddi2SdmxError, match="No object"):
            store.lineage("0" * 64)
        message = store.put_message(_convert(DATA / "ddi32_instance.xml").structure)
        with pytest.raises(Ddi2SdmxError, match="not a lineage node"):
            store.lineage(message)


def test_provenance_names_the_lineage_root(tmp_path: Path) -> None:
    result = _convert(DATA / "ddi33_instance.xml", output_prov=tmp_path / "p.ttl")
    graph = result.prov_graph
    roots = list(graph.objects(None, DDI2SDMX.lineageRoot))
    assert len(roots) == 1
    assert len(str(roots[0])) == 64
    again = _convert(DATA / "ddi33_instance.xml", output_prov=tmp_path / "q.ttl")
    assert list(again.prov_graph.objects(None, DDI2SDMX.lineageRoot)) == roots
    other = _convert(
        DATA / "ddi33_instance.xml", output_prov=tmp_path / "r.ttl", canonical=True
    )
    assert list(other.prov_graph.objects(None, DDI2SDMX.lineageRoot)) != roots


def test_cli_store_record_and_lineage(tmp_path: Path) -> None:
    source = tmp_path / "in.xml"
    source.write_bytes((DATA / "ddi33_instance.xml").read_bytes())
    config = tmp_path / "c.toml"
    config.write_text(
        'physical = "in.xml"\nagency = "CA_X"\nprepared = 2026-10-30T09:00:00Z\n',
        encoding="utf-8",
    )
    db = str(tmp_path / "s.db")
    run = CliRunner().invoke(
        main,
        [
            "store",
            "record",
            "--db",
            db,
            "--config",
            str(config),
            "--subject",
            "CA_X:T",
            "--valid-from",
            "2026-01-01",
        ],
    )
    assert run.exit_code == 0, run.output
    root = next(
        line.split()[1]
        for line in run.output.splitlines()
        if line.startswith("lineage")
    )
    with Store(db) as store:
        nodes = dict(store.lineage(root))
    settings = next(
        n["content"]["settings"] for n in nodes.values() if n["kind"] == "settings"
    )
    # The settings the provenance records: file names, not this machine's paths.
    assert settings["physical"] == "in.xml"
    assert settings["agency"] == "CA_X"
    assert "limits" not in settings
    # The same root as the provenance of the same conversion.
    from ddi2sdmx.config import load_config

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        traced = convert(**{**load_config(config), "output_prov": tmp_path / "p.ttl"})
    assert traced.prov_graph is not None
    assert [str(r) for r in traced.prov_graph.objects(None, DDI2SDMX.lineageRoot)] == [
        root
    ]
    shown = CliRunner().invoke(
        main, ["store", "lineage", "--db", db, root, "--check", str(source)]
    )
    assert shown.exit_code == 0, shown.output
    assert "output" in shown.output
    assert "matches       in.xml" in shown.output
    # Each line names its file or artefact first, before any cut.
    assert re.search(r'input     \{"name": "in\.xml", "blake3": "', shown.output)
    short = CliRunner().invoke(main, ["store", "lineage", "--db", db, root[:16]])
    assert short.output.splitlines()[0] == shown.output.splitlines()[0]
    source.write_bytes(source.read_bytes() + b" ")
    changed = CliRunner().invoke(
        main, ["store", "lineage", "--db", db, root, "--check", str(source)]
    )
    assert changed.exit_code == 1
    assert "changed" in changed.output
    missing = CliRunner().invoke(main, ["store", "lineage", "--db", db, "f" * 64])
    assert missing.exit_code == 1


def test_lineage_holds_the_rules_reuse_and_data_files(tmp_path: Path) -> None:
    """The mapping, reuse and key files are inputs, and named in the settings;
    a run without them keeps the settings it always had."""
    source = tmp_path / "in.xml"
    source.write_bytes((DATA / "ddi33_instance.xml").read_bytes())
    plain = _convert(source)
    assert plain.inputs == (source,)
    assert not {"mapping", "reuse_from", "key_from"} & set(plain.settings)

    rules = tmp_path / "rules.toml"
    rules.write_text(
        '[[rule]]\nwhen.name = "PROV"\nrole = "dimension"\n', encoding="utf-8"
    )
    data = tmp_path / "data.csv"
    data.write_text("PROV,GENHLTH\n10,1\n11,1\n", encoding="utf-8")
    ruled = _convert(source, mapping=rules)
    keyed = _convert(source, key_from=data)
    assert ruled.inputs == (source, rules)
    assert ruled.settings["mapping"] == "rules.toml"
    assert keyed.inputs == (source, data)
    assert keyed.settings["key_from"] == "data.csv"

    lineage = ruled.lineage()
    assert lineage.root != plain.lineage().root
    assert check_inputs(lineage.walk(), [rules]) == {"rules.toml": "matches"}
    rules.write_text(rules.read_text(encoding="utf-8") + "# edited\n", encoding="utf-8")
    assert check_inputs(lineage.walk(), [rules]) == {"rules.toml": "changed"}


def test_same_named_inputs_are_both_checked(
    tmp_path: Path, lfs_xml_path: Path, irl_xml_path: Path
) -> None:
    """Two inputs called LFS.xml: a file matching either one matches."""
    questionnaire = tmp_path / "q" / "LFS.xml"
    questionnaire.parent.mkdir()
    questionnaire.write_bytes(irl_xml_path.read_bytes())
    lineage = convert(lfs_xml_path, questionnaire_path=questionnaire).lineage()
    walked = lineage.walk()
    assert check_inputs(walked, [lfs_xml_path]) == {"LFS.xml": "matches"}
    assert check_inputs(walked, [questionnaire]) == {"LFS.xml": "matches"}
    questionnaire.write_bytes(questionnaire.read_bytes() + b"\n")
    assert check_inputs(walked, [questionnaire]) == {"LFS.xml": "changed"}


def test_a_result_without_a_structure_has_no_lineage() -> None:
    from ddi2sdmx import ConversionResult

    result = _convert(DATA / "ddi33_instance.xml")
    with pytest.raises(Ddi2SdmxError, match="no structure"):
        ConversionResult(result.sdmx_bytes, None, result.stats).lineage()


# -- SPARQL store ---------------------------------------------------------------


@pytest.fixture
def prov_files(tmp_path: Path) -> list[Path]:
    paths = []
    for name, suffix in (("ddi33_instance", ".ttl"), ("ddi32_instance", ".jsonld")):
        out = tmp_path / f"{name}{suffix}"
        _convert(DATA / f"{name}.xml", output_prov=out)
        paths.append(out)
    return paths


def test_prov_store_queries_every_graph(prov_files: list[Path]) -> None:
    from ddi2sdmx.provenance.sparql import ProvStore

    with ProvStore() as store:
        names = [store.load(p) for p in prov_files]
        assert store.graphs() == sorted(names)
        size = len(store)
        store.load(prov_files[0])  # loading again replaces, not doubles
        assert len(store) == size
        rows = store.query(
            "SELECT ?root WHERE { ?a ddi2sdmx:lineageRoot ?root } ORDER BY ?root"
        )
        assert isinstance(rows, list)
        assert len(rows) == 2
        assert store.query("ASK { ?s prov:wasDerivedFrom ?o }") is True
        assert store.query("ASK { ?s <urn:nothing> ?o }") is False


def test_prov_store_reads_json_ld_without_warnings(prov_files: list[Path]) -> None:
    """rdflib warns when JSON-LD is read into a plain Graph."""
    from ddi2sdmx.provenance.sparql import ProvStore

    with ProvStore() as store, warnings.catch_warnings():
        warnings.simplefilter("error")
        store.load(prov_files[1])
        assert store.query("ASK { ?s prov:wasDerivedFrom ?o }") is True


def test_prov_store_adds_a_graph_in_place_of_one_of_the_same_name() -> None:
    from ddi2sdmx.provenance.sparql import ProvStore

    graph = Graph()
    graph.add((RDF.type, RDF.type, Literal("one")))
    with ProvStore() as store:
        store.add(graph, "urn:g")
        store.add(graph, "urn:g")
        assert store.graphs() == ["urn:g"]
        assert len(store) == 1


@pytest.mark.rocksdb
def test_prov_store_on_disk_keeps_its_graphs(
    prov_files: list[Path], tmp_path: Path
) -> None:
    from ddi2sdmx.provenance.sparql import ProvStore

    with ProvStore(tmp_path / "db") as store:
        names = [store.load(p) for p in prov_files]
        size = len(store)
    with ProvStore(tmp_path / "db") as store:
        assert store.graphs() == sorted(names)
        assert len(store) == size


def test_prov_store_trace(prov_files: list[Path]) -> None:
    from ddi2sdmx.provenance.sparql import ProvStore

    with ProvStore() as store:
        store.load(prov_files[0])
        graph = Graph().parse(prov_files[0])
        code = next(
            str(s)
            for s, o in graph.subject_objects(DDI2SDMX.sdmxType)
            if o == Literal("Code")
        )
        rows = store.trace(code)
        assert len(rows) == 1
        row = rows[0]
        assert row["kind"] == "Code"
        assert row["file"] == "ddi33_instance.xml"
        assert row["line"]
        assert row["start"]
        assert row["end"]
        assert int(found(row["start"])) < int(found(row["end"]))
        assert store.trace("urn:nothing") == []


def test_prov_store_refusals(prov_files: list[Path], tmp_path: Path) -> None:
    from ddi2sdmx.provenance.sparql import ProvStore

    with ProvStore() as store:
        with pytest.raises(Ddi2SdmxError, match="SERVICE"):
            store.query("SELECT * WHERE { service <http://x/> { ?s ?p ?o } }")
        with pytest.raises(Ddi2SdmxError, match="Only SELECT and ASK"):
            store.query("CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }")
        with pytest.raises(Ddi2SdmxError, match="valid SPARQL"):
            store.query("SELECT WHERE")
        with pytest.raises(Ddi2SdmxError, match="File not found"):
            store.load(tmp_path / "none.ttl")
        bad = tmp_path / "bad.ttl"
        bad.write_text("this is not turtle", encoding="utf-8")
        with pytest.raises(Ddi2SdmxError, match="Could not read"):
            store.load(bad)


def test_prov_store_needs_pyoxigraph(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    from ddi2sdmx.provenance.sparql import ProvStore

    monkeypatch.setitem(sys.modules, "pyoxigraph", None)
    with pytest.raises(Ddi2SdmxError, match=r"ddi2sdmx\[sparql\]"):
        ProvStore()


@pytest.mark.rocksdb
def test_cli_prov(prov_files: list[Path], tmp_path: Path) -> None:
    db = str(tmp_path / "db")
    runner = CliRunner()
    assert (
        runner.invoke(
            main, ["prov", "load", "--db", db, *map(str, prov_files)]
        ).exit_code
        == 0
    )
    rows = runner.invoke(
        main,
        ["prov", "query", "--db", db, "SELECT ?r WHERE { ?a ddi2sdmx:lineageRoot ?r }"],
    )
    assert rows.exit_code == 0
    assert len(rows.output.split()) == 2
    as_json = runner.invoke(
        main, ["prov", "query", "--db", db, "--json", "ASK { ?s ?p ?o }"]
    )
    assert json.loads(as_json.output) is True
    assert (
        runner.invoke(main, ["prov", "query", "--db", db, "ASK { ?s ?p ?o }"]).output
        == "yes\n"
    )
    refused = runner.invoke(main, ["prov", "query", "--db", db, "SELECT WHERE"])
    assert refused.exit_code == 1
    graph = Graph().parse(prov_files[0])
    code = next(
        str(s)
        for s, o in graph.subject_objects(DDI2SDMX.sdmxType)
        if o == Literal("Code")
    )
    traced = runner.invoke(main, ["prov", "trace", "--db", db, code])
    assert traced.exit_code == 0
    assert "bytes" in traced.output
    assert runner.invoke(main, ["prov", "trace", "--db", db, "urn:x"]).exit_code == 1
    bad = runner.invoke(main, ["prov", "load", "--db", db, str(tmp_path / "none.ttl")])
    assert bad.exit_code == 1


def test_trace_reaches_the_dsd_concepts_and_dataflow(tmp_path: Path) -> None:
    """The DSD and the concept scheme come from the file, a Dataflow from
    its DSD: trace says so instead of finding nothing."""
    out = tmp_path / "wave.ttl"
    _convert(
        DATA / "series_two_waves.xml",
        output_prov=out,
        physical_instance="pi-2025",
        dataflow=True,
    )
    db = str(tmp_path / "db")
    runner = CliRunner()
    assert runner.invoke(main, ["prov", "load", "--db", db, str(out)]).exit_code == 0
    graph = Graph().parse(out)
    urn = {
        str(o): str(s)
        for s, o in graph.subject_objects(DDI2SDMX.sdmxType)
        if str(o) in ("DataStructure", "ConceptScheme", "Dataflow")
    }
    for kind in ("DataStructure", "ConceptScheme"):
        traced = runner.invoke(main, ["prov", "trace", "--db", db, urn[kind]])
        assert traced.exit_code == 0, traced.output
        assert traced.output == "File series_two_waves.xml  in file:///wave.ttl\n"
    traced = runner.invoke(main, ["prov", "trace", "--db", db, urn["Dataflow"]])
    assert traced.output == (
        f"DataStructure {urn['DataStructure']}  in file:///wave.ttl\n"
    )


def test_coarse_entities_come_from_the_file_read(tmp_path: Path) -> None:
    """Variables and codelists derive from the file they were read from, not
    the questionnaire, and only the codelists written are listed."""
    out = tmp_path / "wave.ttl"
    _convert(
        DATA / "series_two_waves.xml",
        output_prov=out,
        physical_instance="pi-2024",
        questionnaire_path=DATA / "ddi33_instance.xml",
    )
    graph = Graph().parse(out)
    derived = {
        str(s): {str(o) for o in graph.objects(s, PROV.wasDerivedFrom)}
        for s in graph.subjects(RDF.type, PROV.Entity)
        if "#variable_" in str(s) or "#codelist_" in str(s)
    }
    assert derived
    assert all(
        sources == {"https://ddi2sdmx.example.org/prov#source_series_two_waves"}
        for sources in derived.values()
    )
    written = {
        str(s).rsplit("_", 1)[-1]
        for s in graph.subjects(DDI2SDMX.sdmxType, Literal("Codelist"))
    }
    coarse = {k.split("#codelist_")[1] for k in derived if "#codelist_" in k}
    assert len(coarse) == len(written)


def test_cli_prov_trace_needs_pyoxigraph(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sys

    monkeypatch.setitem(sys.modules, "pyoxigraph", None)
    run = CliRunner().invoke(main, ["prov", "trace", "--db", str(tmp_path), "urn:x"])
    assert run.exit_code == 1
    assert "sparql" in run.output


# -- signing ----------------------------------------------------------------------


class _FakeBundle:
    def __init__(self, data: bytes) -> None:
        self.data = data

    def to_json(self) -> str:
        return json.dumps({"signed": self.data.decode()})

    @classmethod
    def from_json(cls, raw: bytes) -> _FakeBundle:
        return cls(json.loads(raw)["signed"].encode())


@pytest.fixture
def fake_sigstore(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Replace Sigstore's network-facing pieces; record what they saw."""
    import sigstore.models
    import sigstore.oidc
    import sigstore.sign
    import sigstore.verify
    import sigstore.verify.policy
    from sigstore.errors import VerificationError

    seen: dict[str, Any] = {}

    class Signer:
        def sign_artifact(self, data: bytes) -> _FakeBundle:
            return _FakeBundle(data)

    class Context:
        @contextmanager
        def signer(self, token: Any) -> Iterator[Signer]:  # noqa: ANN401
            seen["token"] = token
            yield Signer()

    class Verifier:
        def verify_artifact(
            self,
            data: bytes,
            bundle: _FakeBundle,
            policy: Any,  # noqa: ANN401
        ) -> None:
            seen["policy"] = policy
            if bundle.data != data:
                raise VerificationError("Bundle message digest mismatch")

    def trust(which: str) -> Any:  # noqa: ANN401
        return lambda: seen.setdefault("trust", which)

    monkeypatch.setattr(sigstore.models.ClientTrustConfig, "production", trust("prod"))
    monkeypatch.setattr(sigstore.models.ClientTrustConfig, "staging", trust("staging"))
    monkeypatch.setattr(
        sigstore.sign.SigningContext, "from_trust_config", lambda t: Context()
    )
    monkeypatch.setattr(
        sigstore.oidc, "IdentityToken", lambda raw: SimpleNamespace(raw=raw)
    )
    monkeypatch.setattr(sigstore.oidc, "detect_credential", lambda: None)
    monkeypatch.setattr(sigstore.verify.Verifier, "production", lambda: Verifier())
    monkeypatch.setattr(sigstore.verify.Verifier, "staging", lambda: Verifier())
    monkeypatch.setattr(sigstore.models, "Bundle", _FakeBundle)
    monkeypatch.setattr(
        sigstore.verify.policy,
        "Identity",
        lambda identity, issuer: SimpleNamespace(identity=identity, issuer=issuer),
    )
    return seen


def test_sign_and_verify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_sigstore: dict[str, Any]
) -> None:
    from ddi2sdmx.signing import bundle_path, sign_file, verify_file

    out = tmp_path / "dsd.xml"
    out.write_bytes(b"<x/>")
    with pytest.raises(Ddi2SdmxError, match="No identity"):
        sign_file(out)
    monkeypatch.setenv("DDI2SDMX_SIGSTORE_TOKEN", "tok")
    bundle = sign_file(out, staging=True)
    assert bundle == bundle_path(out) == tmp_path / "dsd.xml.sigstore.json"
    assert fake_sigstore["token"].raw == "tok"
    assert fake_sigstore["trust"] == "staging"
    verify_file(out, "me@example.org", "https://issuer")
    assert fake_sigstore["policy"].identity == "me@example.org"
    out.write_bytes(b"<y/>")
    with pytest.raises(Ddi2SdmxError, match="does not hold"):
        verify_file(out, "me@example.org", "https://issuer", bundle=bundle)
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        sign_file(tmp_path / "none.xml")
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        verify_file(tmp_path / "none.xml", "a", "b")


def test_signing_errors_are_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_sigstore: dict[str, Any]
) -> None:
    import sigstore.sign

    from ddi2sdmx.signing import sign_file

    def broken(_: Any) -> Any:  # noqa: ANN401
        raise OSError("no network")

    monkeypatch.setattr(sigstore.sign.SigningContext, "from_trust_config", broken)
    monkeypatch.setenv("DDI2SDMX_SIGSTORE_TOKEN", "tok")
    out = tmp_path / "f.xml"
    out.write_text("<x/>", encoding="utf-8")
    with pytest.raises(
        Ddi2SdmxError, match=re.escape("Signing f.xml failed: no network")
    ):
        sign_file(out)


def test_signing_and_checking_say_what_went_wrong(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_sigstore: dict[str, Any]
) -> None:
    """No token in CI, no trust root offline, a file that is not a bundle:
    each says so; only a real mismatch says the signature does not hold."""
    import sigstore.oidc
    import sigstore.verify
    from sigstore.errors import TUFError
    from sigstore.oidc import IdentityError

    from ddi2sdmx.signing import sign_file, verify_file

    def no_token() -> None:
        raise IdentityError("GitHub: missing or insufficient OIDC token permissions")

    monkeypatch.setattr(sigstore.oidc, "detect_credential", no_token)
    out = tmp_path / "dsd.xml"
    out.write_bytes(b"<x/>")
    with pytest.raises(Ddi2SdmxError, match=r"No identity to sign with \(GitHub"):
        sign_file(out)

    bundle = tmp_path / "dsd.xml.sigstore.json"
    bundle.write_text("not json", encoding="utf-8")
    with pytest.raises(Ddi2SdmxError, match="is not a Sigstore bundle"):
        verify_file(out, "a", "b")

    def offline() -> None:
        raise TUFError("Failed to refresh TUF metadata")

    monkeypatch.setattr(sigstore.verify.Verifier, "production", offline)
    with pytest.raises(Ddi2SdmxError, match=r"Could not check dsd\.xml") as caught:
        verify_file(out, "a", "b")
    assert "does not hold" not in caught.value.message


def test_cli_sign_checks_every_file_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_sigstore: dict[str, Any]
) -> None:
    """One missing file: nothing is signed, since signatures are public."""
    monkeypatch.setenv("DDI2SDMX_SIGSTORE_TOKEN", "tok")
    out = tmp_path / "dsd.xml"
    out.write_bytes(b"<x/>")
    run = CliRunner().invoke(main, ["sign", str(out), str(tmp_path / "none.xml")])
    assert run.exit_code == 1
    assert "File not found" in run.output
    assert "token" not in fake_sigstore
    assert not (tmp_path / "dsd.xml.sigstore.json").exists()


def test_cli_sign_and_verify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_sigstore: dict[str, Any]
) -> None:
    out = tmp_path / "dsd.xml"
    out.write_bytes(b"<x/>")
    runner = CliRunner()
    assert runner.invoke(main, ["sign", str(out)]).exit_code == 1
    monkeypatch.setenv("DDI2SDMX_SIGSTORE_TOKEN", "tok")
    signed = runner.invoke(main, ["sign", str(out)])
    assert signed.exit_code == 0
    assert "sigstore.json" in signed.output
    args = ["verify-signature", str(out), "--identity", "a", "--issuer", "b"]
    assert runner.invoke(main, args).exit_code == 0
    out.write_bytes(b"<changed/>")
    assert runner.invoke(main, args).exit_code == 1


def test_signing_needs_sigstore(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import sys

    from ddi2sdmx.signing import sign_file

    monkeypatch.setitem(sys.modules, "sigstore", None)
    with pytest.raises(Ddi2SdmxError, match=r"ddi2sdmx\[sign\]"):
        sign_file(tmp_path / "x")


def test_walk_visits_every_node_of_a_diamond() -> None:
    """A node reached twice is skipped, not the end of the walk."""
    from ddi2sdmx.lineage import walk

    nodes = {
        "root": {"parents": ["a", "b"]},
        "a": {"parents": ["c"]},
        "b": {"parents": ["a", "d"]},
        "c": {"parents": []},
        "d": {"parents": []},
    }
    assert [name for name, _ in walk("root", nodes.__getitem__)] == [
        "root",
        "a",
        "b",
        "c",
        "d",
    ]
