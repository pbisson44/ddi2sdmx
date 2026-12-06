"""Tests for ddi2sdmx.search.index.MetadataIndex."""

from __future__ import annotations

from pathlib import Path

from ddi2sdmx.search.index import MetadataIndex


def test_search_employment_returns_hits(lfs_xml_path: Path) -> None:
    """search('employment') must return at least one result."""
    idx = MetadataIndex(lfs_xml_path)
    hits = idx.search("employment")
    assert len(hits) > 0


def test_search_returns_sorted_by_score(lfs_xml_path: Path) -> None:
    """Results must be sorted highest score first."""
    idx = MetadataIndex(lfs_xml_path)
    hits = idx.search("employment status")
    if len(hits) > 1:
        scores = [s for s, _ in hits]
        assert scores == sorted(scores, reverse=True)


def test_search_no_results_for_garbage(lfs_xml_path: Path) -> None:
    """search with a nonsense query must return an empty list."""
    idx = MetadataIndex(lfs_xml_path)
    hits = idx.search("xyzzy_nonexistent_term_12345")
    assert hits == []


def test_quarter_diff_returns_correct_keys(lfs_xml_path: Path) -> None:
    """quarter_diff must return dict with only_in_q1, only_in_q2, in_both."""
    idx = MetadataIndex(lfs_xml_path)
    diff = idx.quarter_diff("Q1 2020", "Q4 2020")
    assert set(diff.keys()) == {"only_in_q1", "only_in_q2", "in_both"}
    for val in diff.values():
        assert isinstance(val, list)


def test_codelist_reuse_ranking(lfs_xml_path: Path) -> None:
    """codelist_reuse_ranking must return a non-empty list."""
    idx = MetadataIndex(lfs_xml_path)
    ranking = idx.codelist_reuse_ranking()
    assert len(ranking) > 0
    counts, _cls = zip(*ranking, strict=False)
    # Counts must be descending
    assert list(counts) == sorted(counts, reverse=True)


def test_concept_discovery_employment(lfs_xml_path: Path) -> None:
    """concept_discovery('employment') must return a dict."""
    idx = MetadataIndex(lfs_xml_path)
    result = idx.concept_discovery("employment")
    assert isinstance(result, dict)


def test_with_questionnaire(lfs_xml_path: Path, irl_xml_path: Path) -> None:
    """MetadataIndex with two files links question text to variables."""
    idx = MetadataIndex(lfs_xml_path, irl_xml_path)
    # After linking, searching for text from questions should work
    hits = idx.search("employment status")
    assert len(hits) > 0


def test_quarter_diff_in_both(lfs_xml_path: Path) -> None:
    """quarter_diff puts variables into in_both when both terms match the same var."""
    idx = MetadataIndex(lfs_xml_path)
    diff = idx.quarter_diff("employment", "employment")
    assert len(diff["in_both"]) > 0
    assert diff["only_in_q1"] == []
    assert diff["only_in_q2"] == []


def test_questionnaire_text_is_searched_and_scored() -> None:
    """Words found only in the linked question count, one point each."""
    path = Path(__file__).parent / "data" / "ddi33_instance.xml"
    assert MetadataIndex(path).search("live") == []
    hits = MetadataIndex(path, path).search("which province do you live")
    assert [(score, var.name) for score, var in hits] == [(5.0, "PROV")]
    label_only = MetadataIndex(path).search("province residence age")
    assert [(score, var.name) for score, var in label_only] == [
        (2.0, "PROV"),
        (1.0, "AGE"),
    ]
