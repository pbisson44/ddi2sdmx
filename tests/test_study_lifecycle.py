"""Reference metadata from a DDI-L study.

A second pass of a DDI-L file reads the objects that document the study
(:mod:`ddi2sdmx.parser.study`); the crosswalk gives their texts the
DDI-Codebook paths of the metadata structure, and the study documented is
chosen when the file has several
(:mod:`ddi2sdmx.frontends.lifecycle_study`). These tests pin the three
DDI-L versions against the same expected texts, the choice of the study,
and the cost of the pass.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
import warnings
from datetime import UTC, datetime
from pathlib import Path

import pytest

from ddi2sdmx import convert, sandbox
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends.lifecycle_study import (
    RULES,
    codebook_path,
    read_lifecycle_study,
    select_study,
)
from ddi2sdmx.input_validation import input_errors
from ddi2sdmx.limits import InputLimits, applied
from ddi2sdmx.metadata import STUDY_PATHS
from ddi2sdmx.parser.study import StudyLeaf, StudyObject, collect_study_objects

DATA = Path(__file__).parent / "data"
INSTANCES = {
    v: DATA / f"study{v.replace('.', '')}_instance.xml" for v in ("3.1", "3.2", "3.3")
}
FRAGMENTS = DATA / "study33_fragments.xml"
IRELAND = Path(__file__).parents[1] / "demo" / "Ireland_LFS_Series.xml"

_C = "stdyDscr/citation/"
_I = "stdyDscr/stdyInfo/"
_M = "stdyDscr/method/"
_A = "stdyDscr/dataAccs/"
_D = "docDscr/citation/"

#: A text each version gives, by Codebook path (English, or no language).
EXPECTED = {
    _C + "titlStmt/titl": "Travel Survey of Residents",
    _C + "titlStmt/subTitl": "2025 edition",
    _C + "titlStmt/altTitl": "TSR",
    _C + "titlStmt/IDNo": "TSR-2025",
    _C + "rspStmt/AuthEnty": "Tourism Statistics Division",
    _C + "rspStmt/othId": "Survey Operations",
    _C + "prodStmt/producer": "Example Statistics Office",
    _C + "prodStmt/copyright": "© Example Statistics Office",
    _C + "prodStmt/prodDate": "2026-01-15",
    _C + "prodStmt/fundAg": "Ministry of Tourism",
    _C + "prodStmt/grantNo": "G-2025-17",
    _C + "distStmt/distrbtr": "Research Data Centre",
    _C + "distStmt/contact": "Research Data Centre",
    _C + "serStmt/serName": "Travel surveys",
    _C + "serStmt/serInfo": "Annual surveys of travel since 2018.",
    _I + "subject/keyword": "travel",
    _I + "subject/topcClas": "Tourism",
    _I + "abstract": "How residents travel within the country and abroad.",
    _I + "sumDscr/timePrd": "start: 2025-01-01",
    _I + "sumDscr/collDate": "end: 2025-12-19",
    _I + "sumDscr/nation": "CA",
    _I + "sumDscr/geogCover": "All provinces",
    _I + "sumDscr/anlyUnit": "Person",
    _I + "sumDscr/universe": "Residents aged 15 and over",
    _I + "sumDscr/dataKind": "Survey data",
    _M + "dataColl/timeMeth": "Cross-section, every quarter",
    _M + "dataColl/dataCollector": "Field Operations",
    _M + "dataColl/frequenc": "Quarterly",
    _M + "dataColl/sampProc": "Stratified random sample of dwellings",
    _M + "dataColl/deviat": "None",
    _M + "dataColl/collMode": "Telephone and web",
    _M + "dataColl/collSitu": "At home",
    _M + "dataColl/actMin": "Three call-backs",
    _M + "dataColl/weight": "Design weights, then calibration",
    _M + "dataColl/cleanOps": "Edits for consistency",
    _M + "anlyInfo/respRate": "61 per cent",
    _M + "anlyInfo/EstSmpErr": "Coefficients of variation are published.",
    _M + "anlyInfo/dataAppr": "Comparison with border counts",
    _A + "setAvail/accsPlac": "Data centre, shelf 4",
    _A + "setAvail/avlStatus": "Available",
    _A + "useStmt/confDec": "Protected under the Statistics Act.",
    _A + "useStmt/specPerm": "Sign the access agreement.",
    _A + "useStmt/restrctn": "Research use only.",
    _A + "useStmt/citReq": "Cite the survey and its year.",
    _A + "useStmt/conditions": "In the data centre.",
    _A + "useStmt/disclaimer": "Analyses are the user's.",
    _D + "titlStmt/titl": "Documentation of the Travel Survey",
    _D + "titlStmt/IDNo": "DOC-TRAVEL-2025",
    _D + "rspStmt/AuthEnty": "Metadata Unit",
    _D + "prodStmt/producer": "Example Statistics Office",
    _D + "prodStmt/prodDate": "2026-02-01",
}


def _texts(
    path: Path, version: str, wave: tuple[str, str] | None = None
) -> dict[str, list[tuple[str, str]]]:
    """The texts read, by path: ``(lang, text)`` in order."""
    out: dict[str, list[tuple[str, str]]] = {}
    for t in read_lifecycle_study(path, version, wave).texts:
        out.setdefault(t.path, []).append((t.lang, t.text))
    return out


def _english(found: list[tuple[str, str]]) -> list[str]:
    return [text for lang, text in found if lang in ("en", "")]


# --- The fixtures and the crosswalk ------------------------------------------


@pytest.mark.parametrize("path", [*INSTANCES.values(), FRAGMENTS], ids=lambda p: p.name)
def test_fixtures_are_schema_valid(path: Path) -> None:
    """Each fixture is valid against its official DDI-L schema."""
    assert input_errors(path) == []


def test_every_rule_names_an_attribute() -> None:
    """Each Codebook path of the crosswalk is in the metadata structure."""
    assert {target for _kinds, _pattern, target in RULES} <= STUDY_PATHS


@pytest.mark.parametrize("version", sorted(INSTANCES))
def test_every_version_gives_the_same_texts(version: str) -> None:
    """3.1, 3.2 and 3.3 say the same things in other places."""
    texts = _texts(INSTANCES[version], version)
    expected = dict(EXPECTED)
    if version == "3.1":  # its SpatialCoverage has no country code
        del expected[_I + "sumDscr/nation"]
    mapped = {p for p in texts if p.startswith(("stdyDscr/", "docDscr/"))}
    assert mapped == set(expected)
    for path, text in expected.items():
        assert text in _english(texts[path]), path


@pytest.mark.parametrize("version", sorted(INSTANCES))
def test_translations_and_dates(version: str) -> None:
    """Every language is kept; a date range gives its start and its end."""
    texts = _texts(INSTANCES[version], version)
    assert texts[_C + "titlStmt/titl"] == [
        ("en", "Travel Survey of Residents"),
        ("fr", "Enquête sur les voyages des résidents"),
    ]
    assert ("fr", "Résidents de 15 ans et plus") in texts[_I + "sumDscr/universe"]
    assert [t for _lang, t in texts[_I + "sumDscr/timePrd"]] == [
        "start: 2025-01-01",
        "end: 2025-12-31",
    ]


def test_xhtml_is_kept_as_text() -> None:
    """XHTML in a structured string is part of its text, not a child."""
    texts = _texts(INSTANCES["3.3"], "3.3")
    assert texts[_I + "abstract"][1] == (
        "fr",
        "Comment les résidents voyagent au pays et à l'étranger.",
    )


def test_named_references_give_names() -> None:
    """A creator or publisher named by reference gives the name, in every
    language; a Universe gives its description rather than its label."""
    texts = _texts(INSTANCES["3.3"], "3.3")
    assert texts[_C + "rspStmt/AuthEnty"][2:] == [
        ("en", "Example Statistics Office"),
        ("fr", "Office de statistique exemple"),
    ]
    assert "Residents" not in _english(texts[_I + "sumDscr/universe"])


@pytest.mark.parametrize(
    ("version", "unmapped"),
    [
        (
            "3.1",
            {"StudyUnit/Purpose", "StudyUnit/OtherMaterial", "DataCollection/Label"},
        ),
        (
            "3.3",
            {
                "StudyUnit/Purpose",
                "DataCollection/Label",
                "Methodology/TimeMethod/TypeOfTimeMethod",
                "StudyUnit/Citation/InternationalIdentifier/ManagingAgency",
            },
        ),
    ],
)
def test_unmapped_texts_and_decoys(version: str, unmapped: set[str]) -> None:
    """Texts with no rule keep a path of their own; the citation of other
    material is listed once, never taken for the study's."""
    texts = _texts(INSTANCES[version], version)
    assert unmapped <= set(texts)
    every = [text for found in texts.values() for _lang, text in found]
    if version == "3.1":
        assert texts["StudyUnit/OtherMaterial"] == [
            ("en", "A report that is not the study")
        ]
    else:  # 3.3 keeps other material in a scheme the pass does not read
        assert "A report that is not the study" not in every


