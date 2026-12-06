"""Read untrusted DDI files in a separate, capped process.

With ``convert(..., sandbox=True)`` (or ``--sandbox``) the XML parser
runs in a child Python process that:

- can use at most :attr:`~ddi2sdmx.limits.InputLimits.memory_mb` of
  address space and :attr:`~ddi2sdmx.limits.InputLimits.cpu_seconds` of
  CPU time (POSIX ``setrlimit``);
- cannot write a byte to any file (``RLIMIT_FSIZE`` 0; it could still
  create an empty one), write core dumps or open more than a few file
  descriptors;
- starts isolated (``python -I``): no ``PYTHON*`` variables, no user
  site-packages, nothing imported from the current folder.

The child sends back plain JSON, rebuilt here into the model's
dataclasses by their constructors only, never with ``pickle``: even a
parser exploited by a hostile file cannot run code in the parent that
way. A crash, a limit hit or bad output is reported as a
:class:`~ddi2sdmx.exceptions.Ddi2SdmxError`.

The caps need POSIX (Linux, macOS). Elsewhere ``sandbox=True`` raises.

---

Lit les fichiers DDI non fiables dans un processus séparé, limité en
mémoire, en temps de calcul et en fichiers, qui renvoie du JSON simple.
"""

from __future__ import annotations

import errno
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ddi2sdmx import _json
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import InputLimits, raise_hint
from ddi2sdmx.model import DdiDocument, QuestionItem, StudyText, decode_document

if TYPE_CHECKING:
    from ddi2sdmx.frontends.lifecycle_study import StudyResult

__all__ = [
    "available",
    "input_errors",
    "read_document",
    "read_questionnaire",
    "read_study",
]

#: The exit code the child uses for a :class:`Ddi2SdmxError`.
_REFUSED = 3

_CPU_HINT = raise_hint("--sandbox-cpu-seconds", "sandbox_cpu_seconds", "cpu_seconds")
_MEMORY_HINT = raise_hint("--sandbox-memory-mb", "sandbox_memory_mb", "memory_mb")

#: Signals that mean the child ran out of CPU time: the soft limit sends
#: SIGXCPU, the hard one SIGKILL. POSIX only; the sandbox needs POSIX.
_CPU_SIGNALS: frozenset[int]
#: Signals a child gets when its stack or heap cannot grow past the
#: memory cap: SIGSEGV from the stack, SIGABRT from a failed allocation.
_MEMORY_SIGNALS: frozenset[int]
if sys.platform == "win32":  # pragma: no cover - the sandbox needs POSIX
    _CPU_SIGNALS = frozenset()
    _MEMORY_SIGNALS = frozenset()
else:
    _CPU_SIGNALS = frozenset({signal.SIGXCPU, signal.SIGKILL})
    _MEMORY_SIGNALS = frozenset({signal.SIGSEGV, signal.SIGABRT, signal.SIGBUS})


def available() -> bool:
    """``True`` where the sandbox can cap memory and CPU (POSIX)."""
    try:
        import resource  # noqa: F401
    except ImportError:  # pragma: no cover - Windows
        return False
    return True


def read_document(
    path: Path, lang: str | None, limits: InputLimits
) -> tuple[Any, DdiDocument]:
    """Like :func:`ddi2sdmx.frontends.read_document`, in the sandbox.

    Returns:
        The :class:`~ddi2sdmx.frontends.InputFormat` and the document.

    Raises:
        Ddi2SdmxError: If the file is refused, a limit is hit, or the
            child fails.
    """
    from ddi2sdmx.frontends import InputFormat

    answer = _run({"task": "document", "lang": lang}, path, limits)
    fmt = answer["format"]
    return InputFormat(fmt["frontend"], fmt["version"], fmt["label"]), decode_document(
        answer["document"]
    )


def input_errors(path: Path, limits: InputLimits) -> list[str]:
    """Like :func:`ddi2sdmx.input_validation.input_errors`, in the sandbox.

    Raises:
        Ddi2SdmxError: As :func:`read_document`.
    """
    answer = _run({"task": "validate_input"}, path, limits)
    return [str(e) for e in answer["errors"]]


