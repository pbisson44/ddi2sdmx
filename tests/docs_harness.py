"""Run the code on a documentation page, as a reader would.

Every fenced block on a page is accounted for:

- ``bash`` and ``console`` blocks run their ``ddi2sdmx`` commands, in
  order, through Click's test runner. A ``console`` block's output must
  match the text after each ``$`` line. ``export NAME=VALUE`` and
  ``NAME=VALUE ddi2sdmx ...`` set environment variables, ``> FILE`` writes
  a command's output to a file, and ``cd``, ``mkdir``, ``cp`` and
  ``unset`` work as in a shell.
- ``python`` blocks run, in order, in one namespace.
- A ``toml`` or ``csv`` block with ``title="FILE"`` is written to that file.
- A block after an "Expected output:" line, or marked ``output``, must
  match the output of the block before it. A block marked ``excerpt FILE``
  must appear, line for line, in that file: one an earlier block wrote,
  else one in the repository.
- ``mermaid`` blocks are diagrams, not code.
- Anything else is refused until it is marked, and a block that cannot run
  says why (``skip REASON``). A skipped block is still checked as far as it
  can be: Python compiles and its ``ddi2sdmx`` imports work, every
  ``ddi2sdmx`` command and option exists, other shell commands pass
  ``bash -n`` and the repository paths they name exist, and TOML parses.

Expected text matches with runs of spaces collapsed and blank lines
dropped; a ``...`` line stands for any lines, and ``...`` inside a line for
any text. On Windows, backslashes on both sides read as ``/``.

Markers go on the lines just above a block, as HTML comments, which the
sites do not show:

- ``<!-- docs-test: skip REASON -->``: not run, for the reason given.
- ``<!-- docs-test: exit N -->``: each command must exit with ``N``.
- ``<!-- docs-test: needs MODULE -->``: the rest of the page is skipped
  when ``MODULE`` (an optional extra) is not installed.
- ``<!-- docs-test: output -->``: this block shows the previous output.
- ``<!-- docs-test: excerpt FILE -->``: this block is taken from ``FILE``.
  Each paragraph of the block (they are separated by blank lines) appears
  in ``FILE``, its lines in that order, ``...`` standing for any lines or
  text, and an XML element written ``<tag ...>...</tag>`` on one line
  standing for the whole element, however many lines it takes.
  Paragraphs are checked one by one: Turtle, say, is in no fixed order.
  A block that shows a file before the page writes it is checked at the
  end of the page.
- ``<!-- docs-test: env NAME=VALUE -->``: set before the block runs, for
  what a reader types that a test cannot (a password read from the
  keyboard).
- ``<!-- docs-test: warns TEXT -->``: this Python block warns, with a
  message holding ``TEXT``, as the page says. Any other warning fails the
  block, as everywhere in the tests.
- ``<!-- docs-test: shell -->``: a shell script, run by ``bash`` with this
  environment's ``ddi2sdmx`` first on the ``PATH``. Where there is no
  POSIX shell (Windows), it is checked as a skipped block is, and the
  output shown after it is left to the systems that run it.
- ``<!-- docs-test: registry FILE -->``: from this block on, the example
  registries hold the structures in ``FILE``, written earlier on the page.
  Until then they hold nothing. They answer a submission as FMR does, one
  ``Success`` line per artefact.

Anywhere on a page:

- ``<!-- docs-test: given NAME SOURCE -->``: the page's folder holds a
  copy of ``SOURCE`` (a path in the repository) as ``NAME``, so the page
  can name a file the way a reader's own would be named.
- ``<!-- docs-test: skip-page REASON -->``: the page is not run.

Pages run in a fresh folder where ``ddi2sdmx demo --with-inputs`` has run,
at a fixed time, with a fake registry answering the ``example.org`` hosts
the pages use (:class:`tests.helpers.FakeRegistry`). Where the sandbox
cannot run (Windows), the rest of a page is skipped from its first block
that uses it.

---

Exécute le code d'une page de documentation comme le ferait un lecteur :
chaque bloc tourne, montre une sortie vérifiée, ou dit pourquoi il ne
tourne pas.
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import click
import httpx
import pytest
from click.testing import CliRunner
from lxml import etree

from tests.helpers import FMR_OK, FakeRegistry

ROOT = Path(__file__).resolve().parents[1]

#: A block that reads a file in the sandbox, which needs POSIX.
SANDBOX = re.compile(r"--sandbox\b|sandbox=True")

#: 2026-10-27T12:00:00Z: the time every page's output is written at.
EPOCH = "1793102400"

#: The line that introduces a block showing the output before it.
EXPECTED = {"en": "Expected output:", "fr": "Sortie attendue :"}

#: Languages that are pictures, not code.
PICTURES = {"mermaid"}

#: The registries the pages talk to; the fake registry answers them.
EXAMPLE_HOSTS = {"fmr.example.org", "nsi.example.org", "transfer.example.org"}

_FENCE = re.compile(r"^(?P<indent> *)```(?P<lang>[\w-]*)(?P<info>.*)$")
_MARKER = re.compile(r"^<!-- docs-test: (?P<what>[\w-]+)(?: (?P<arg>.+?))? -->$")
_TITLE = re.compile(r'title="(?P<name>[^"]+)"')
_ASSIGN = re.compile(r"^[A-Z_][A-Z0-9_]*=")
_NAME = re.compile(r"^[A-Z_][A-Z0-9_]*$")


@dataclass
class Block:
    """One fenced code block, with the markers on the lines above it."""

    lang: str
    body: str
    line: int
    title: str = ""
    skip: str = ""
    exit_code: int = 0
    needs: str = ""
    output: bool = False
    excerpt: str = ""
    env: dict[str, str] = field(default_factory=dict)
    registry: str = ""
    shell: bool = False
    warns: str = ""


def _apply_marker(block: Block, what: str, arg: str, where: str) -> None:
    if what == "skip":
        assert arg, f"{where}: say why it is skipped: docs-test: skip REASON"
        block.skip = arg
    elif what == "exit":
        block.exit_code = int(arg or 0)
    elif what == "needs":
        block.needs = arg
    elif what == "output":
        block.output = True
    elif what == "excerpt":
        assert arg, f"{where}: name the file: docs-test: excerpt FILE"
        block.excerpt = arg
    elif what == "env":
        name, _, value = arg.partition("=")
        assert _ASSIGN.match(arg), f"{where}: docs-test: env NAME=VALUE"
        block.env[name] = value
    elif what == "shell":
        block.shell = True
    elif what == "warns":
        assert arg, f"{where}: quote the warning: docs-test: warns TEXT"
        block.warns = arg
    elif what == "registry":
        assert arg, f"{where}: name the file: docs-test: registry FILE"
        block.registry = arg
    else:
        raise AssertionError(f"{where}: unknown marker docs-test: {what}")


def blocks(text: str, expected_label: str, where: str = "") -> list[Block]:
    """The fenced code blocks of a page, with their markers."""
    lines = text.splitlines()
    found: list[Block] = []
    i = 0
    while i < len(lines):
        fence = _FENCE.match(lines[i])
        if not fence:
            i += 1
            continue
        indent = fence.group("indent")
        end = i + 1
        while lines[end].rstrip() != f"{indent}```":
            end += 1
        body = "\n".join(line[len(indent) :] for line in lines[i + 1 : end])
        title = _TITLE.search(fence.group("info"))
        block = Block(
            fence.group("lang"),
            body + "\n",
            i + 1,
            title.group("name") if title else "",
        )
        above = i - 1
        while above >= 0 and not lines[above].strip():
            above -= 1
        while above >= 0:
            prev = lines[above].strip()
            marker = _MARKER.match(prev)
            if prev == expected_label:
                block.output = True
            elif marker and marker.group("what") not in ("given", "skip-page"):
                where_line = f"{where}:{above + 1}"
                _apply_marker(
                    block, marker.group("what"), marker.group("arg") or "", where_line
                )
            else:
                break
            above -= 1
        found.append(block)
        i = end + 1
    return found


def givens(text: str) -> list[tuple[str, str]]:
    """The ``given NAME SOURCE`` markers of a page."""
    pairs = []
    for line in text.splitlines():
        marker = _MARKER.match(line.strip())
        if marker and marker.group("what") == "given":
            name, source = (marker.group("arg") or "").split()
            pairs.append((name, source))
    return pairs


def _normal(text: str) -> list[str]:
    """Lines with runs of spaces collapsed; blank lines dropped."""
    lines = (" ".join(line.split()) for line in text.splitlines())
    return [line for line in lines if line]


#: An XML element folded onto one line: ``<tag ...>...</tag>``.
_FOLDED = re.compile(r"^(<(?P<tag>[\w:.-]+)\b[^>]*>)\.\.\.(</(?P=tag)>)$")


def _line_pattern(line: str, fold: bool) -> str:
    """The regular expression for one expected line."""
    if line == "...":
        return r"(?:.*\n)*?"
    folded = _FOLDED.match(line) if fold else None
    if folded:
        # The whole element, on one line or many.
        return (
            re.escape(folded.group(1))
            + r"[\s\S]*?"
            + re.escape(folded.group(3))
            + r"\n"
        )
    return ".*?".join(re.escape(part) for part in line.split("...")) + r"\n"


def matches(
    expected: str, actual: str, windows: bool = os.sep == "\\", fold: bool = False
) -> bool:
    """Does ``actual`` read as ``expected``, ``...`` standing for any text?

    With ``fold``, an XML element written ``<tag ...>...</tag>`` on one line
    stands for that element, however many lines it takes in ``actual``.
    """
    if windows:
        # The pages show paths as on Linux and macOS. Both sides change, so a
        # "\\n" printed in the output (a DOT label) still matches the page.
        expected = expected.replace("\\", "/")
        actual = actual.replace("\\", "/")
    pattern = "".join(_line_pattern(line, fold) for line in _normal(expected))
    return (
        re.fullmatch(pattern, "".join(f"{line}\n" for line in _normal(actual)))
        is not None
    )


@dataclass
class Command:
    """One shell command of a block, with what it sets and should print."""

    words: list[str]
    env: dict[str, str]
    expected: str = ""


def _command(text: str) -> Command | None:
    words = shlex.split(text, comments=True)
    env: dict[str, str] = {}
    if words[:1] == ["export"]:
        # ``export NAME`` exports a variable already set: nothing to do.
        words = [w for w in words[1:] if not _NAME.match(w)]
        assert all(_ASSIGN.match(w) for w in words), f"export: {text}"
    while words and _ASSIGN.match(words[0]):
        name, value = words.pop(0).split("=", 1)
        env[name] = value
    return Command(words, env) if words or env else None


def commands(block: Block) -> list[Command]:
    """The commands of a ``bash`` or ``console`` block, in order."""
    lines = block.body.splitlines()
    found: list[Command] = []
    if block.lang == "console":
        i = 0
        while i < len(lines):
            assert lines[i].startswith("$ "), f"line {block.line + i + 1}: {lines[i]}"
            text = lines[i][2:]
            while text.endswith("\\"):
                i += 1
                text = text[:-1] + lines[i]
            i += 1
            output = []
            while i < len(lines) and not lines[i].startswith("$ "):
                output.append(lines[i])
                i += 1
            command = _command(text)
            if command:
                command.expected = "\n".join(output)
                found.append(command)
        return found
    text = ""
    for line in lines:
        text += line[:-1] + " " if line.endswith("\\") else line
        if line.endswith("\\"):
            continue
        command = _command(text)
        text = ""
        if command:
            found.append(command)
    return found


# -- Checks for blocks that do not run ----------------------------------------


def check_ddi2sdmx_words(words: list[str], where: str) -> None:
    """Every command and option in ``ddi2sdmx WORDS`` exists."""
    from ddi2sdmx.cli import main

    command: click.Command = main
    rest = list(words)
    ctx = click.Context(main, info_name="ddi2sdmx")
    while isinstance(command, click.Group):
        name = next((w for w in rest if not w.startswith("-")), None)
        if name is None:
            return
        sub = command.get_command(ctx, name)
        assert sub is not None, f"{where}: no command {name!r} in ddi2sdmx {words}"
        rest = rest[rest.index(name) + 1 :]
        command = sub
    known = {"--help"} | {
        opt for param in command.params for opt in param.opts + param.secondary_opts
    }
    for word in rest:
        if word.startswith("-") and word != "-":
            option = word.split("=", 1)[0]
            assert option in known, (
                f"{where}: {command.name} has no option {option} ({sorted(known)})"
            )


#: Folders that a run makes and git ignores: a command may name them first.
MADE = tuple(
    line.strip()
    for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    if line.strip().endswith("/") and not line.startswith("#")
)


def _check_paths(words: list[str], cwd: Path, where: str) -> Path:
    """Repository paths named by a command exist; ``cd`` moves ``cwd``.

    A folder that ``.gitignore`` lists (``fuzz/corpus/``...) passes: it is
    made by a run, so a clone does not have it yet.
    """
    if words[:1] == ["cd"] and len(words) == 2:
        target = cwd / words[1]
        return target if target.is_dir() else cwd
    for word in words[1:]:
        if "://" in word or word.startswith(("-", "<", "$")) or "*" in word:
            continue
        if "/" in word or word.endswith((".py", ".sh")):
            path = word.split("=", 1)[-1]
            if (
                (cwd / path).exists()
                or f"{path.rstrip('/')}/".startswith(MADE)
                or not (ROOT / path.split("/")[0]).exists()
            ):
                continue
            raise AssertionError(f"{where}: {path} is not in the repository")
    return cwd


def check_skipped(block: Block, where: str) -> None:
    """What can be checked of a block that does not run."""
    if block.lang == "python":
        tree = ast.parse(block.body, f"{where}:{block.line}")
        for node in tree.body:
            if (
                isinstance(node, ast.ImportFrom)
                and (node.module or "").startswith("ddi2sdmx")
            ) or (
                isinstance(node, ast.Import)
                and all(a.name.startswith("ddi2sdmx") for a in node.names)
            ):
                code = compile(ast.Module([node], []), where, "exec")
                exec(code, {})  # noqa: S102 - the page's own imports
    elif block.lang == "toml":
        tomllib.loads(block.body)
    elif block.lang in ("bash", "console"):
        cwd = ROOT
        for command in commands(block):
            if command.words[:1] == ["ddi2sdmx"]:
                check_ddi2sdmx_words(command.words[1:], f"{where}:{block.line}")
            elif command.words:
                cwd = _check_paths(command.words, cwd, f"{where}:{block.line}")
        bash = shutil.which("bash")
        if block.lang == "bash" and bash and os.sep == "/":
            done = subprocess.run(  # noqa: S603 - bash -n only parses
                [bash, "-n"], input=block.body, text=True, capture_output=True
            )
            assert done.returncode == 0, f"{where}:{block.line}: {done.stderr}"


# -- Running a page -----------------------------------------------------------


def seed() -> None:
    """The reader's folder: what ``ddi2sdmx demo --with-inputs`` writes."""
    from ddi2sdmx.cli import main

    result = CliRunner().invoke(main, ["demo", "--with-inputs"])
    assert result.exit_code == 0, result.output