def test_codebook_path() -> None:
    """The rules match whole paths, for the kinds they name only."""
    assert codebook_path("StudyUnit", "Citation/Title") == _C + "titlStmt/titl"
    assert codebook_path("Group", "Citation/Title") == _C + "titlStmt/titl"
    assert codebook_path("DDIInstance", "Citation/Title") == _D + "titlStmt/titl"
    assert codebook_path("StudyUnit", "OtherMaterial/Citation/Title") is None
    assert codebook_path("Archive", "Citation/Title") is None
    nested = "ArchiveSpecific/Collection/Item/Access/Restrictions"
    assert codebook_path("Archive", nested) == _A + "useStmt/restrctn"


# --- Which study -------------------------------------------------------------


def test_a_wave_uses_its_own_study() -> None:
    """With a wave, its StudyUnit is documented and its Group fills in."""
    found = read_lifecycle_study(FRAGMENTS, "3.3", ("ca.example", "pi-2025"))
    assert found.source == "StudyUnit ca.example:su-2025"
    texts = _texts(FRAGMENTS, "3.3", ("ca.example", "pi-2025"))
    assert texts[_C + "titlStmt/titl"] == [("en", "Travel Survey of Residents 2025")]
    assert texts[_I + "abstract"][0] == ("en", "How residents travel, every year.")
    assert "Shared resources" not in str(texts)


