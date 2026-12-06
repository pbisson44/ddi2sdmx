"""The search catalog: full text, accents, typos, EN/FR, vectors, learning, graph."""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx.cli import main
from ddi2sdmx.search.engine import FEATURES, Catalog, HashingEmbedder, fold, words

ROOT = Path(__file__).parents[1]
FILES = [
    ROOT / "tests/data/series_two_waves.xml",
    ROOT / "tests/data/ddi33_instance.xml",
    ROOT / "src/ddi2sdmx/examples/lfs/LFS.xml",
    ROOT / "tests/data/ddi_codebook25.xml",
]


@pytest.fixture
def catalog() -> Iterator[Catalog]:
    with Catalog() as cat:
        for path in FILES:
            cat.add_file(path)
        yield cat


def _names(hits: list) -> list[str]:  # type: ignore[type-arg]
    return [h.name.upper() for h in hits]


def test_folding() -> None:
    """Accents and case fold; words are letters and digits."""
    assert fold("Région Économique") == "region economique"
    assert words("Région, d'âge 15-24!") == ["region", "d", "age", "15", "24"]


def test_accents_typos_and_kinds(catalog: Catalog) -> None:
    """régions finds REGION; employmnet finds employment; kinds filter."""
    assert "REGION" in _names(catalog.search("régions")[:3])
    hits = catalog.search("employmnet status", kinds=["variable"])
    assert hits
    assert hits[0].label == "Employment Status"
    assert {h.kind for h in catalog.search("sex", kinds=["code", "codelist"])} <= {
        "code",
        "codelist",
    }
    assert catalog.expand("employmnet")["employmnet"][0] == "employment"
    assert catalog.search("the of and") == []
    assert len(catalog.search("sex", limit=2)) == 2


def test_french_finds_english_only_labels(catalog: Catalog) -> None:
    """Translations are learned from items labelled in both languages."""
    assert "sexe" in catalog.expand("sex")["sex"]
    assert "SEX" in _names(catalog.search("sexe", kinds=["variable"])[:3])
    assert "INCOME" in _names(catalog.search("revenu"))


def test_reindexing_replaces(catalog: Catalog) -> None:
    """Adding the same file again does not duplicate its items."""
    before = len(catalog.search("sex", limit=100))
    catalog.add_file(FILES[0])
    assert len(catalog.search("sex", limit=100)) == before


def _keys(cat: Catalog, file: str) -> list[str]:
    hits = cat.search("sex region income", limit=100)
    return [h.key for h in hits if h.key.startswith(f"{file}:")]


def test_same_name_from_another_folder_warns(tmp_path: Path) -> None:
    """A same-named file from another folder replaces the first, saying so.

    Choices recorded on the replaced file go; choices survive re-indexing
    the same file.
    """
    first = tmp_path / "a" / "survey.xml"
    other = tmp_path / "b" / "survey.xml"
    for path, source in ((first, FILES[0]), (other, FILES[1])):
        path.parent.mkdir()
        path.write_bytes(source.read_bytes())
    with Catalog(tmp_path / "index.db") as cat:
        cat.add_file(first)
        key = _keys(cat, "survey.xml")[0]
        cat.record_choice("sex region income", key)
        cat.add_file(first)  # the same file again: no warning, choice kept
        assert cat.train() > 0
        with pytest.warns(UserWarning, match=r"survey\.xml from .*b replaces"):
            cat.add_file(other)
        assert cat.train() == 0


def test_forgetting_a_file_leaves_similar_names_alone(tmp_path: Path) -> None:
    """``a_b`` is not a pattern: re-indexing it keeps ``axb``'s links."""
    a_b, axb = tmp_path / "a_b", tmp_path / "axb"
    a_b.write_bytes(FILES[0].read_bytes())
    axb.write_bytes(FILES[0].read_bytes())
    with Catalog() as cat:
        cat.add_file(axb)
        cat.add_file(a_b)
        key = _keys(cat, "axb")[0]
        before = cat.neighbours(key)
        assert before
        cat.add_file(a_b)
        assert cat.neighbours(key) == before


def test_vectors(tmp_path: Path) -> None:
    """Hashing vectors are normalised and deterministic; they feed the
    ranking only when the index was built with the same embedder."""
    emb = HashingEmbedder()
    a, b = emb.embed(["employment", "employment"])
    assert a == b
    assert math.isclose(sum(x * x for x in a), 1.0, rel_tol=1e-6)
    near = sum(x * y for x, y in zip(a, emb.embed(["employed"])[0], strict=True))
    far = sum(x * y for x, y in zip(a, emb.embed(["region"])[0], strict=True))
    assert near > far
    db = tmp_path / "cat.db"
    vector = FEATURES.index("vector")
    with Catalog(db, embedder=emb) as built:
        built.add_file(FILES[2])
        assert built.search("employed")[0].features[vector] > 0
    with Catalog(db, embedder=HashingEmbedder(dim=128, name="other")) as other:
        assert all(h.features[vector] == 0 for h in other.search("employed"))