#: The URN class of each maintainable artefact a page may submit.
_URN_CLASS = {
    "AgencyScheme": "base.AgencyScheme",
    "Codelist": "codelist.Codelist",
    "ConceptScheme": "conceptscheme.ConceptScheme",
    "DataStructure": "datastructure.DataStructure",
    "Dataflow": "datastructure.Dataflow",
    "MetadataStructure": "metadatastructure.MetadataStructure",
    "Metadataflow": "metadatastructure.Metadataflow",
}


def _fmr_answer(message: bytes) -> bytes:
    """FMR's answer to ``message``: one ``Success`` per artefact in it."""
    results = []
    for elem in etree.fromstring(message).iter():
        kind = etree.QName(elem).localname if isinstance(elem.tag, str) else ""
        if kind in _URN_CLASS and elem.get("agencyID"):
            urn = (
                f"urn:sdmx:org.sdmx.infomodel.{_URN_CLASS[kind]}="
                f"{elem.get('agencyID')}:{elem.get('id')}({elem.get('version')})"
            )
            results.append(
                "<reg:SubmissionResult><reg:SubmittedStructure><reg:MaintainableObject>"
                f"<URN>{urn}</URN></reg:MaintainableObject></reg:SubmittedStructure>"
                '<reg:StatusMessage status="Success"/></reg:SubmissionResult>'
            )
    v21 = "http://www.sdmx.org/resources/sdmxml/schemas/v2_1"
    return (
        f'<mes:RegistryInterface xmlns:mes="{v21}/message" xmlns:reg="{v21}/registry">'
        f"<mes:SubmitStructureResponse>{''.join(results)}</mes:SubmitStructureResponse>"
        "</mes:RegistryInterface>"
    ).encode()


