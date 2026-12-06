"""Input limits and the sandboxed parser.

The sandbox tests start real child processes: they check that the caps
hold and that the child's answer comes back unchanged.
"""

from __future__ import annotations

import io
import re
import signal
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from ddi2sdmx import InputLimits, convert, sandbox
from ddi2sdmx import _json as orjson  # orjson when installed, else json
from ddi2sdmx.cli import main
from ddi2sdmx.config import load_config, read_config
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.frontends import read_document
from ddi2sdmx.limits import active, applied, check_size, count_object
from ddi2sdmx.model import decode_document, encode_document

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"
IRELAND = Path(__file__).parents[1] / "demo" / "Ireland_LFS_Series.xml"
WHEN = datetime(2026, 1, 1, tzinfo=UTC)
FIXTURES = sorted(DATA.glob("*.xml"))

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")

#: The sandbox caps memory and CPU with POSIX resource limits.
needs_posix = pytest.mark.skipif(
    not sandbox.available(), reason="the sandbox needs POSIX resource limits"
)

#: Signals a child out of CPU time dies of, and of a file over RLIMIT_FSIZE.
CPU_SIGNALS: tuple[int, ...] = ()
FILE_SIZE_SIGNAL = 0
if sys.platform != "win32":
    CPU_SIGNALS = (signal.SIGXCPU, signal.SIGKILL)
    FILE_SIZE_SIGNAL = signal.SIGXFSZ


# ---------------------------------------------------------------------------
# Limits, in process
# ---------------------------------------------------------------------------


def test_limits_must_be_positive() -> None:
    """Every limit is at least 1."""
    with pytest.raises(Ddi2SdmxError, match="max_objects must be at least 1"):
        InputLimits(max_objects=0)


def test_size_limit() -> None:
    """A file over max_bytes is refused before parsing, with its size."""
    with pytest.raises(Ddi2SdmxError, match=r"over the input limit of 0\.0 MB"):
        convert(SERIES, limits=InputLimits(max_bytes=100))


def test_object_limit_per_file(irl_xml_path: Path, lfs_xml_path: Path) -> None:
    """Reading stops past max_objects; each file is counted on its own."""
    with pytest.raises(Ddi2SdmxError, match="more than 5 DDI objects"):
        convert(SERIES, limits=InputLimits(max_objects=5))
    with applied(InputLimits(max_objects=10_000)):
        _fmt, doc = read_document(SERIES)
    assert doc.variables
    # The questionnaire gets its own count: just enough for each file.
    convert(
        lfs_xml_path,
        questionnaire_path=irl_xml_path,
        limits=InputLimits(max_objects=10_000),
    )


def test_counting_outside_a_conversion() -> None:
    """count_object works (with the defaults) even outside applied()."""
    count_object()
    assert active() == InputLimits()


def test_size_limit_boundary(tmp_path: Path) -> None:
    """A file of exactly max_bytes is read; one byte more is refused, in MB."""
    mb = 1024 * 1024
    path = tmp_path / "big.xml"
    with path.open("wb") as f:
        f.truncate(3 * mb)
    with applied(InputLimits(max_bytes=3 * mb)):
        check_size(path)
    with applied(InputLimits(max_bytes=2 * mb)), pytest.raises(Ddi2SdmxError) as exc:
        check_size(path)
    assert exc.value.message == (
        "big.xml is 3.0 MB, over the input limit of 2.0 MB. If the file is "
        "trusted, raise the limit: --max-input-mb, max_input_mb in a config "
        "file, or InputLimits(max_bytes=...) in Python."
    )
    with applied(InputLimits(max_bytes=3 * mb - 1)), pytest.raises(Ddi2SdmxError):
        check_size(path)


def test_object_limit_boundary(tmp_path: Path) -> None:
    """max_objects objects are read, one more is refused; each file restarts."""
    path = tmp_path / "small.xml"
    path.write_bytes(b"<x/>")
    with applied(InputLimits(max_objects=3)):
        for _ in range(2):
            check_size(path)
            for _ in range(3):
                count_object()
        with pytest.raises(Ddi2SdmxError) as exc:
            count_object()
    assert exc.value.message == (
        "The input has more than 3 DDI objects, over the input limit. If the "
        "file is trusted, raise the limit: --max-objects, max_objects in a "
        "config file, or InputLimits(max_objects=...) in Python."
    )