def test_a_wrong_type_of_object_is_ignored() -> None:
    """A Methodology named as an Instrument is still found by its ID."""
    texts = _texts(FRAGMENTS, "3.3", ("", "pi-2025"))
    assert texts[_M + "dataColl/sampProc"] == [
        ("en", "Stratified random sample of dwellings")
    ]
    assert _M + "dataColl/sampProc" not in _texts(FRAGMENTS, "3.3", ("", "pi-2024"))


def test_merged_waves_use_the_group() -> None:
    """With no wave, the Group is documented; its studies fill in."""
    found = read_lifecycle_study(FRAGMENTS, "3.3")
    assert found.source == "Group ca.example:g-travel"
    texts = _texts(FRAGMENTS, "3.3")
    assert _english(texts[_C + "titlStmt/titl"]) == ["Travel Survey of Residents"]
    assert _M + "dataColl/sampProc" in texts


def test_a_single_study_is_used() -> None:
    """A file with one StudyUnit documents it, wave or not."""
    found = read_lifecycle_study(INSTANCES["3.3"], "3.3")
    assert found.source == "StudyUnit ca.example:su-travel"
    assert found.notes == []


def _study(ident: str, *leaves: StudyLeaf, agency: str = "") -> StudyObject:
    return StudyObject("StudyUnit", ident, agency, 1, list(leaves))