class DocsRegistry(FakeRegistry):
    """The example registries: they answer a submission as FMR does."""

    def __call__(self, request: httpx.Request) -> httpx.Response:
        response = super().__call__(request)
        if request.method == "POST" and response.content == FMR_OK:
            return httpx.Response(200, content=_fmr_answer(request.content))
        return response


def fake_registry(monkeypatch: pytest.MonkeyPatch) -> DocsRegistry:
    """Answer the example registries; refuse every other host."""
    # An empty registry where the agencies the pages use already exist.
    registry = DocsRegistry(held=None, agencies=["IE_CSO", "CA_STATCAN", "ca.example"])

    def answer(request: httpx.Request) -> httpx.Response:
        assert request.url.host in EXAMPLE_HOSTS, (
            f"a page talked to {request.url.host}: use an example.org registry"
        )
        return registry(request)

    def transport(*_args: object, **_kwargs: object) -> httpx.MockTransport:
        return httpx.MockTransport(answer)

    monkeypatch.setattr(httpx, "HTTPTransport", transport)
    return registry


def _skip_rest_if_unrunnable(block: Block, where: str) -> None:
    from ddi2sdmx.sandbox import available

    if block.needs and importlib.util.find_spec(block.needs) is None:
        pytest.skip(f"{where}:{block.line} needs {block.needs}")
    if not block.skip and SANDBOX.search(block.body) and not available():
        pytest.skip(f"{where}:{block.line} uses the sandbox, which needs POSIX")