def test_counting_with_no_count_started() -> None:
    """In a fresh context, the first object counts as one, not as a crash."""
    import contextvars

    contextvars.Context().run(count_object)


def test_check_size_on_a_missing_file(tmp_path: Path) -> None:
    """A missing file is named, not a stat() traceback."""
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        check_size(tmp_path / "nope.xml")


def test_questionnaire_size_limit(
    lfs_xml_path: Path, irl_xml_path: Path, tmp_path: Path
) -> None:
    """The questionnaire is held to the same size limit."""
    padded = tmp_path / "questions.xml"
    padded.write_bytes(irl_xml_path.read_bytes() + b" " * lfs_xml_path.stat().st_size)
    with pytest.raises(Ddi2SdmxError, match=re.escape("questions.xml is")):
        convert(
            lfs_xml_path,
            questionnaire_path=padded,
            limits=InputLimits(max_bytes=lfs_xml_path.stat().st_size + 1),
        )


def test_depth_bomb_is_refused(tmp_path: Path) -> None:
    """libxml2 refuses nesting deeper than 256 (huge_tree is off)."""
    deep = tmp_path / "deep.xml"
    deep.write_text(
        '<ddi:FragmentInstance xmlns:ddi="ddi:instance:3_3">'
        + "<a>" * 300
        + "</a>" * 300
        + "</ddi:FragmentInstance>",
        encoding="utf-8",
    )
    with pytest.raises(Ddi2SdmxError):
        convert(deep)


# ---------------------------------------------------------------------------
# The sandbox
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_document_survives_the_json_round_trip(path: Path) -> None:
    """encode then decode gives back an equal document."""
    _fmt, doc = read_document(path, "en")
    back = decode_document(orjson.loads(encode_document(doc)))
    assert back == doc


@needs_posix
@pytest.mark.parametrize("path", [SERIES, DATA / "ddi_codebook25.xml"])
def test_sandboxed_output_is_identical(path: Path) -> None:
    """The sandbox changes nothing in the output, provenance included."""
    plain = convert(path, prepared=WHEN, output_prov=None)
    boxed = convert(path, prepared=WHEN, sandbox=True)
    assert boxed.sdmx_bytes == plain.sdmx_bytes
    assert boxed.stats == plain.stats


@needs_posix
def test_sandboxed_questionnaire(lfs_xml_path: Path, irl_xml_path: Path) -> None:
    """Questions read in the sandbox are the same as read in process."""
    plain = convert(lfs_xml_path, questionnaire_path=irl_xml_path, prepared=WHEN)
    boxed = convert(
        lfs_xml_path, questionnaire_path=irl_xml_path, prepared=WHEN, sandbox=True
    )
    assert boxed.sdmx_bytes == plain.sdmx_bytes


