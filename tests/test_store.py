"""The content-addressed, bitemporal store and shared settings."""

from __future__ import annotations

import sqlite3
import tomllib
from collections import Counter
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from ddi2sdmx import convert
from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.store import Store, message_tree

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"
WHEN = datetime(2026, 1, 1, tzinfo=UTC)

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


def _wave(wave: str) -> StructureMessage:
    msg = convert(
        SERIES,
        physical_instance=wave,
        dsd_id="S",
        lang=["en", "fr"],
        dataflow=True,
        time_dimension=True,
        prepared=WHEN,
    ).structure
    assert msg is not None
    return msg


def test_objects_are_content_addressed() -> None:
    """Same content, same hash; bytes come back as bytes; unknown is an error."""
    with Store() as store:
        a = store.put("artefact", {"b": 1, "a": [1, 2]})
        assert a == store.put("artefact", {"a": [1, 2], "b": 1})
        assert store.get(a) == {"a": [1, 2], "b": 1}
        raw = store.put("bytes", b"\x00\x01")
        assert store.get(raw) == b"\x00\x01"
        with pytest.raises(Ddi2SdmxError, match="No object"):
            store.get("0" * 64)
        with pytest.raises(Ddi2SdmxError, match="not a release"):
            store.tree(a.replace(a, store.put("artefact", [1])))


def test_releases_round_trip_and_share_objects() -> None:
    """A release comes back equal (same content fingerprint); two waves
    share their identical codelist; the diff compares hashes."""
    with Store() as store:
        w24, w25 = _wave("pi-2024"), _wave("pi-2025")
        r24 = store.put_message(w24)
        assert store.load_message(r24, prepared=WHEN) == w24
        assert message_tree(store.load_message(r24)) == message_tree(w24)
        r25 = store.put_message(w25)
        t24, t25 = store.tree(r24), store.tree(r25)
        assert t24["codelist/CL_SEX"] == t25["codelist/CL_SEX"]
        diff = store.diff(r24, r25)
        assert diff["added"] == ["codelist/CL_REGION"]
        assert "datastructure" in diff["changed"]
        assert "codelist/CL_SEX" not in diff["changed"]
        assert store.put_message(w24) == r24  # same content, same root


def test_a_release_without_a_dataflow_lists_none() -> None:
    """Without a Dataflow the tree has no dataflow entry, and the release
    still loads back equal."""
    msg = convert(SERIES, physical_instance="pi-2024", prepared=WHEN).structure
    assert msg is not None
    assert "dataflow" not in message_tree(msg)
    with Store() as store:
        root = store.put_message(msg)
        assert "dataflow" not in store.tree(root)
        assert store.load_message(root, prepared=WHEN) == msg


def test_verify_finds_changes(tmp_path: Path) -> None:
    """Editing an object on disk is caught."""
    db = tmp_path / "s.db"
    with Store(db) as store:
        root = store.put_message(_wave("pi-2024"))
        assert store.verify() == []
    with closing(sqlite3.connect(db)) as raw, raw:
        raw.execute("UPDATE objects SET data = ? WHERE hash = ?", (b'{"x":1}', root))
    with Store(db) as store:
        assert store.verify() == [root]


def test_close_keeps_what_was_put(tmp_path: Path) -> None:
    """Objects stored without a release are saved when the store closes."""
    db = tmp_path / "s.db"
    with Store(db) as store:
        root = store.put_message(_wave("pi-2024"))
    with Store(db) as store:
        assert store.load_message(root).dsd_id == _wave("pi-2024").dsd_id


def test_bitemporal_story() -> None:
    """A release, its successor, then a correction of the past: every
    question about what was valid, and what was known, has its answer."""
    with Store() as store:
        r1, r2, r3 = (
            store.put_message(_wave(w)) for w in ("pi-2024", "pi-2025", "pi-2024")
        )
        r3 = store.put("tree", {**store.tree(r1), "note": store.put("artefact", "fix")})
        store.record("CA:S", r1, "2024-01-01", recorded_at="2024-01-10")
        store.record("CA:S", r2, "2025-01-01", recorded_at="2025-01-10")
        assert store.as_of("CA:S", "2024-06-30") == r1
        assert store.as_of("CA:S", "2025-06-30") == r2
        assert store.as_of("CA:S", "2025-06-30", known_at="2024-12-31") == r1
        assert store.as_of("CA:S", "2023-06-30") is None
        store.record("CA:S", r3, "2024-03-01", "2024-06-01", recorded_at="2025-02-01")
        assert store.as_of("CA:S", "2024-04-15") == r3
        assert store.as_of("CA:S", "2024-07-15") == r1
        assert store.as_of("CA:S", "2024-02-15") == r1
        assert store.as_of("CA:S", "2024-04-15", known_at="2025-01-31") == r1
        facts = store.history("CA:S")
        assert sum(f.superseded_at is None for f in facts) == 4
        assert facts[0].valid_to is None
        assert facts[0].superseded_at == "2025-01-10T00:00:00+00:00"
        with pytest.raises(Ddi2SdmxError, match="after valid_from"):
            store.record("CA:S", r1, "2024-01-01", "2024-01-01")
        with pytest.raises(Ddi2SdmxError, match="cannot go backwards"):
            store.record("CA:S", r1, "2024-01-01", recorded_at="2020-01-01")


