"""Incremental (cached) reads and parallel batches."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from multiprocessing.context import BaseContext
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx import InputLimits, convert, sandbox
from ddi2sdmx.batch import cache_key, cached_read, convert_many, free_threaded
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"
WHEN = datetime(2026, 1, 1, tzinfo=UTC)

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


def test_cache_hit_gives_the_same_output(tmp_path: Path) -> None:
    """The second conversion reads nothing and writes the same bytes."""
    plain = convert(SERIES, prepared=WHEN)
    first = convert(SERIES, prepared=WHEN, cache_dir=tmp_path)
    second = convert(SERIES, prepared=WHEN, cache_dir=tmp_path, dimensions=["SEX"])
    again = convert(SERIES, prepared=WHEN, cache_dir=tmp_path)
    assert not first.stats.from_cache
    assert second.stats.from_cache
    assert again.sdmx_bytes == first.sdmx_bytes == plain.sdmx_bytes
    assert "from the cache" in str(again.stats)
    assert len(list(tmp_path.rglob("*.json"))) == 1


def test_key_changes_with_input_and_settings(tmp_path: Path) -> None:
    """One byte, the language, the limits or the sandbox change the key."""
    copy = tmp_path / "s.xml"
    copy.write_bytes(SERIES.read_bytes())
    base = cache_key(copy, "en", InputLimits())
    assert cache_key(copy, "en", InputLimits()) == base
    assert cache_key(copy, "fr", InputLimits()) != base
    assert cache_key(copy, "en", InputLimits(max_objects=5)) != base
    assert cache_key(copy, "en", InputLimits(), sandbox=True) != base
    copy.write_bytes(SERIES.read_bytes() + b" ")
    assert cache_key(copy, "en", InputLimits()) != base


def test_damaged_cache_is_read_again(tmp_path: Path) -> None:
    """An entry that is not a document is ignored and replaced."""
    _fmt, doc, hit = cached_read(SERIES, "en", InputLimits(), tmp_path)
    entry = next(tmp_path.rglob("*.json"))
    entry.write_text(
        '{"format": {"frontend": "x"}, "document": {"evil": 1}}', encoding="utf-8"
    )
    _fmt, again, hit = cached_read(SERIES, "en", InputLimits(), tmp_path)
    assert not hit
    assert again == doc
    _fmt, _doc, hit = cached_read(SERIES, "en", InputLimits(), tmp_path)
    assert hit


def test_cache_respects_limits_and_sandbox(tmp_path: Path) -> None:
    """Size limits apply before hashing; the sandbox path caches too."""
    with pytest.raises(Ddi2SdmxError, match="over the input limit"):
        cached_read(SERIES, "en", InputLimits(max_bytes=10), tmp_path)
    if not sandbox.available():
        pytest.skip("the sandbox needs POSIX resource limits")
    boxed = convert(SERIES, prepared=WHEN, cache_dir=tmp_path, sandbox=True)
    assert boxed.sdmx_bytes == convert(SERIES, prepared=WHEN).sdmx_bytes


def test_an_entry_in_use_is_left_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windows will neither open nor replace a cache entry that another
    worker has open: the file is read again, the entry left alone, and no
    temporary file is left behind."""
    first = convert(SERIES, prepared=WHEN, cache_dir=tmp_path)
    (entry,) = tmp_path.rglob("*.json")
    entry.unlink()
    entry.mkdir()  # cannot be read, as an entry open elsewhere on Windows

    def in_use(_self: Path, _target: Path) -> Path:
        raise PermissionError(13, "The process cannot access the file")

    monkeypatch.setattr(Path, "replace", in_use)
    again = convert(SERIES, prepared=WHEN, cache_dir=tmp_path)
    assert not again.stats.from_cache
    assert again.sdmx_bytes == first.sdmx_bytes
    assert not list(tmp_path.rglob("*.tmp"))


@pytest.mark.parametrize("executor", ["thread", "process", "auto"])
def test_convert_many(tmp_path: Path, executor: str) -> None:
    """Results come back in order; a failing job is reported, not raised."""
    jobs = [
        (
            f"wave {w}",
            {"physical_path": SERIES, "physical_instance": w, "prepared": WHEN},
        )
        for w in ("pi-2024", "pi-2025")
    ]
    jobs.insert(1, ("broken", {"physical_path": tmp_path / "missing.xml"}))
    results = convert_many(jobs, workers=2, executor=executor)
    assert [r.name for r in results] == ["wave pi-2024", "broken", "wave pi-2025"]
    assert [r.ok for r in results] == [True, False, True]
    assert "File not found" in results[1].summary
    assert convert_many([]) == []
    with pytest.raises(Ddi2SdmxError, match="executor"):
        convert_many(jobs, executor="gpu")


def test_processes_start_fresh(monkeypatch: pytest.MonkeyPatch) -> None:
    """Workers are spawned, as on Windows and macOS: never forked from a
    process whose other threads may hold locks."""
    import ddi2sdmx.batch as batch

    seen: list[str] = []

    class Pool(ThreadPoolExecutor):
        def __init__(self, max_workers: int, mp_context: BaseContext) -> None:
            seen.append(mp_context.get_start_method())
            super().__init__(max_workers)

    monkeypatch.setattr(batch, "ProcessPoolExecutor", Pool)
    jobs = [(name, {"physical_path": Path("missing.xml")}) for name in "ab"]
    assert [r.ok for r in convert_many(jobs, workers=2, executor="process")] == [
        False,
        False,
    ]
    assert seen == ["spawn"]


