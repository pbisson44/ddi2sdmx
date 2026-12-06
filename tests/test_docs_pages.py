"""Every line of code on the documentation pages runs and shows what it does.

Each page outside the course (which ``test_docs_curriculum`` runs) is run
by :mod:`tests.docs_harness`: the guide, the concepts, the reference, the
about pages, the home pages, the README and CONTRIBUTING. The command-line
reference is left out: it is ``--help`` itself, and ``test_docs_site``
checks it is current.

---

Chaque ligne de code des pages de documentation tourne et montre ce
qu'elle fait.
"""

from __future__ import annotations

import html
import os
import re
import tomllib
from pathlib import Path

import pytest
from click.testing import CliRunner

from ddi2sdmx.cli import main
from tests.docs_harness import (
    ROOT,
    Block,
    Command,
    Page,
    blocks,
    check_ddi2sdmx_words,
    check_skipped,
    commands,
    givens,
    matches,
    prepare,
    run_page,
)

#: Generated from ``--help``; ``test_docs_site`` keeps it current.
GENERATED = {"reference/cli.md"}

PAGES = [
    (lang, path.relative_to(ROOT).as_posix())
    for lang in ("en", "fr")
    for path in sorted((ROOT / "docs" / lang).rglob("*.md"))
    if "curriculum" not in path.parts
    and path.relative_to(ROOT / "docs" / lang).as_posix() not in GENERATED
] + [("en", "README.md"), ("en", "CONTRIBUTING.md")]