def read_questionnaire(
    path: Path, needed: set[str], lang: str | None, limits: InputLimits
) -> dict[str, QuestionItem]:
    """Read QuestionItems from a DDI-L questionnaire, in the sandbox.

    Raises:
        Ddi2SdmxError: As :func:`read_document`.
    """
    answer = _run(
        {"task": "questionnaire", "lang": lang, "needed": sorted(needed)},
        path,
        limits,
    )
    return {key: QuestionItem(**value) for key, value in answer["questions"].items()}


def read_study(
    path: Path, version: str, wave: tuple[str, str] | None, limits: InputLimits
) -> StudyResult:
    """Read the study documentation of a DDI-L file, in the sandbox.

    Like :func:`ddi2sdmx.frontends.lifecycle_study.read_lifecycle_study`.

    Raises:
        Ddi2SdmxError: As :func:`read_document`.
    """
    from ddi2sdmx.frontends.lifecycle_study import StudyResult

    answer = _run(
        {"task": "study", "version": version, "wave": list(wave) if wave else None},
        path,
        limits,
    )
    study = answer["study"]
    return StudyResult(
        [
            StudyText(str(p), str(la), str(te), int(li))
            for p, la, te, li in study["texts"]
        ],
        str(study["source"]),
        [str(note) for note in study["notes"]],
    )


# ---------------------------------------------------------------------------
# Parent side
# ---------------------------------------------------------------------------


def _run(request: dict[str, Any], path: Path, limits: InputLimits) -> dict[str, Any]:
    """Run ``request`` on ``path`` in a capped child; return its answer.

    The child runs in an empty folder, so it gets the absolute path; its
    errors name the file as the caller gave it.
    """
    if not available():  # pragma: no cover - Windows
        raise Ddi2SdmxError("The sandbox needs a POSIX system (Linux or macOS).")
    request["path"] = str(path.resolve())
    request["limits"] = {
        "max_bytes": limits.max_bytes,
        "max_objects": limits.max_objects,
        "memory_mb": limits.memory_mb,
        "cpu_seconds": limits.cpu_seconds,
    }
    # Wall-clock guard on top of the CPU cap, for a child stuck waiting.
    timeout = limits.cpu_seconds * 2 + 30
    with tempfile.TemporaryDirectory(prefix="ddi2sdmx-sandbox-") as scratch:
        try:
            done = subprocess.run(
                [sys.executable, "-I", "-m", "ddi2sdmx.sandbox"],
                input=_json.dumps(request),
                capture_output=True,
                timeout=timeout,
                cwd=scratch,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise Ddi2SdmxError(
                f"The sandboxed parser did not finish within {timeout} s."
            ) from None
    try:
        return read_answer(done, limits)
    except Ddi2SdmxError as exc:
        given = exc.message.replace(request["path"], str(path))
        raise Ddi2SdmxError(given) from None


def read_answer(
    done: subprocess.CompletedProcess[bytes], limits: InputLimits
) -> dict[str, Any]:
    code = done.returncode
    if code < 0:
        sig = -code
        if sig in _CPU_SIGNALS:
            raise Ddi2SdmxError(
                f"The sandboxed parser was stopped after using its "
                f"{limits.cpu_seconds} s of CPU time. " + _CPU_HINT
            )
        name = signal.Signals(sig).name
        if sig in _MEMORY_SIGNALS:
            # A stack or heap that cannot grow past the cap ends this way,
            # before the parser can say so itself.
            raise Ddi2SdmxError(
                f"The sandboxed parser was stopped by signal {name}, most "
                f"likely at its memory limit of {limits.memory_mb} MB. " + _MEMORY_HINT
            )
        raise Ddi2SdmxError(f"The sandboxed parser was stopped by signal {name}.")
    try:
        answer = _json.loads(done.stdout)
    except _json.JSONDecodeError:
        tail = done.stderr.decode("utf-8", "replace").strip().splitlines()[-1:]
        raise Ddi2SdmxError(
            "The sandboxed parser failed"
            + (f": {tail[0]}" if tail else f" (exit code {code}).")
        ) from None
    if not isinstance(answer, dict):
        raise Ddi2SdmxError("The sandboxed parser sent back something unexpected.")
    if code == _REFUSED or "error" in answer:
        raise Ddi2SdmxError(str(answer.get("error", "The input was refused.")))
    checked: dict[str, Any] = answer
    return checked


# ---------------------------------------------------------------------------
# Child side
# ---------------------------------------------------------------------------


def apply_caps(limits: InputLimits) -> None:  # pragma: no cover - child only
    """Apply the caps to this process. Tested through real child processes."""
    if sys.platform == "win32":
        raise Ddi2SdmxError("The sandbox needs POSIX resource limits.")
    import resource

    mb = 1024 * 1024
    caps = {
        "RLIMIT_AS": limits.memory_mb * mb,
        "RLIMIT_CPU": limits.cpu_seconds,
        "RLIMIT_FSIZE": 0,
        "RLIMIT_CORE": 0,
    }
    for name, value in caps.items():
        which = getattr(resource, name)
        _soft, hard = resource.getrlimit(which)
        if hard != resource.RLIM_INFINITY:
            value = min(value, hard)
        resource.setrlimit(which, (value, hard))
    # Room for the input file and what lxml opens, no more.
    _soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(32, hard), hard))