def test_free_threaded_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reads sys._is_gil_enabled when the interpreter has it."""
    import sys

    monkeypatch.setattr(sys, "_is_gil_enabled", lambda: False, raising=False)
    assert free_threaded()
    monkeypatch.setattr(sys, "_is_gil_enabled", lambda: True, raising=False)
    assert not free_threaded()


def test_concurrent_cache_writers(tmp_path: Path) -> None:
    """Many threads reading the same new file into one cache all succeed."""
    jobs = [
        (str(i), {"physical_path": SERIES, "cache_dir": tmp_path}) for i in range(8)
    ]
    assert all(r.ok for r in convert_many(jobs, workers=8, executor="thread"))
    assert not list(tmp_path.rglob("*.tmp"))


def test_cli_batch(tmp_path: Path) -> None:
    """One line per config, in order; any failure makes the exit code 1."""
    cfgs = []
    for wave in ("pi-2024", "pi-2025"):
        cfg = tmp_path / f"{wave}.toml"
        cfg.write_text(
            f'physical = "{SERIES.as_posix()}"\nphysical_instance = "{wave}"\n'
            f'output_sdmx = "{wave}.xml"\n',
            encoding="utf-8",
        )
        cfgs.append(str(cfg))
    runner = CliRunner()
    cache = tmp_path / "cache"
    args = ["batch", *cfgs, "--cache-dir", str(cache), "--executor", "thread"]
    result = runner.invoke(main, args)
    assert result.exit_code == 0, result.output
    lines = result.stdout.splitlines()
    assert lines[0].startswith("ok")
    assert lines[0].endswith("pi-2024.xml")
    assert (tmp_path / "pi-2025.xml").exists()
    assert "2 conversions (threads)." in result.stderr
    assert "2 done, 0 failed." in result.stderr
    bad = tmp_path / "bad.toml"
    bad.write_text(
        f'physical = "{(tmp_path / "nope.xml").as_posix()}"\n', encoding="utf-8"
    )
    result = runner.invoke(main, ["batch", cfgs[0], str(bad), "--executor", "thread"])
    assert result.exit_code == 1
    assert "FAIL" in result.stdout
    broken = tmp_path / "broken.toml"
    broken.write_text("colour = 1\n", encoding="utf-8")
    result = runner.invoke(main, ["batch", str(broken)])
    assert result.exit_code == 1
    assert "Unknown key" in result.stderr
    out = tmp_path / "o.xml"
    result = runner.invoke(
        main,
        [
            "convert",
            "--physical",
            str(SERIES),
            "--cache-dir",
            str(cache),
            "--output-sdmx",
            str(out),
        ],
    )
    assert result.exit_code == 0
    assert "from the cache" in result.stderr


def test_an_unexpected_error_fails_one_job_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Whatever a conversion raises, the other configs still run."""
    import ddi2sdmx

    real = ddi2sdmx.convert

    def flaky(**settings: object) -> object:
        if settings.get("physical_instance") == "pi-2024":
            raise RuntimeError("disk on fire")
        return real(**settings)  # type: ignore[arg-type]

    monkeypatch.setattr(ddi2sdmx, "convert", flaky)
    jobs = [
        (w, {"physical_path": SERIES, "physical_instance": w, "prepared": WHEN})
        for w in ("pi-2024", "pi-2025")
    ]
    results = convert_many(jobs, workers=1, executor="thread")
    assert [r.ok for r in results] == [False, True]
    assert results[0].summary == "RuntimeError: disk on fire"


@pytest.mark.parametrize(
    ("executor", "no_gil", "header"),
    [
        ("auto", False, "(auto: processes)"),
        ("auto", True, "(auto: threads, no GIL)"),
        ("process", True, "(processes)"),
    ],
)
def test_cli_batch_names_the_executor(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    executor: str,
    no_gil: bool,
    header: str,
) -> None:
    """The first line says what really runs the conversions."""
    import ddi2sdmx.batch

    monkeypatch.setattr(ddi2sdmx.batch, "free_threaded", lambda: no_gil)
    monkeypatch.setattr(ddi2sdmx.batch, "convert_many", lambda *a, **k: [])
    cfg = tmp_path / "one.toml"
    cfg.write_text(f'physical = "{SERIES.as_posix()}"\n', encoding="utf-8")
    result = CliRunner().invoke(main, ["batch", str(cfg), "--executor", executor])
    assert f"1 conversion {header}." in result.stderr


def test_a_failure_prints_its_message_once(tmp_path: Path) -> None:
    """The first line is on the FAIL line; only the rest goes to stderr."""
    bad = tmp_path / "bad.toml"
    bad.write_text(
        f'physical = "{SERIES.as_posix()}"\nphysical_instance = "pi-2026"\n',
        encoding="utf-8",
    )
    result = CliRunner().invoke(main, ["batch", str(bad), "--executor", "thread"])
    assert result.exit_code == 1
    first = "'pi-2026' is not a wave in this file"
    assert first in result.stdout
    assert first not in result.stderr
    assert "      pi-2024" in result.stderr