def test_learning_to_rank(tmp_path: Path) -> None:
    """After recording that a lower result (a code) was the right one,
    training moves it up and codes to the top, and the weights persist in
    the index file. The model weighs features, not items: it learns
    "codes for this kind of query", not one particular code."""
    db = tmp_path / "cat.db"
    with Catalog(db) as cat:
        for path in FILES:
            cat.add_file(path)
        hits = cat.search("sex", limit=10)
        target = next(h for h in hits[1:] if h.kind == "code")
        rank_before = [h.key for h in hits].index(target.key)
        for _ in range(3):
            cat.record_choice("sex", target.key)
        assert cat.train() > 0
        after = cat.search("sex", limit=10)
        assert [h.key for h in after].index(target.key) < rank_before
        assert after[0].kind == "code"
    with Catalog(db) as again:
        assert again.weights() != (1.0, 3.0, 2.0, 1.5, 2.0, 0.0)
        assert again.search("sex")[0].kind == "code"
    with Catalog() as empty:
        assert empty.train() == 0


def test_training_again_gives_the_same_weights(tmp_path: Path) -> None:
    """Training starts from the defaults each time: it does not drift."""
    with Catalog(tmp_path / "cat.db") as cat:
        for path in FILES:
            cat.add_file(path)
        target = next(h for h in cat.search("sex", limit=10)[1:] if h.kind == "code")
        cat.record_choice("sex", target.key)
        cat.train()
        first = cat.weights()
        cat.train()
        assert cat.weights() == first
        assert first != (1.0, 3.0, 2.0, 1.5, 2.0, 0.0)


def test_graph(catalog: Catalog) -> None:
    """A variable links to its codelist, question and wave; codes hang
    off the codelist; the DOT export follows two levels."""
    links = catalog.neighbours("LFS.xml:variable:V_SEX")
    kinds = {k for _d, k, _o in links}
    assert {"codelist", "question", "wave"} <= kinds
    assert ("in", "code", "LFS.xml:codelist:CL_SEX") in catalog.neighbours(
        "LFS.xml:code:CL_SEX/1"
    )
    dot = catalog.to_dot("LFS.xml:variable:V_SEX", depth=2)
    assert dot.startswith("digraph ddi {")
    assert (
        '"LFS.xml:variable:V_SEX" -> "LFS.xml:codelist:CL_SEX" [label="codelist"]'
        in dot
    )
    assert '"LFS.xml:codelist:CL_SEX" -> "LFS.xml:code:CL_SEX/1"' in dot


def test_without_rapidfuzz(catalog: Catalog, monkeypatch: pytest.MonkeyPatch) -> None:
    """difflib takes over when rapidfuzz is not installed."""
    import builtins

    real = builtins.__import__

    def no_rapidfuzz(name: str, *args: object, **kwargs: object) -> object:
        if name.startswith("rapidfuzz"):
            raise ImportError(name)
        return real(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "__import__", no_rapidfuzz)
    assert "employment" in catalog.expand("employmnet")["employmnet"]


def test_cli(tmp_path: Path) -> None:
    """Index, search, JSON, links, DOT, choices and training."""
    runner = CliRunner()
    db = tmp_path / "cat.db"
    files = [arg for p in FILES[:3] for arg in ("--file", str(p))]
    result = runner.invoke(main, ["search", "sexe", "--db", str(db), *files])
    assert result.exit_code == 0, result.output
    assert "Indexed 27 items from LFS.xml." in result.stderr
    assert "SEX" in result.stdout.upper()
    result = runner.invoke(
        main, ["search", "region", "--db", str(db), "--json", "--kind", "variable"]
    )
    rows = json.loads(result.stdout)
    assert rows
    assert all(r["kind"] == "variable" for r in rows)
    assert all(set(r) == {"key", "kind", "name", "label", "score"} for r in rows)
    assert [r["score"] for r in rows] == sorted(
        (r["score"] for r in rows), reverse=True
    )
    assert any(r["name"] == "REGION" for r in rows)
    key = rows[0]["key"]
    result = runner.invoke(main, ["search", "--db", str(db), "--related", key])
    assert "-> codelist" in result.stdout
    result = runner.invoke(main, ["search", "--db", str(db), "--related", key, "--dot"])
    assert result.stdout.startswith("digraph")
    result = runner.invoke(main, ["search", "region", "--db", str(db), "--chose", key])
    assert "Recorded" in result.stderr
    result = runner.invoke(main, ["search", "--db", str(db), "--train"])
    assert "Learned from" in result.stderr
    assert "coverage=" in result.stderr
    result = runner.invoke(main, ["search", "zzzzqqq", "--db", str(db), "--vectors"])
    assert "No match." in result.stdout
    not_ddi = db.with_name("notes.md")
    not_ddi.write_text("# Not DDI\n", encoding="utf-8")
    result = runner.invoke(main, ["search", "x", "--file", str(not_ddi)])
    assert result.exit_code == 1