@settings(max_examples=150, deadline=None)
@given(
    st.lists(
        st.tuples(
            st.integers(0, 30), st.integers(1, 15), st.booleans(), st.integers(0, 3)
        ),
        min_size=1,
        max_size=8,
    ),
    st.integers(-2, 50),
    st.integers(0, 9),
)
def test_as_of_matches_a_day_by_day_model(
    recordings: list[tuple[int, int, bool, int]], day: int, known: int
) -> None:
    """Whatever the recordings, as_of agrees with replaying them over a
    calendar, one day at a time, up to the known-at time."""
    start = date(2024, 1, 1)
    with Store() as store:
        roots = [store.put("artefact", i) for i in range(4)]
        for n, (first, length, open_ended, release) in enumerate(recordings):
            store.record(
                "S",
                roots[release],
                start + timedelta(days=first),
                None if open_ended else start + timedelta(days=first + length),
                recorded_at=datetime(2025, 1, 1 + n, tzinfo=UTC),
            )
        calendar: dict[int, str] = {}
        for n, (first, length, open_ended, release) in enumerate(recordings):
            if n > known:
                break
            for d in range(first, 60 if open_ended else first + length):
                calendar[d] = roots[release]
        got = store.as_of(
            "S",
            start + timedelta(days=day),
            known_at=datetime(2025, 1, 1 + known, 12, tzinfo=UTC),
        )
        assert got == calendar.get(day)


def test_naive_times_are_utc() -> None:
    """A time without a zone is read as UTC."""
    with Store() as store:
        root = store.put("artefact", 1)
        store.record("S", root, datetime(2024, 1, 1), recorded_at=datetime(2024, 1, 2))
        assert store.history("S")[0].valid_from == "2024-01-01T00:00:00+00:00"


# ---------------------------------------------------------------------------
# Shared settings
# ---------------------------------------------------------------------------


def test_copies_converge() -> None:
    """Concurrent edits, exchanged in any order, give the same settings."""
    from ddi2sdmx.coedit import SharedSettings

    alice, bob, carol = SharedSettings(), SharedSettings(), SharedSettings()
    alice["dimensions"] = ["SEX"]
    alice["max_objects"] = 5
    bob["lang"] = ["en", "fr"]
    bob["dimensions"] = ["REGION"]
    carol["reuse_codelists"] = {"CL_FREQUENCY": "SDMX:CL_FREQ(1.0)"}
    updates = [alice.update(), bob.update(), carol.update()]
    for copy in (alice, bob, carol):
        for update in reversed(updates):
            copy.apply(update)
        copy.apply(updates[0])  # applying twice changes nothing
    assert alice.to_config() == bob.to_config() == carol.to_config()
    config = alice.to_config()
    assert config["dimensions"] in (["SEX"], ["REGION"])
    assert config["max_objects"] == 5
    assert isinstance(config["max_objects"], int)
    assert tomllib.loads(alice.to_toml()) == config


def test_settings_api(tmp_path: Path) -> None:
    """Keys are checked; deltas, deletion, and saving in a store work."""
    from ddi2sdmx.coedit import SharedSettings

    a = SharedSettings()
    with pytest.raises(Ddi2SdmxError, match="Unknown setting 'colour'"):
        a["colour"] = "blue"
    a["dsd_id"] = "LFS"
    b = SharedSettings(a.update())
    a["agency"] = "CA"
    b.apply(a.update(b.state_vector()))
    assert b["agency"] == "CA"
    assert "dsd_id" in b
    del b["dsd_id"]
    a.apply(b.update())
    assert "dsd_id" not in a
    with Store(tmp_path / "s.db") as store:
        digest = a.save(store)
        assert SharedSettings.load(store, digest).to_config() == {"agency": "CA"}
        with pytest.raises(Ddi2SdmxError, match="not saved settings"):
            SharedSettings.load(store, store.put("artefact", 1))


def test_without_pycrdt(monkeypatch: pytest.MonkeyPatch) -> None:
    """The install line is given when pycrdt is missing."""
    import builtins

    from ddi2sdmx.coedit import SharedSettings

    real = builtins.__import__

    def no_pycrdt(name: str, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        if name == "pycrdt":
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_pycrdt)
    with pytest.raises(Ddi2SdmxError, match=r"ddi2sdmx\[coedit\]"):
        SharedSettings()


def test_prefixes_name_one_object() -> None:
    """A unique start of a hash names it; an ambiguous or unknown one is
    an error."""
    with Store() as store:
        root = store.put_message(_wave("pi-2024"))
        assert store.resolve(root[:12]) == root
        assert store.tree(root[:12]) == store.tree(root)
        hashes = [store.put("artefact", n) for n in range(40)]
        first = Counter(h[0] for h in hashes).most_common(1)[0][0]  # 40 > 16
        with pytest.raises(
            Ddi2SdmxError, match=f"More than one object starts with {first}"
        ):
            store.resolve(first)
        with pytest.raises(Ddi2SdmxError, match="No object zz"):
            store.resolve("zz")
        with pytest.raises(Ddi2SdmxError, match="No object"):
            store.resolve("")