@needs_posix
def test_sandbox_errors_name_the_file_as_given(
    garbage_xml: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The child reads an absolute path, but its errors name the file as the
    caller gave it, as they do outside the sandbox."""
    monkeypatch.chdir(garbage_xml.parent)
    given = Path(garbage_xml.name)
    with pytest.raises(Ddi2SdmxError) as outside:
        convert(given)
    with pytest.raises(Ddi2SdmxError) as inside:
        convert(given, sandbox=True)
    assert inside.value.message == outside.value.message
    assert str(garbage_xml.parent) not in inside.value.message


@needs_posix
def test_sandbox_passes_refusals_on(tmp_path: Path, garbage_xml: Path) -> None:
    """Limits and parse errors in the child come back as Ddi2SdmxError."""
    with pytest.raises(Ddi2SdmxError, match="more than 5 DDI objects"):
        convert(SERIES, sandbox=True, limits=InputLimits(max_objects=5))
    with pytest.raises(Ddi2SdmxError, match=r"valid XML|not a DDI"):
        convert(garbage_xml, sandbox=True)


@needs_posix
def test_sandbox_memory_cap(tmp_path: Path) -> None:
    """A label needing more memory than the cap: the child fails cleanly."""
    text = SERIES.read_text(encoding="utf-8")
    start = text.index("<r:Content")
    start = text.index(">", start) + 1
    big = tmp_path / "big_label.xml"
    big.write_text(text[:start] + "x" * 8_000_000 + text[start:], encoding="utf-8")
    convert(big, sandbox=True)  # fine with the default 4 GB
    message = "memory limit of 1 MB" if sys.platform == "linux" else "."
    with pytest.raises(Ddi2SdmxError, match=message):
        convert(big, sandbox=True, limits=InputLimits(memory_mb=1))


@needs_posix
@pytest.mark.slow
@pytest.mark.skipif(not IRELAND.exists(), reason="needs the 66 MB demo file")
def test_sandbox_cpu_cap(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A file that needs far more than 1 s of CPU is stopped at 1 s.

    The Irish series alone needs about 2 s with lxml, which a fast machine
    can bring under 1 s; four copies of its fragments need about 8 s, more
    than any runner can do in the cap.
    """
    monkeypatch.setenv("DDI2SDMX_CORE", "off")  # the child inherits it
    data = IRELAND.read_bytes()
    first = data.index(b"<Fragment ")
    last = data.rindex(b"</ddi:FragmentInstance>")
    big = tmp_path / "four_series.xml"
    big.write_bytes(data[:first] + data[first:last] * 4 + data[last:])
    with pytest.raises(Ddi2SdmxError, match="1 s of CPU time"):
        convert(big, sandbox=True, limits=InputLimits(cpu_seconds=1))


@needs_posix
def test_sandbox_cannot_write_files(monkeypatch: pytest.MonkeyPatch) -> None:
    """The child cannot create files (RLIMIT_FSIZE is 0)."""
    probe = (
        "import resource, sys\n"
        "from ddi2sdmx.limits import InputLimits\n"
        "from ddi2sdmx.sandbox import apply_caps\n"
        "apply_caps(InputLimits())\n"
        "try:\n"
        "    with open('x', 'w') as f: f.write('data')\n"
        "    print('wrote')\n"
        "except OSError as e:\n"
        "    print('refused', e.errno)\n"
    )
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as scratch:
        done = subprocess.run(  # noqa: S603 - our own interpreter, fixed code
            [sys.executable, "-I", "-c", probe],
            capture_output=True,
            cwd=scratch,
            check=False,
        )
        written = Path(scratch, "x")
        assert not written.exists() or written.stat().st_size == 0
        assert os.listdir(scratch) in ([], ["x"])
    # SIGXFSZ kills the child, or the write fails with EFBIG.
    assert done.returncode == -FILE_SIZE_SIGNAL or b"refused" in done.stdout


def _completed(code: int, out: bytes = b"", err: bytes = b"") -> Any:  # noqa: ANN401
    return subprocess.CompletedProcess(["x"], code, out, err)


@pytest.mark.parametrize(
    ("done", "message"),
    [
        *[
            (
                _completed(-sig),
                "after using its 600 s of CPU time. If the file is trusted, "
                "raise the limit: --sandbox-cpu-seconds, sandbox_cpu_seconds",
            )
            for sig in CPU_SIGNALS
        ],
        pytest.param(
            _completed(-signal.SIGSEGV),
            "stopped by signal SIGSEGV, most likely at its memory limit of 4096 MB"
            ". If the file is trusted, raise the limit: --sandbox-memory-mb",
            marks=needs_posix,
        ),
        (_completed(-signal.SIGTERM), r"stopped by signal SIGTERM\.$"),
        (_completed(1, b"", b"Traceback\nImportError: boom"), "failed: ImportError"),
        (_completed(1), r"failed \(exit code 1\)"),
        (_completed(0, b"[1, 2]"), "something unexpected"),
        (_completed(3, b"{}"), "The input was refused"),
    ],
)
def test_parent_reads_every_kind_of_failure(done: Any, message: str) -> None:  # noqa: ANN401
    """Crashes, signals and odd output all become one clear error."""
    with pytest.raises(Ddi2SdmxError, match=message):
        sandbox.read_answer(done, InputLimits())


def test_parent_rejects_data_that_does_not_fit() -> None:
    """A child answer that does not fit the model is refused."""
    with pytest.raises(Ddi2SdmxError, match="does not fit the model"):
        decode_document({"variables": [{"evil": 1}]})


@needs_posix
def test_wall_clock_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """A child that hangs is stopped after twice its CPU time plus 30 s."""

    def hang(*_args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        raise subprocess.TimeoutExpired("x", kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", hang)
    with pytest.raises(Ddi2SdmxError, match="within 32 s"):
        convert(SERIES, sandbox=True, limits=InputLimits(cpu_seconds=1))


@pytest.mark.parametrize(
    ("raised", "message"),
    [
        (Ddi2SdmxError("no"), "no"),
        (MemoryError(), "memory limit"),
        (RuntimeError("odd"), "Could not read the input: odd"),
        # The cap can strike while importing a module.
        (OSError(12, "Cannot allocate memory"), "memory limit of ? MB"),
    ],
)
def test_child_reports_errors_as_json(
    monkeypatch: pytest.MonkeyPatch, raised: BaseException, message: str
) -> None:
    """The child turns every failure into {"error": ...} and exit code 3."""

    def fail(_request: dict[str, Any]) -> dict[str, Any]:
        raise raised

    out = io.BytesIO()
    monkeypatch.setattr(sandbox, "run_child", fail)
    monkeypatch.setattr(
        sys, "stdin", io.TextIOWrapper(io.BytesIO(b"{}"), encoding="utf-8")
    )
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="utf-8"))
    assert sandbox.child_main() == 3
    sys.stdout.flush()
    assert message in orjson.loads(out.getvalue())["error"]


def test_memory_cap_check_without_a_request() -> None:
    """A request that never arrived is not blamed on memory."""
    assert not sandbox.at_memory_cap({})


@pytest.mark.skipif(sys.platform != "linux", reason="reads /proc/self/status")
def test_memory_cap_check() -> None:
    """Near the cap is memory; far below it is not."""
    assert sandbox.at_memory_cap({"limits": {"memory_mb": 1}})
    assert not sandbox.at_memory_cap({"limits": {"memory_mb": 10**9}})


def _main_with(
    monkeypatch: pytest.MonkeyPatch, request: dict[str, Any]
) -> tuple[int, Any]:
    out = io.BytesIO()
    monkeypatch.setattr(sandbox, "apply_caps", lambda _limits: None)
    monkeypatch.setattr(
        sys,
        "stdin",
        io.TextIOWrapper(io.BytesIO(orjson.dumps(request)), encoding="utf-8"),
    )
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="utf-8"))
    code = sandbox.child_main()
    sys.stdout.flush()
    return code, orjson.loads(out.getvalue())