_TITLE = StudyLeaf("Citation/Title", "en", "A title")
_WAVE = StudyLeaf("PhysicalInstanceReference", "", "", 1, ("", "pi-1"))


@pytest.mark.parametrize(
    ("count", "named"),
    [(2, "StudyUnit s0, s1)"), (7, "StudyUnit s0, s1, s2, s3, s4, ...)")],
)
def test_studies_with_no_group_give_nothing(count: int, named: str) -> None:
    """Several StudyUnits and no Group: no study is guessed."""
    studies = [_study(f"s{i}", _TITLE) for i in range(count)]
    found = select_study(studies, "f.xml", None)
    assert found.texts == []
    assert found.source == ""
    assert f"f.xml documents {count} studies ({named}" in found.notes[0]
    assert "--physical-instance" in found.notes[0]


def test_two_studies_of_one_wave() -> None:
    """If two StudyUnits hold the wave, the first is used and a note says so."""
    found = select_study(
        [_study("a", _WAVE), _study("b", _WAVE)], "f.xml", ("", "pi-1")
    )
    assert found.source == "StudyUnit a"
    assert found.notes == [
        "2 StudyUnits of f.xml hold wave pi-1 (a, b); the metadata report "
        "documents the first."
    ]


def test_a_wave_held_by_no_study() -> None:
    """A wave no StudyUnit names falls back on the other rules."""
    found = select_study([_study("a", _TITLE)], "f.xml", ("", "pi-9"))
    assert found.source == "StudyUnit a"


def test_no_study_at_all() -> None:
    """A file with no StudyUnit or Group gives an empty report and says so."""
    found = select_study([], "f.xml", None)
    assert found.notes == [
        "f.xml has no StudyUnit or Group: the metadata report is empty."
    ]


def test_the_top_level_reference_names_the_study() -> None:
    """With no Group and several StudyUnits, the one a FragmentInstance
    names first is documented; a name that is not a study is passed over."""
    top = StudyObject(
        "FragmentInstance",
        "",
        "",
        1,
        [
            StudyLeaf("TopLevelReference", "", "", 1, ("", "pi-1")),
            StudyLeaf("TopLevelReference", "", "", 1, ("", "b")),
        ],
    )
    wave = StudyObject("PhysicalInstance", "pi-1", "", 2)
    found = select_study([top, wave, _study("a"), _study("b", _TITLE)], "f.xml", None)
    assert found.source == "StudyUnit b"
    assert [t.text for t in found.texts] == ["A title"]


def test_repeats_and_links_to_nothing() -> None:
    """A text said twice is reported once; a link to an object the file
    does not have, or of another kind, is passed over."""
    study = _study("a", _TITLE, _TITLE)
    study.contains = [("DataCollection", "", "dc-9"), ("DataCollection", "", "pi-1")]
    wave = StudyObject("PhysicalInstance", "pi-1", "", 2)
    found = select_study([study, wave], "f.xml", None)
    assert [t.text for t in found.texts] == ["A title"]


@pytest.mark.parametrize(
    ("universe", "expected"),
    [
        ([StudyLeaf("Label", "en", "Residents")], ["Residents"]),
        ([StudyLeaf("UniverseName", "en", "RES")], ["RES"]),
    ],
)
def test_a_universe_without_description(
    universe: list[StudyLeaf], expected: list[str]
) -> None:
    """A Universe with no description is named by its label, else its name."""
    ref = StudyLeaf("UniverseReference", "", "", 1, ("", "u"))
    found = select_study(
        [_study("a", ref), StudyObject("Universe", "u", "", 2, universe)], "f.xml", None
    )
    assert [t.text for t in found.texts] == expected


