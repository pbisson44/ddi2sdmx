"""Many conversions at once, and none done twice.

**Incremental.** Reading the DDI file is most of a conversion (about 90%
of it for the 66 MB demo series). With ``cache_dir``, :func:`cached_read`
keeps each document read under a key made of the BLAKE3 hash of the input
bytes, the reading settings, the input limits and the ddi2sdmx version.
Changing the dimensions, the other languages written or the output
format then reuses the document; changing the first language, or a single
byte of the input, reads it again.
Cached documents are rebuilt through the model's constructors only
(:func:`~ddi2sdmx.model.decode_document`), so a tampered cache cannot run
code; one that does not fit the model is read again.

**Parallel.** :func:`convert_many` runs conversions side by side and
returns their results in the order given; one failing input does not
stop the others. When the GIL is off it uses threads; otherwise separate
processes, started fresh (``spawn``) on every system as on Windows and
macOS: a forked one would copy a parent whose other threads may hold
locks. The check is made at run time, not on the interpreter build:
on a free-threaded Python (3.13t and later), lxml, which has not yet
declared that it runs safely without the GIL, turns it back on when it is
imported, so processes are used unless ``-X gil=0`` (or ``PYTHON_GIL=0``)
forces it off, at your own risk. ``scripts/free_threaded_check.py``
checks both ways.

---

Plusieurs conversions à la fois, et aucune faite deux fois : cache des
documents lus par empreinte de contenu, exécution parallèle.
"""

from __future__ import annotations

import multiprocessing
import os
import sys
import tempfile
import time
from collections.abc import Sequence
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import blake3

from ddi2sdmx import _json
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import InputLimits
from ddi2sdmx.model import DdiDocument, decode_document

__all__ = ["BatchResult", "cache_key", "cached_read", "convert_many", "free_threaded"]


def free_threaded() -> bool:
    """``True`` on a Python running without the GIL."""
    check = getattr(sys, "_is_gil_enabled", None)
    return check is not None and not check()


def cache_key(
    path: Path, lang: str | None, limits: InputLimits, sandbox: bool = False
) -> str:
    """The key of one read: input bytes, settings, limits and version."""
    from ddi2sdmx._version import __version__

    digest = blake3.blake3()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    settings = {
        "lang": lang,
        "limits": [limits.max_bytes, limits.max_objects],
        "sandbox": sandbox,
        "version": __version__,
    }
    digest.update(_json.dumps(settings, sort_keys=True))
    return digest.hexdigest()


def cached_read(
    path: Path,
    lang: str | None,
    limits: InputLimits,
    cache_dir: Path,
    sandbox: bool = False,
) -> tuple[Any, DdiDocument, bool]:
    """Read a DDI file, or take it from the cache.

    Returns:
        The input format, the document, and whether it came from the
        cache.
    """
    from ddi2sdmx import sandbox as sandboxed
    from ddi2sdmx.frontends import InputFormat, read_document
    from ddi2sdmx.limits import applied, check_size
    from ddi2sdmx.model import encode_document

    with applied(limits):
        check_size(path)  # before hashing a file too large to read
    key = cache_key(path, lang, limits, sandbox)
    entry = cache_dir / key[:2] / f"{key}.json"
    if entry.exists():
        try:
            saved = _json.loads(entry.read_bytes())
            fmt = InputFormat(**saved["format"])
            return fmt, decode_document(saved["document"]), True
        except (OSError, Ddi2SdmxError, _json.JSONDecodeError, KeyError, TypeError):
            # Unreadable, or being replaced by another writer (Windows
            # refuses to open it then): read the file again.
            pass
    if sandbox:
        fmt, doc = sandboxed.read_document(path, lang, limits)
    else:
        with applied(limits):
            fmt, doc = read_document(path, lang)
    entry.parent.mkdir(parents=True, exist_ok=True)
    payload = (
        b'{"format":'
        + _json.dumps(
            {"frontend": fmt.frontend, "version": fmt.version, "label": fmt.label}
        )
        + b',"document":'
        + encode_document(doc)
        + b"}"
    )
    # A file of its own per writer, then an atomic rename: concurrent
    # writers (threads or processes) never see half a file.
    with tempfile.NamedTemporaryFile(
        dir=entry.parent, suffix=".tmp", delete=False
    ) as fh:
        fh.write(payload)
    try:
        Path(fh.name).replace(entry)
    except PermissionError:
        # Windows will not replace a file another reader or writer has open.
        # That entry holds the same document: keep it, and drop this copy.
        Path(fh.name).unlink(missing_ok=True)
    return fmt, doc, False


@dataclass(frozen=True, slots=True)
class BatchResult:
    """One conversion of a batch.

    Attributes:
        name: What the job was called (its config file, by default).
        ok: Whether it succeeded.
        seconds: How long it took.
        summary: The conversion summary, or the error message.
        output: The SDMX file written, if any.
    """

    name: str
    ok: bool
    seconds: float
    summary: str
    output: str | None = None


def _run(name: str, settings: dict[str, Any]) -> BatchResult:
    from ddi2sdmx import convert

    start = time.perf_counter()
    try:
        result = convert(**settings)
    except Ddi2SdmxError as exc:
        return BatchResult(name, False, time.perf_counter() - start, exc.message)
    except Exception as exc:  # one config must not stop the others
        return BatchResult(
            name, False, time.perf_counter() - start, f"{type(exc).__name__}: {exc}"
        )
    out = settings.get("output_sdmx")
    return BatchResult(
        name,
        True,
        time.perf_counter() - start,
        str(result.stats),
        str(out) if out else None,
    )


def convert_many(
    jobs: Sequence[tuple[str, dict[str, Any]]],
    workers: int | None = None,
    executor: str = "auto",
) -> list[BatchResult]:
    """Run conversions in parallel; results in the order of ``jobs``.

    Args:
        jobs: ``(name, convert keyword arguments)`` pairs.
        workers: How many at once; by default the number of CPUs.
        executor: ``"auto"`` (threads without the GIL, else processes),
            ``"thread"`` or ``"process"``.

    ---

    Lance des conversions en parallèle ; résultats dans l'ordre donné.
    """
    if executor not in ("auto", "thread", "process"):
        raise Ddi2SdmxError("executor must be auto, thread or process.")
    if not jobs:
        return []
    count = min(len(jobs), workers or os.cpu_count() or 1)
    use_threads = executor == "thread" or (executor == "auto" and free_threaded())
    pool: Executor
    if use_threads or count == 1:
        pool = ThreadPoolExecutor(max_workers=count)
    else:
        pool = ProcessPoolExecutor(
            max_workers=count, mp_context=multiprocessing.get_context("spawn")
        )
    with pool:
        futures = [pool.submit(_run, name, settings) for name, settings in jobs]
        return [f.result() for f in futures]