def _find(name: str) -> Path | None:
    """``name`` in the page's folder, else in the repository; ``None`` if absent."""
    for folder in (Path.cwd(), ROOT):
        if (folder / name).is_file():
            return folder / name
    return None


class Page:
    """One page being run: its namespace, environment and last output."""

    def __init__(
        self,
        path: Path,
        lang: str,
        monkeypatch: pytest.MonkeyPatch,
        registry: DocsRegistry | None = None,
    ) -> None:
        self.path = path
        self.registry = registry
        self.lang = lang
        self.where = str(path.relative_to(ROOT)).replace(os.sep, "/")
        self.monkeypatch = monkeypatch
        self.namespace: dict[str, object] = {"__name__": "__docs__"}
        #: What the last block printed; ``None`` when it could not run here.
        self.last_output: str | None = ""
        #: Excerpts of files not written yet, with the folder they were shown in.
        self.later: list[tuple[Block, Path]] = []

    def run(self) -> None:
        """Run every block of the page, in order."""
        text = self.path.read_text(encoding="utf-8")
        page_skip = re.search(r"<!-- docs-test: skip-page (.+?) -->", text)
        if page_skip:
            pytest.skip(f"the page opts out: {page_skip.group(1)}")
        for name, source in givens(text):
            shutil.copyfile(ROOT / source, name)
        for block in blocks(text, EXPECTED[self.lang], self.where):
            self.step(block)
        self.finish()

    def finish(self) -> None:
        """Check the excerpts of files the page wrote after showing them.

        Each file is found from the folder the reader was in when the page
        showed it, whatever ``cd`` came after.
        """
        for block, folder in self.later:
            with contextlib.chdir(folder):
                self._excerpt(block, f"{self.where}:{block.line}")

    def step(self, block: Block) -> None:
        """Run one block, or check it if it is skipped."""
        _skip_rest_if_unrunnable(block, self.where)
        for name, value in block.env.items():
            self.monkeypatch.setenv(name, value)
        if block.registry and self.registry is not None:
            self.registry.held = Path(block.registry).read_bytes()
        if block.skip:
            check_skipped(block, self.where)
        else:
            self._run(block)

    def _run(self, block: Block) -> None:
        here = f"{self.where}:{block.line}"
        if block.output:
            # None: the block before could not run here (a script without
            # bash), so there is nothing to compare with; CI checks it.
            assert self.last_output is None or matches(block.body, self.last_output), (
                f"{here}: expected\n{block.body}\ngot\n{self.last_output}"
            )
        elif block.excerpt:
            if _find(block.excerpt) is None:
                self.later.append((block, Path.cwd()))
            else:
                self._excerpt(block, here)
        elif block.shell:
            self._script(block, here)
        elif block.lang in ("toml", "csv") and block.title:
            # newline="": the same bytes on every system.
            Path(block.title).write_text(block.body, encoding="utf-8", newline="")
        elif block.lang == "python":
            out = io.StringIO()
            expected = (
                pytest.warns(Warning, match=re.escape(block.warns))
                if block.warns
                else contextlib.nullcontext()
            )
            with contextlib.redirect_stdout(out), expected:
                exec(compile(block.body, here, "exec"), self.namespace)  # noqa: S102
            self.last_output = out.getvalue()
        elif block.lang in ("console", "bash"):
            self._shell(block, here)
        else:
            assert block.lang in PICTURES, (
                f"{here}: a {block.lang or 'plain'} block must run, show an output "
                "(Expected output:, or docs-test: output), come from a file "
                "(docs-test: excerpt FILE), or say why not (docs-test: skip REASON)"
            )

    def _excerpt(self, block: Block, here: str) -> None:
        """Each paragraph of ``block`` is in the file it names."""
        found = _find(block.excerpt)
        assert found is not None, f"{here}: no file {block.excerpt} for an excerpt"
        text = found.read_text(encoding="utf-8")
        for paragraph in re.split(r"\n\s*\n", block.body):
            assert not paragraph.strip() or matches(
                f"...\n{paragraph}\n...", text, fold=True
            ), f"{here}: not in {block.excerpt}:\n{paragraph}"

    def _builtin(self, words: list[str]) -> bool:
        """Run ``cd``, ``mkdir``, ``cp`` or ``unset`` as a shell would."""
        name, args = words[0], [w for w in words[1:] if not w.startswith("-")]
        if name == "cd":
            self.monkeypatch.chdir(args[0])
        elif name == "mkdir":
            for folder in args:
                Path(folder).mkdir(parents=True, exist_ok=True)
        elif name == "cp":
            *sources, target = args
            for source in sources:
                shutil.copy(source, target)
        elif name == "unset":
            for variable in args:
                self.monkeypatch.delenv(variable, raising=False)
        else:
            return False
        return True

    def _script(self, block: Block, here: str) -> None:
        """Run a shell script with ``bash``, or check it where there is none."""
        bash = shutil.which("bash")
        if os.name == "nt" or bash is None:
            check_skipped(block, self.where)
            self.last_output = None
            return
        path = f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"
        done = subprocess.run(  # noqa: S603
            [bash, "-c", block.body],
            capture_output=True,
            text=True,
            env={**os.environ, "PATH": path},
            timeout=600,
            check=False,
        )
        self.last_output = done.stdout + done.stderr
        assert done.returncode == block.exit_code, (
            f"{here}: the script exited {done.returncode}\n{self.last_output}"
        )

    def _shell(self, block: Block, here: str) -> None:
        from ddi2sdmx.cli import main

        self.last_output = ""
        for command in commands(block):
            for name, value in command.env.items():
                self.monkeypatch.setenv(name, value)
            words = command.words
            if not words or self._builtin(words):
                continue
            assert words[0] == "ddi2sdmx", (
                f"{here}: {words[0]} is not ddi2sdmx: "
                "mark the block docs-test: skip REASON"
            )
            target = ""
            if ">" in words:
                at = words.index(">")
                words, target = words[:at], words[at + 1]
            result = CliRunner().invoke(main, words[1:], prog_name="ddi2sdmx")
            if target:
                Path(target).write_text(result.stdout, encoding="utf-8", newline="")
            shown = " ".join(command.words)
            assert result.exit_code == block.exit_code, (
                f"{here}: {shown} exited {result.exit_code}\n"
                f"{result.output}\n{result.exception!r}"
            )
            assert not command.expected.strip() or matches(
                command.expected, result.output
            ), f"{here}: {shown}\nexpected\n{command.expected}\ngot\n{result.output}"
            self.last_output += result.output


def run_page(
    path: Path, lang: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run ``path`` as a reader in ``lang`` would, in ``tmp_path``."""
    registry = prepare(lang, tmp_path, monkeypatch)
    Page(path, lang, monkeypatch, registry).run()


def prepare(lang: str, folder: Path, monkeypatch: pytest.MonkeyPatch) -> DocsRegistry:
    """A reader's terminal in ``lang``, in ``folder``, with the demo files."""
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(variable, raising=False)
    for name in ("TOKEN", "USER", "PASSWORD"):
        monkeypatch.delenv(f"DDI2SDMX_REGISTRY_{name}", raising=False)
    # No identity to sign with, wherever the tests run: Sigstore looks
    # for a token in these CI systems' variables.
    for name in (
        "DDI2SDMX_SIGSTORE_TOKEN",
        "GITHUB_ACTIONS",
        "ACTIONS_ID_TOKEN_REQUEST_URL",
        "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
        "GITLAB_CI",
        "BUILDKITE",
        "CIRCLECI",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LANG", "fr_CA.UTF-8" if lang == "fr" else "en_CA.UTF-8")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", EPOCH)
    monkeypatch.chdir(folder)
    seed()
    return fake_registry(monkeypatch)