def test_cli_links_say_which_way_they_go(tmp_path: Path) -> None:
    """An item's own links read "has"; links to it read "is ... of"."""
    runner = CliRunner()
    db = tmp_path / "cat.db"
    runner.invoke(main, ["search", "--db", str(db), "--file", str(FILES[2])])
    result = runner.invoke(
        main, ["search", "--db", str(db), "--related", "LFS.xml:codelist:CL_SEX"]
    )
    assert result.exit_code == 0, result.output
    assert "-> code        LFS.xml:code:CL_SEX/1\n" in result.stdout
    assert "<- codelist of LFS.xml:variable:V_SEX\n" in result.stdout


@pytest.mark.parametrize(
    ("args", "code", "message"),
    [
        (["--dot"], 2, "--dot draws the links of an item: add --related KEY."),
        ([], 1, "Nothing to search: give a DDI file with --file"),
        (["--db", "{missing}"], 1, "No index at {missing}. Build it first"),
        (["--db", "{db}", "--related", "LFS.xml:variable:NOPE"], 1, "No item"),
        (["--db", "{db}", "--related", "x", "--dot"], 1, "No item x in the index."),
        (["--db", "{db}", "sex", "--chose", "NOPE"], 1, "No item NOPE"),
        (
            ["--db", "{db}", "--chose", "LFS.xml:variable:V_SEX"],
            1,
            "No query to record LFS.xml:variable:V_SEX for",
        ),
    ],
)
def test_cli_never_exits_0_silently(
    tmp_path: Path, args: list[str], code: int, message: str
) -> None:
    """A search with nothing to do, or a key not in the index, says so."""
    runner = CliRunner()
    db = tmp_path / "cat.db"
    runner.invoke(main, ["search", "--db", str(db), "--file", str(FILES[2])])
    places = {"db": str(db), "missing": str(tmp_path / "catlog.db")}
    result = runner.invoke(main, ["search", *(a.format(**places) for a in args)])
    assert result.exit_code == code, result.output
    assert message.format(**places) in result.output
    assert not (tmp_path / "catlog.db").exists()


def test_indexing_an_sdmx_file_says_what_it_is(tmp_path: Path) -> None:
    """search reads DDI only, and says what it was given instead."""
    sdmx = tmp_path / "dsd.xml"
    result = CliRunner().invoke(
        main, ["convert", "--physical", str(FILES[0]), "--output-sdmx", str(sdmx)]
    )
    assert result.exit_code == 0, result.output
    result = CliRunner().invoke(main, ["search", "sex", "--file", str(sdmx)])
    assert result.exit_code == 1
    assert f"{sdmx} is SDMX-ML, not a DDI file ddi2sdmx reads." in result.output


def test_catalog_is_exported_and_checks_choices() -> None:
    """``ddi2sdmx.search.Catalog`` refuses a choice it could not learn from."""
    from ddi2sdmx.exceptions import Ddi2SdmxError
    from ddi2sdmx.search import Catalog as Exported

    assert Exported is Catalog
    with Catalog() as cat:
        assert cat.add_file(FILES[2]) == 27
        keys = [h.key for h in cat.search("sexe", limit=2)]
        assert keys == ["LFS.xml:variable:V_SEX", "LFS.xml:codelist:CL_SEX"]
        with pytest.raises(Ddi2SdmxError, match=r"No item LFS\.xml:wave:X"):
            cat.record_choice("sex", "LFS.xml:wave:X")
        with pytest.raises(Ddi2SdmxError, match="No query"):
            cat.record_choice("  ", keys[0])
        with pytest.raises(Ddi2SdmxError, match="No item"):
            cat.neighbours("LFS.xml:wave:X")


def test_links_reach_items_in_other_files() -> None:
    """Variables in one file and their questions in another still link,
    seen from either end, and the DOT graph draws the edge."""
    lfs = ROOT / "src/ddi2sdmx/examples/lfs"
    with Catalog() as cat:
        cat.add_file(lfs / "LFS.xml")
        links = cat.neighbours("LFS.xml:variable:V_SEX")
        # Without the questionnaire, the link names what it points at.
        assert ("out", "question", "LFS.xml:question:Q_SEX") in links
        cat.add_file(lfs / "Ireland_LabourSurvey.xml")
        question = "Ireland_LabourSurvey.xml:question:Q_SEX"
        assert ("out", "question", question) in cat.neighbours("LFS.xml:variable:V_SEX")
        assert cat.neighbours(question) == [
            ("in", "question", "LFS.xml:variable:V_SEX")
        ]
        assert (
            f'"LFS.xml:variable:V_SEX" -> "{question}" [label="question"]'
            in cat.to_dot(question)
        )