@pytest.mark.parametrize(
    "target",
    [
        StudyObject("Organization", "org-9", "y", 2),  # another agency
        StudyObject("Organization", "org-9", "x", 2),  # no name
    ],
)
def test_an_unresolved_reference_is_listed(target: StudyObject) -> None:
    """A creator whose name cannot be found is listed as unmapped."""
    creator = StudyLeaf("Citation/Creator/CreatorReference", "", "", 3, ("x", "org-9"))
    found = select_study([_study("a", creator, agency="x"), target], "f.xml", None)
    assert [(t.path, t.text) for t in found.texts] == [
        ("StudyUnit/Citation/Creator/CreatorReference (unresolved)", "org-9")
    ]


def test_a_reference_to_nothing_is_listed() -> None:
    """A creator that points to nothing in the file is listed as unmapped."""
    creator = StudyLeaf("Citation/Creator/CreatorReference", "", "", 3, ("x", "org-9"))
    found = select_study([_study("a", creator, agency="x")], "f.xml", None)
    assert [(t.path, t.text) for t in found.texts] == [
        ("StudyUnit/Citation/Creator/CreatorReference (unresolved)", "org-9")
    ]


# --- The pass ----------------------------------------------------------------


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "study.xml"
    path.write_text(
        '<ddi:DDIInstance xmlns:ddi="ddi:instance:3_1" xmlns:r="ddi:reusable:3_1" '
        'xmlns:s="ddi:studyunit:3_1" xmlns:a="ddi:archive:3_1" '
        'agency="ca.example" id="i" xml:lang="fr">' + body + "</ddi:DDIInstance>",
        encoding="utf-8",
    )
    return path


def test_references_by_urn_and_comments(tmp_path: Path) -> None:
    """A reference may give a URN only; comments are no texts."""
    path = _write(
        tmp_path,
        '<s:StudyUnit id="su"><!-- a note --><r:Citation><!-- c -->'
        '<r:Title xml:lang="en">T</r:Title></r:Citation>'
        "<r:UniverseReference><r:URN>urn:ddi:ca.example:u-1:1.0</r:URN>"
        "</r:UniverseReference><r:UniverseReference><r:Version>1</r:Version>"
        "</r:UniverseReference></s:StudyUnit>",
    )
    objects = collect_study_objects(path, "3.1")
    study = next(o for o in objects if o.kind == "StudyUnit")
    assert study.agency == "ca.example"  # inherited from the instance
    assert [(leaf.path, leaf.ref) for leaf in study.leaves] == [
        ("Citation/Title", None),
        ("UniverseReference", ("ca.example", "u-1")),
    ]


def test_an_object_inside_a_kept_child(tmp_path: Path) -> None:
    """An object found inside a kept child is read and leaves it whole."""
    path = _write(
        tmp_path,
        '<s:StudyUnit id="su"><r:Coverage><a:Organization id="o">'
        '<a:OrganizationName xml:lang="en">Org</a:OrganizationName>'
        '</a:Organization><r:TopicalCoverage id="t"><r:Keyword>k</r:Keyword>'
        "</r:TopicalCoverage></r:Coverage></s:StudyUnit>",
    )
    objects = {o.kind: o for o in collect_study_objects(path, "3.1")}
    assert objects["Organization"].leaves[0].text == "Org"
    # The keyword has no xml:lang: it takes the instance's.
    assert [(leaf.path, leaf.lang) for leaf in objects["StudyUnit"].leaves] == [
        ("Coverage/TopicalCoverage/Keyword", "fr")
    ]


def test_malformed_xml_is_refused(tmp_path: Path) -> None:
    """A file that is not well-formed gives the usual parse error."""
    path = tmp_path / "bad.xml"
    path.write_text(
        "<ddi:DDIInstance xmlns:ddi='ddi:instance:3_3'><open>", encoding="utf-8"
    )
    with pytest.raises(Ddi2SdmxError, match=r"Could not parse .*bad\.xml"):
        collect_study_objects(path, "3.3")