def test_cli(tmp_path: Path) -> None:
    """record, as-of (with output), history, diff and verify."""
    runner = CliRunner()
    db = str(tmp_path / "s.db")
    cfgs = []
    for wave in ("pi-2024", "pi-2025"):
        cfg = tmp_path / f"{wave}.toml"
        cfg.write_text(
            f'physical = "{SERIES.as_posix()}"\nphysical_instance = "{wave}"\n'
            'dsd_id = "S"\n',
            encoding="utf-8",
        )
        cfgs.append(cfg)
    roots = []
    for cfg, start in zip(cfgs, ("2024-01-01", "2025-01-01"), strict=True):
        result = runner.invoke(
            main,
            [
                "store",
                "record",
                "--db",
                db,
                "--config",
                str(cfg),
                "--subject",
                "CA:S",
                "--valid-from",
                start,
            ],
        )
        assert result.exit_code == 0, result.output
        roots.append(result.stdout.strip())
    out = tmp_path / "back.xml"
    result = runner.invoke(
        main,
        [
            "store",
            "as-of",
            "--db",
            db,
            "--subject",
            "CA:S",
            "--valid-at",
            "2024-05-01",
            "--output-sdmx",
            str(out),
        ],
    )
    assert result.stdout.strip() == roots[0]
    assert b"DataStructure" in out.read_bytes()
    result = runner.invoke(
        main,
        ["store", "as-of", "--db", db, "--subject", "CA:S", "--valid-at", "2000-01-01"],
    )
    assert result.exit_code == 1
    assert "No release" in result.stderr
    result = runner.invoke(main, ["store", "history", "--db", db, "--subject", "CA:S"])
    assert "superseded" in result.stdout
    assert len(result.stdout.splitlines()) == 3
    result = runner.invoke(main, ["store", "diff", "--db", db, *roots])
    assert "added    codelist/CL_REGION" in result.stdout
    result = runner.invoke(main, ["store", "diff", "--db", db, "nope", "nope"])
    assert result.exit_code == 1
    # The 16 characters history prints are enough to name a release.
    short = [root[:16] for root in roots]
    result = runner.invoke(main, ["store", "diff", "--db", db, *short])
    assert "added    codelist/CL_REGION" in result.stdout
    # A store that does not exist is an error, not a new empty one.
    missing = str(tmp_path / "typo.db")
    result = runner.invoke(
        main, ["store", "history", "--db", missing, "--subject", "CA:S"]
    )
    assert result.exit_code == 2
    assert not Path(missing).exists()
    # The header time of a release written back can be fixed.
    result = runner.invoke(
        main,
        [
            "store",
            "as-of",
            "--db",
            db,
            "--subject",
            "CA:S",
            "--valid-at",
            "2024-05-01",
            "--output-sdmx",
            str(out),
            "--prepared",
            "2026-10-27T12:00:00Z",
        ],
    )
    assert b"<mes:Prepared>2026-10-27T12:00:00Z<" in out.read_bytes()
    assert (
        "All objects match"
        in runner.invoke(main, ["store", "verify", "--db", db]).stdout
    )
    with closing(sqlite3.connect(db)) as raw, raw:
        raw.execute("UPDATE objects SET data = x'00' WHERE hash = ?", (roots[0],))
    result = runner.invoke(main, ["store", "verify", "--db", db])
    assert result.exit_code == 1
    assert roots[0] in result.stderr
    bad = tmp_path / "bad.toml"
    bad.write_text(f'physical = "{SERIES.as_posix()}"\n', encoding="utf-8")
    result = runner.invoke(
        main,
        [
            "store",
            "record",
            "--db",
            db,
            "--config",
            str(bad),
            "--subject",
            "CA:S",
            "--valid-from",
            "not a date",
        ],
    )
    assert result.exit_code == 1


def test_record_at_a_given_time(tmp_path: Path) -> None:
    """--recorded-at replays a history; going back in time is refused."""
    db = str(tmp_path / "s.db")
    cfg = tmp_path / "c.toml"
    cfg.write_text(
        f'physical = "{SERIES.as_posix()}"\nphysical_instance = "pi-2025"\n',
        encoding="utf-8",
    )
    runner = CliRunner()

    def record(at: str) -> Any:  # noqa: ANN401
        return runner.invoke(
            main,
            [
                "store",
                "record",
                "--db",
                db,
                "--config",
                str(cfg),
                "--subject",
                "CA:S",
                "--valid-from",
                "2024-01-01",
                "--recorded-at",
                at,
            ],
        )

    result = record("2024-02-01")
    assert result.exit_code == 0, result.output
    history = runner.invoke(main, ["store", "history", "--db", db, "--subject", "CA:S"])
    assert "recorded 2024-02-01T00:00:00+00:00" in history.stdout
    result = record("2024-01-15")
    assert result.exit_code == 1
    assert "recording time cannot go backwards" in result.stderr