@pytest.mark.course
@pytest.mark.parametrize(("lang", "page"), PAGES, ids=[page for _, page in PAGES])
def test_the_code_on_a_page_runs(
    lang: str, page: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_page(ROOT / page, lang, tmp_path, monkeypatch)


#: A line of the animated terminal at the top of a home page.
_TERMINAL = re.compile(
    r'^<span data-ty="(?P<kind>\w+)"[^>]*>(?P<text>.*)</span>$', re.M
)


@pytest.mark.course
@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_terminal_on_the_home_page_shows_what_the_demo_prints(
    lang: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = (ROOT / "docs" / lang / "index.md").read_text(encoding="utf-8")
    lines = [(m["kind"], html.unescape(m["text"])) for m in _TERMINAL.finditer(text)]
    shown = lines[lines.index(("input", "ddi2sdmx demo")) + 1 :]
    assert all(kind != "input" for kind, _ in shown)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LANG", f"{lang}_CA.UTF-8")
    result = CliRunner().invoke(main, ["demo"])
    assert result.exit_code == 0, result.output
    assert [t.rstrip() for _, t in shown] == result.output.rstrip().splitlines()


# -- The harness itself ---------------------------------------------------


def test_matching_allows_any_lines_and_any_text() -> None:
    assert matches("a\n...\nd", "a\nb\nc\nd")
    assert matches("a\n...\nb", "a\nb")
    assert matches("Wrote ... here", "Wrote /tmp/x/y here")
    assert matches("x   y", "  x y  \n\n")
    assert not matches("a\nb", "a\nc")
    assert not matches("a", "a\nb")


def test_matching_on_windows_reads_backslashes_as_slashes() -> None:
    page = 'Wrote out/x.xml\n"v" [label="v\\nSex"];'
    windows = 'Wrote out\\x.xml\n"v" [label="v\\nSex"];'
    assert matches(page, windows, windows=True)
    assert not matches(page, windows, windows=False)
    assert matches(page, page, windows=True)


def test_an_excerpt_folds_xml_elements_onto_one_line() -> None:
    xml = '<a id="1">\n  <b>x</b>\n  <c>y</c>\n</a>\n<d/>'
    assert matches('<a id="1">...</a>\n<d/>', xml, fold=True)
    assert not matches('<a id="1">...</a>\n<d/>', xml)
    assert matches("<b>...</b>", "<b>x</b>", fold=True)
    assert not matches('<a id="2">...</a>\n<d/>', xml, fold=True)


def test_blocks_read_markers_titles_and_indented_fences() -> None:
    text = (
        "<!-- docs-test: skip needs the network -->\n```bash\npip install x\n```\n\n"
        "<!-- docs-test: exit 2 -->\n\n```console\n$ ddi2sdmx a\n```\n"
        '    ```toml title="c.toml"\n    a = 1\n    ```\n'
        "Expected output:\n\n```text\nhi\n```\n"
        "<!-- docs-test: needs z3 -->\n```python\nimport z3\n```\n"
        "<!-- docs-test: excerpt LFS.xml -->\n```xml\n<a/>\n```\n"
        "<!-- docs-test: output -->\n```json\n{}\n```\n"
    )
    first, second, third, fourth, fifth, sixth, seventh = blocks(
        text, "Expected output:"
    )
    assert first.skip == "needs the network"
    assert first.lang == "bash"
    assert second.exit_code == 2
    assert not second.skip
    assert (third.lang, third.title, third.body) == ("toml", "c.toml", "a = 1\n")
    assert fourth.output
    assert fifth.needs == "z3"
    assert sixth.excerpt == "LFS.xml"
    assert seventh.output


def test_a_skip_says_why_and_markers_are_known() -> None:
    with pytest.raises(AssertionError, match="say why"):
        blocks("<!-- docs-test: skip -->\n```bash\nx\n```\n", "")
    with pytest.raises(AssertionError, match="unknown marker"):
        blocks("<!-- docs-test: maybe -->\n```bash\nx\n```\n", "")


def test_env_registry_and_shell_markers() -> None:
    text = (
        "<!-- docs-test: env A=1 -->\n<!-- docs-test: env B=x y -->\n"
        "<!-- docs-test: registry old.xml -->\n<!-- docs-test: shell -->\n"
        "```bash\nx\n```\n"
    )
    (block,) = blocks(text, "")
    assert block.env == {"A": "1", "B": "x y"}
    assert block.registry == "old.xml"
    assert block.shell
    with pytest.raises(AssertionError, match="NAME=VALUE"):
        blocks("<!-- docs-test: env a -->\n```bash\nx\n```\n", "")


def test_givens_name_a_file_and_its_source() -> None:
    text = "<!-- docs-test: given my_survey.xml tests/data/ddi33_instance.xml -->\n"
    assert givens(text) == [("my_survey.xml", "tests/data/ddi33_instance.xml")]


def test_commands_join_continuations_drop_comments_and_set_variables() -> None:
    bash = Block(
        "bash",
        "# setup\nexport A=1\nddi2sdmx convert \\\n    --x 1  # note\n"
        "B=2 ddi2sdmx demo\n\n",
        1,
    )
    assert commands(bash) == [
        Command([], {"A": "1"}),
        Command(["ddi2sdmx", "convert", "--x", "1"], {}),
        Command(["ddi2sdmx", "demo"], {"B": "2"}),
    ]
    assert commands(Block("bash", "export A\n", 1)) == []
    console = Block("console", "$ ddi2sdmx a \\\n  b\nout\n$ ddi2sdmx c\n", 1)
    assert commands(console) == [
        Command(["ddi2sdmx", "a", "b"], {}, "out"),
        Command(["ddi2sdmx", "c"], {}, ""),
    ]


def test_a_skipped_command_must_still_exist() -> None:
    check_ddi2sdmx_words(["convert", "--physical", "x.xml", "--dimension=SEX"], "p")
    check_ddi2sdmx_words(["store", "record", "--db", "r.db"], "p")
    with pytest.raises(AssertionError, match="no option --nope"):
        check_ddi2sdmx_words(["convert", "--nope"], "p")
    with pytest.raises(AssertionError, match="no command"):
        check_ddi2sdmx_words(["store", "forget"], "p")


def test_a_skipped_block_is_still_checked() -> None:
    check_skipped(Block("python", "from ddi2sdmx import convert\nx(\n)\n", 1), "p")
    with pytest.raises(ImportError):
        check_skipped(Block("python", "from ddi2sdmx import nothing\n", 1), "p")
    with pytest.raises(SyntaxError):
        check_skipped(Block("python", "convert(a=1, ...)\n", 1), "p")
    with pytest.raises(AssertionError, match="not in the repository"):
        check_skipped(Block("bash", "uv run python scripts/nope.py\n", 1), "p")
    check_skipped(Block("bash", "cd rust/ddi2sdmx-core\ncargo test\n", 1), "p")
    check_skipped(Block("bash", "uv run python fuzz/fuzz_ddi.py fuzz/corpus\n", 1), "p")
    with pytest.raises(tomllib.TOMLDecodeError):
        check_skipped(Block("toml", "a = \n", 1), "p")


def test_a_skipped_block_may_name_a_virtual_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``.venv`` is made by ``uv sync``, not kept in the repository, and its
    layout depends on the system: ``bin`` here, ``Scripts`` on Windows."""
    (tmp_path / ".venv" / "Scripts").mkdir(parents=True)
    monkeypatch.setattr("tests.docs_harness.ROOT", tmp_path)
    check_skipped(Block("bash", "source .venv/bin/activate\n", 1), "p")


def _page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> Page:
    """A page holding ``text``, ready to run in ``tmp_path``."""
    path = tmp_path / "page.md"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr("tests.docs_harness.ROOT", tmp_path)
    folder = tmp_path / "run"
    folder.mkdir()
    return Page(path, "en", monkeypatch, prepare("en", folder, monkeypatch))


def test_a_page_runs_shell_built_ins_and_checks_files_shown_early(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = (
        "<!-- docs-test: excerpt out/copy.txt -->\n```text\nAgency : ie.cso\n```\n"
        "```bash\nexport GONE=1\nunset GONE\nmkdir out\ncp LFS.xml out\n"
        "ddi2sdmx inspect LFS.xml > out/copy.txt\ncd out\n```\n"
        "<!-- docs-test: excerpt copy.txt -->\n"
        "```text\nAgency ...\n```\n"
    )
    page = _page(tmp_path, monkeypatch, text)
    page.run()
    assert Path("LFS.xml").is_file()
    assert "GONE" not in os.environ
    assert "ie.cso" in Path("copy.txt").read_text(encoding="utf-8")


#: A shell script and the output it shows.
_SCRIPT_PAGE = (
    "<!-- docs-test: shell -->\n\n```bash\necho hello\n```\n\n"
    "<!-- docs-test: output -->\n\n```text\nhello\n```\n"
)


@pytest.mark.skipif(os.name == "nt", reason="needs bash")
def test_the_output_of_a_shell_script_is_checked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = _page(
        tmp_path, monkeypatch, _SCRIPT_PAGE.replace("```text\nhello", "```text\nbye")
    )
    with pytest.raises(AssertionError, match="expected"):
        page.run()


def test_without_bash_a_script_is_checked_and_its_output_left_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Where there is no ``bash`` (Windows), the script does not run, so the
    output it shows cannot be compared with anything: CI checks it."""
    page = _page(tmp_path, monkeypatch, _SCRIPT_PAGE)
    monkeypatch.setattr("tests.docs_harness.shutil.which", lambda _name: None)
    page.run()


def test_a_file_shown_but_never_written_fails_at_the_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = _page(
        tmp_path,
        monkeypatch,
        "<!-- docs-test: excerpt never.txt -->\n```text\nx\n```\n",
    )
    with pytest.raises(AssertionError, match=r"no file never\.txt"):
        page.run()


@pytest.mark.skipif(os.name == "nt", reason="shell scripts run with bash")
def test_a_shell_block_runs_in_bash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = (
        "<!-- docs-test: shell -->\n<!-- docs-test: exit 3 -->\n"
        "```bash\nddi2sdmx --version\necho done\nexit 3\n```\n"
        "<!-- docs-test: output -->\n```text\nddi2sdmx...\ndone\n```\n"
    )
    _page(tmp_path, monkeypatch, text).run()


def test_the_example_registries_answer_as_fmr_does(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fmr = (
        "--registry-type fmr --registry https://fmr.example.org/ws/public/sdmxapi/rest"
    )
    text = (
        '```toml title="lfs.toml"\nphysical = "LFS.xml"\nagency = "IE_CSO"\n'
        'output_sdmx = "sent.xml"\n```\n'
        "<!-- docs-test: env DDI2SDMX_REGISTRY_TOKEN=example -->\n"
        f"```console\n$ ddi2sdmx apply --config lfs.toml {fmr} --yes\n"
        "...\nDSD      : IE_CSO:LFS (not in the registry yet)\n...\n"
        "  Success urn:sdmx:org.sdmx.infomodel.codelist.Codelist="
        "IE_CSO:CL_SEX(1.0.0)\n...\n```\n"
        "<!-- docs-test: registry sent.xml -->\n"
        f"```console\n$ ddi2sdmx plan --config lfs.toml {fmr}\n"
        "...\nDSD      : IE_CSO:LFS (registry has 1.0.0)\n"
        "Changes  : none; nothing to publish.\n```\n"
    )
    _page(tmp_path, monkeypatch, text).run()