def test_the_object_limit_holds() -> None:
    """The pass counts the objects it reads against max_objects."""
    with (
        applied(InputLimits(max_objects=3)),
        pytest.raises(Ddi2SdmxError, match="max-objects"),
    ):
        collect_study_objects(INSTANCES["3.3"], "3.3")


@pytest.mark.skipif(not sandbox.available(), reason="the sandbox needs POSIX")
def test_the_sandbox_reads_the_same() -> None:
    """The sandboxed pass gives the same texts, source and notes."""
    wave = ("ca.example", "pi-2025")
    plain = read_lifecycle_study(FRAGMENTS, "3.3", wave)
    boxed = sandbox.read_study(FRAGMENTS, "3.3", wave, InputLimits())
    assert boxed == plain
    assert sandbox.read_study(FRAGMENTS, "3.3", None, InputLimits()).source == (
        "Group ca.example:g-travel"
    )


# --- In a conversion ---------------------------------------------------------


def test_the_pass_runs_only_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without reference metadata, a DDI-L file is read once."""
    import ddi2sdmx.frontends.lifecycle_study as module

    def refuse(*_args: object) -> None:
        raise AssertionError("the study pass ran")

    monkeypatch.setattr(module, "collect_study_objects", refuse)
    assert convert(INSTANCES["3.3"]).metadata is None


def test_notes_become_warnings(tmp_path: Path) -> None:
    """What the pass could not decide is a warning of the conversion."""
    with pytest.warns(UserWarning, match="has no StudyUnit or Group"):
        result = convert(
            DATA / "series_two_waves.xml", physical_instance="pi-2025", metadata=True
        )
    assert result.metadata is not None
    assert result.metadata.n_values == 0


def test_the_wave_converted_is_documented(tmp_path: Path) -> None:
    """The cache does not hold the study: a cached read still documents it."""
    # One time for both, or a second ticking between them changes Prepared.
    when = datetime(2026, 1, 1, tzinfo=UTC)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        first = convert(
            INSTANCES["3.1"], metadata=True, cache_dir=tmp_path, prepared=when
        )
        again = convert(
            INSTANCES["3.1"], metadata=True, cache_dir=tmp_path, prepared=when
        )
    assert again.stats.from_cache
    assert first.metadata is not None
    assert again.metadata is not None
    assert again.metadata.report == first.metadata.report
    assert again.metadata.source == "StudyUnit ca.example:su-travel"


@pytest.mark.slow
@pytest.mark.skipif(not IRELAND.exists(), reason="needs the 66 MB demo file")
@pytest.mark.skipif(not sandbox.available(), reason="measures memory with resource")
def test_the_demo_wave_is_documented_in_little_memory() -> None:
    """A 2025 wave of the demo documents its StudyUnit, its Group filling
    in; the 66 MB file is read in a few megabytes."""
    script = textwrap.dedent(
        f"""
        import resource
        from pathlib import Path
        from ddi2sdmx.parser.study import collect_study_objects
        from ddi2sdmx.frontends.lifecycle_study import select_study
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        objects = collect_study_objects(Path({str(IRELAND)!r}), "3.3")
        grown = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before
        study = next(
            o for o in objects
            if o.kind == "StudyUnit"
            and any(l.text == "Labour Force Survey 2025" for l in o.leaves)
        )
        wave = next(l.ref for l in study.leaves if l.ref and "Physical" in l.path)
        found = select_study(objects, "demo", wave)
        print(grown // 1024)
        for t in found.texts:
            print(t.path, "|", t.text[:40])
        """
    )
    done = subprocess.run(  # noqa: S603 - our own interpreter, fixed code
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )
    grown_mb, *lines = done.stdout.splitlines()
    assert int(grown_mb) < 64
    assert f"{_C}titlStmt/titl | Labour Force Survey 2025" in lines
    assert any(line.startswith(f"{_I}abstract | ") for line in lines)