def test_child_main_answers_and_blames_memory(monkeypatch: pytest.MonkeyPatch) -> None:
    """main() sends the document back; a refusal at the memory cap says so."""
    limits = {"max_bytes": 10**9, "max_objects": 10**7, "cpu_seconds": 1}
    request = {"task": "document", "path": str(SERIES), "lang": "en"}
    code, answer = _main_with(
        monkeypatch, {**request, "limits": {**limits, "memory_mb": 10**9}}
    )
    assert code == 0
    assert answer["document"]["variables"]
    if sys.platform == "linux":
        code, answer = _main_with(
            monkeypatch,
            {**request, "path": "/nope.xml", "limits": {**limits, "memory_mb": 1}},
        )
        assert code == 3
        assert "memory limit of 1 MB" in answer["error"]


def test_child_in_process(monkeypatch: pytest.MonkeyPatch, irl_xml_path: Path) -> None:
    """Both child tasks, run in this process (caps switched off)."""
    monkeypatch.setattr(sandbox, "apply_caps", lambda _limits: None)
    limits = {
        "max_bytes": 10**9,
        "max_objects": 10**7,
        "memory_mb": 1,
        "cpu_seconds": 1,
    }
    doc = sandbox.run_child(
        {"task": "document", "path": str(SERIES), "lang": "en", "limits": limits}
    )
    assert doc["format"]["frontend"] == "ddi-lifecycle"
    questions = sandbox.run_child(
        {
            "task": "questionnaire",
            "path": str(irl_xml_path),
            "lang": "en",
            "needed": [],
            "limits": limits,
        }
    )
    assert questions == {"questions": {}}