def run_child(request: dict[str, Any]) -> dict[str, Any]:
    # Import everything before the caps, so imports need no more files.
    from ddi2sdmx import frontends
    from ddi2sdmx.frontends.lifecycle_study import read_lifecycle_study
    from ddi2sdmx.input_validation import input_errors as check_input
    from ddi2sdmx.limits import applied, check_size
    from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
    from ddi2sdmx.parser.question import parse_questionnaire

    limits = InputLimits(**request["limits"])
    path = Path(request["path"])
    apply_caps(limits)
    with applied(limits):
        if request["task"] == "validate_input":
            return {"errors": check_input(path)}
        if request["task"] == "document":
            fmt, doc = frontends.read_document(path, request["lang"])
            return {
                "format": {
                    "frontend": fmt.frontend,
                    "version": fmt.version,
                    "label": fmt.label,
                },
                "document": doc,
            }
        check_size(path)
        if request["task"] == "study":
            wave = request["wave"]
            found = read_lifecycle_study(
                path, request["version"], (wave[0], wave[1]) if wave else None
            )
            return {
                "study": {
                    "texts": [[t.path, t.lang, t.text, t.line] for t in found.texts],
                    "source": found.source,
                    "notes": found.notes,
                }
            }
        ns = build_ns(detect_ddi_version(path))
        questions = parse_questionnaire(
            path, ns, set(request["needed"]), request["lang"]
        )
        return {"questions": questions}


def at_memory_cap(request: dict[str, Any]) -> bool:
    """Did this process come within 64 MB of its memory cap? Linux only.

    libxml2 reports a failed allocation as an "unknown error"; this tells
    that case apart from a malformed file.
    """
    # Bytes, not text: decoding could import a codec module, and at the cap
    # that import fails (Python 3.15 no longer loads the ascii codec early).
    try:
        cap_mb = int(request["limits"]["memory_mb"])
        status = Path("/proc/self/status").read_bytes()
    except MemoryError:  # pragma: no cover - only at a cap this tight
        return True
    except (KeyError, TypeError, ValueError, OSError):
        return False
    for line in status.splitlines():
        if line.startswith(b"VmPeak:"):
            return int(line.split()[1]) // 1024 + 64 >= cap_mb
    return False  # pragma: no cover - every Linux kernel reports VmPeak


def _memory_message(request: dict[str, Any]) -> str:
    cap = request.get("limits", {}).get("memory_mb", "?")
    return f"The sandboxed parser reached its memory limit of {cap} MB. " + _MEMORY_HINT


def child_main() -> int:
    """Entry point of the child: JSON request on stdin, JSON answer out."""
    out = sys.stdout.buffer
    request: dict[str, Any] = {}
    try:
        request = _json.loads(sys.stdin.buffer.read())
        answer = run_child(request)
    except Ddi2SdmxError as exc:
        message = _memory_message(request) if at_memory_cap(request) else exc.message
        out.write(_json.dumps({"error": message}))
        return _REFUSED
    except MemoryError:
        out.write(_json.dumps({"error": _memory_message(request)}))
        return _REFUSED
    except Exception as exc:
        # The cap can strike anywhere, an import included (ENOMEM).
        if getattr(exc, "errno", None) == errno.ENOMEM or at_memory_cap(request):
            message = _memory_message(request)
        else:
            message = f"Could not read the input: {exc}"
        out.write(_json.dumps({"error": message}))
        return _REFUSED
    out.write(_json.dumps(answer))
    return 0


if __name__ == "__main__":  # pragma: no cover - runs in the child process
    sys.exit(child_main())
