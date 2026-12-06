"""Tests for ddi2sdmx.provenance.prov_builder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from rdflib.namespace import RDF

from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.variable import parse_codelists, parse_variables
from ddi2sdmx.provenance.prov_builder import PROV, build_provenance


def test_graph_has_triples(lfs_xml_path: Path) -> None:
    """build_provenance must return a graph with more than 0 triples."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    codelists = parse_codelists(lfs_xml_path, ns)
    g = build_provenance(
        variables=variables,
        codelists=codelists,
        source_paths=[lfs_xml_path],
    )
    assert len(g) > 0


def test_graph_has_was_generated_by(lfs_xml_path: Path) -> None:
    """The provenance graph must contain prov:wasGeneratedBy triples."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    codelists = parse_codelists(lfs_xml_path, ns)
    g = build_provenance(
        variables=variables,
        codelists=codelists,
        source_paths=[lfs_xml_path],
    )
    triples = list(g.triples((None, PROV.wasGeneratedBy, None)))
    assert len(triples) > 0


def test_graph_has_entity_for_each_variable(lfs_xml_path: Path) -> None:
    """Each variable must have a prov:Entity node in the graph."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    codelists = parse_codelists(lfs_xml_path, ns)
    g = build_provenance(
        variables=variables,
        codelists=codelists,
        source_paths=[lfs_xml_path],
    )
    entities = list(g.triples((None, RDF.type, PROV.Entity)))
    # At minimum: source file + output + all variables + all codelists
    assert len(entities) >= len(variables)


def test_graph_serialises_to_turtle(lfs_xml_path: Path) -> None:
    """The provenance graph must serialise to Turtle without error."""
    ns = build_ns(detect_ddi_version(lfs_xml_path))
    variables = parse_variables(lfs_xml_path, ns)
    codelists = parse_codelists(lfs_xml_path, ns)
    g = build_provenance(
        variables=variables,
        codelists=codelists,
        source_paths=[lfs_xml_path],
    )
    turtle = g.serialize(format="turtle")
    assert "prov" in turtle.lower()


def test_sources_are_named_and_hashed_not_located(lfs_xml_path: Path) -> None:
    """Sources record a file name and checksum, never an absolute path."""
    import hashlib

    from rdflib import Literal

    from ddi2sdmx.model import Variable

    g = build_provenance(
        variables=[Variable(id="a b/c", name="X", label="X")],
        codelists=[],
        agency_id="ie.cso dept",
        source_paths=[lfs_xml_path],
    )
    values = {str(o) for o in g.objects(None, PROV.value)}
    assert lfs_xml_path.name in values
    assert not any(str(lfs_xml_path.parent) in v for v in values)
    digest = hashlib.sha256(lfs_xml_path.read_bytes()).hexdigest()
    assert Literal(digest) in set(g.objects())
    subjects = {str(s) for s in g.subjects()}
    assert any(s.endswith("variable_a%20b%2Fc") for s in subjects)
    assert any(s.endswith("agent_ie.cso%20dept") for s in subjects)


# -- recorded output ------------------------------------------------------------
#
# The provenance for one fixture, recorded byte for byte: IRIs, prefixes, the
# timestamp, labels, the settings JSON and the JSON-LD layout are all part of
# what users read and query. After a deliberate change, rewrite the files with
#   DDI2SDMX_UPDATE_GOLDEN=1 uv run pytest tests/test_prov_builder.py
# and review the diff.

GOLDEN = Path(__file__).parent / "data" / "golden"


def _recorded_prov(tmp_path: Path, suffix: str) -> str:
    """Turtle in English; JSON-LD in French first, with a Dataflow."""
    import shutil
    import warnings
    from datetime import UTC, datetime

    from ddi2sdmx import __version__, convert

    source = tmp_path / "ddi33_instance.xml"
    shutil.copy(Path(__file__).parent / "data" / "ddi33_instance.xml", source)
    out = tmp_path / f"prov{suffix}"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        options: dict[str, Any] = {}
        if suffix.lower() != ".ttl":
            options = {"lang": ["fr", "en"], "dataflow": True}
        convert(
            source,
            prepared=datetime(2026, 1, 1, tzinfo=UTC),
            output_prov=out,
            **options,
        )
    text = out.read_text(encoding="utf-8")
    # The tool version changes with every release; the rest must not.
    return text.replace(f'"ddi2sdmx {__version__}"', '"ddi2sdmx {version}"').replace(
        f'"{__version__}"', '"{version}"'
    )


@pytest.mark.parametrize("suffix", [".ttl", ".jsonld"])
def test_provenance_matches_the_recorded_file(tmp_path: Path, suffix: str) -> None:
    import os

    text = _recorded_prov(tmp_path, suffix)
    golden = GOLDEN / f"ddi33_instance.prov{suffix}"
    if os.environ.get("DDI2SDMX_UPDATE_GOLDEN"):
        golden.write_text(text, encoding="utf-8")
    assert text == golden.read_text(encoding="utf-8")


@pytest.mark.parametrize("suffix", [".json", ".JSONLD"])
def test_json_suffixes_give_json_ld(tmp_path: Path, suffix: str) -> None:
    text = _recorded_prov(tmp_path, suffix)
    assert text == (GOLDEN / "ddi33_instance.prov.jsonld").read_text(encoding="utf-8")


def test_default_agency() -> None:
    """Without an agency, the agent is named AGENCY."""
    g = build_provenance(variables=[], codelists=[])
    assert any(str(s).endswith("agent_AGENCY") for s in g.subjects())


def test_sources_with_the_same_stem_stay_apart() -> None:
    """Same-named inputs get distinct entities: _2, _3, never a clash."""
    paths = [Path("a/LFS.xml"), Path("b/LFS.xml"), Path("LFS_2.xml"), Path("c/LFS.ttl")]
    graph = build_provenance([], [], source_paths=paths)
    names = sorted(
        str(s).rsplit("#", 1)[1]
        for s in graph.subjects(RDF.type, PROV.Entity)
        if "#source_" in str(s)
    )
    assert names == ["source_LFS", "source_LFS_2", "source_LFS_2_2", "source_LFS_3"]