# ---------------------------------------------------------------------------
# Config and command line
# ---------------------------------------------------------------------------


def test_config_keys(tmp_path: Path) -> None:
    """Limit keys become InputLimits; sandbox passes straight through."""
    cfg = tmp_path / "c.toml"
    cfg.write_text(
        f'physical = "{SERIES.as_posix()}"\nsandbox = true\n'
        "max_input_mb = 1\nmax_objects = 500\n"
        "sandbox_memory_mb = 2048\nsandbox_cpu_seconds = 60\n",
        encoding="utf-8",
    )
    kwargs = load_config(cfg)
    assert kwargs["sandbox"] is True
    assert kwargs["limits"] == InputLimits(
        max_bytes=1024 * 1024, max_objects=500, memory_mb=2048, cpu_seconds=60
    )
    cfg.write_text(f'physical = "{SERIES.as_posix()}"\n', encoding="utf-8")
    assert "limits" not in load_config(cfg)
    cfg.write_text("max_objects = 0\n", encoding="utf-8")
    with pytest.raises(Ddi2SdmxError, match="a whole number of at least 1"):
        read_config(cfg)


@needs_posix
def test_cli_sandbox_and_size(tmp_path: Path) -> None:
    """--sandbox converts; --max-input-mb refuses a larger file."""
    runner = CliRunner()
    out = tmp_path / "out.xml"
    args = ["convert", "--physical", str(SERIES), "--output-sdmx", str(out)]
    result = runner.invoke(main, [*args, "--sandbox", "--prepared", WHEN.isoformat()])
    assert result.exit_code == 0, result.output
    assert out.read_bytes() == convert(SERIES, prepared=WHEN).sdmx_bytes

    big = tmp_path / "big.xml"
    big.write_bytes(SERIES.read_bytes() + b" " * 1024 * 1024)
    result = runner.invoke(
        main, ["convert", "--physical", str(big), "--max-input-mb", "1"]
    )
    assert result.exit_code == 1
    assert "over the input limit of 1.0 MB" in result.stderr


@pytest.mark.parametrize("command", ["convert", "inspect"])
def test_cli_limit_options(command: str) -> None:
    """Every limit has an option on both commands, at least 1."""
    runner = CliRunner()
    target = ["--physical", str(SERIES)] if command == "convert" else [str(SERIES)]
    result = runner.invoke(main, [command, *target, "--max-objects", "3"])
    assert result.exit_code == 1
    assert "more than 3 DDI objects" in result.stderr
    assert "raise the limit: --max-objects," in result.stderr
    result = runner.invoke(main, [command, *target, "--max-input-mb", "0"])
    assert result.exit_code == 2
    for option in ("--sandbox-memory-mb", "--sandbox-cpu-seconds"):
        result = runner.invoke(main, [command, *target, option, "512"])
        assert result.exit_code == 0, result.output


@needs_posix
def test_inspect_in_the_sandbox(tmp_path: Path) -> None:
    """inspect --sandbox reads as inspect does, within the sandbox's caps."""
    runner = CliRunner()
    plain = runner.invoke(main, ["inspect", str(SERIES), "--json"])
    boxed = runner.invoke(main, ["inspect", str(SERIES), "--json", "--sandbox"])
    assert boxed.exit_code == 0, boxed.output
    assert boxed.stdout == plain.stdout
    text = SERIES.read_text(encoding="utf-8")
    start = text.index(">", text.index("<r:Content")) + 1
    big = tmp_path / "big_label.xml"
    big.write_text(text[:start] + "x" * 8_000_000 + text[start:], encoding="utf-8")
    args = ["inspect", str(big), "--sandbox", "--sandbox-memory-mb", "1"]
    result = runner.invoke(main, args)
    assert result.exit_code == 1
    if sys.platform == "linux":
        assert "raise the limit: --sandbox-memory-mb" in result.stderr
