"""The English and French documentation sites stay in step."""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("griffe", reason="the docs extra is not installed")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_answer_keys  # noqa: E402
import gen_cli_docs  # noqa: E402
import gen_figures  # noqa: E402
import griffe_docs  # noqa: E402

# Settings that may differ between the two sites; everything else must match.
PER_LANGUAGE = {
    "site_description",
    "site_url",
    "edit_uri",
    "copyright",
    "docs_dir",
    "site_dir",
    "nav",
    "theme.language",
    "theme.palette",
    "plugins.mkdocstrings.locale",
    "plugins.mkdocstrings.handlers.python.options.extensions",
}


def _config(name: str) -> dict[str, Any]:
    with (ROOT / name).open("rb") as file:
        project: dict[str, Any] = tomllib.load(file)["project"]
    return project


EN = _config("zensical.toml")
FR = _config("zensical.fr.toml")


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:  # noqa: ANN401
    if isinstance(value, dict) and prefix not in PER_LANGUAGE:
        flat: dict[str, Any] = {}
        for key, item in value.items():
            flat.update(_flatten(item, f"{prefix}.{key}" if prefix else key))
        return flat
    return {prefix: value}


def _pages(nav: Any) -> list[str]:  # noqa: ANN401
    if isinstance(nav, str):
        return [nav]
    if isinstance(nav, list):
        return [page for item in nav for page in _pages(item)]
    if isinstance(nav, dict):
        return [page for item in nav.values() for page in _pages(item)]
    return []


def test_both_sites_share_every_other_setting() -> None:
    en = {k: v for k, v in _flatten(EN).items() if k not in PER_LANGUAGE}
    fr = {k: v for k, v in _flatten(FR).items() if k not in PER_LANGUAGE}
    assert en == fr


def test_both_sites_list_the_same_pages_in_the_same_order() -> None:
    assert _pages(EN["nav"]) == _pages(FR["nav"])


@pytest.mark.parametrize("config", [EN, FR], ids=["en", "fr"])
def test_every_page_is_in_the_menu_and_exists(config: dict[str, Any]) -> None:
    docs = ROOT / config["docs_dir"]
    listed = set(_pages(config["nav"]))
    on_disk = {p.relative_to(docs).as_posix() for p in docs.rglob("*.md")}
    assert listed == on_disk


def test_each_site_reads_its_own_half_of_the_docstrings() -> None:
    for config, lang in ((EN, "en"), (FR, "fr")):
        options = config["plugins"]["mkdocstrings"]["handlers"]["python"]["options"]
        assert {"scripts/griffe_docs.py:Language": {"language": lang}} in options[
            "extensions"
        ]
        assert config["theme"]["language"] == lang
        assert config["plugins"]["mkdocstrings"]["locale"] == lang


def test_the_command_line_pages_are_current() -> None:
    for lang, page in gen_cli_docs.PAGES.items():
        assert page.read_text(encoding="utf-8") == gen_cli_docs.render(lang), (
            "run: uv run python scripts/gen_cli_docs.py"
        )


def test_the_command_line_pages_name_every_command() -> None:
    from ddi2sdmx.cli import main

    text = gen_cli_docs.render("en")
    for name in main.commands:
        assert f"## `ddi2sdmx {name}`" in text


def test_gen_cli_docs_check_reports_a_stale_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stale = tmp_path / "cli.md"
    stale.write_text("old\n", encoding="utf-8")
    monkeypatch.setattr(gen_cli_docs, "ROOT", tmp_path)
    monkeypatch.setattr(
        gen_cli_docs, "PAGES", {"en": stale, "fr": tmp_path / "none.md"}
    )
    assert gen_cli_docs.main(["--check"]) == 1
    assert "stale" in capsys.readouterr().err
    assert gen_cli_docs.main([]) == 0
    assert gen_cli_docs.main(["--check"]) == 0


def test_the_answer_key_pages_are_current() -> None:
    for lang, page in gen_answer_keys.PAGES.items():
        assert page.read_text(encoding="utf-8") == gen_answer_keys.render(lang), (
            "run: uv run python scripts/gen_answer_keys.py"
        )


MODULE = """---
description: A module.
---

# Module 9: A test

## Exercises

**Exercise 1 (O1, O2).** Do it.

??? success "Answer"
    ```console
    $ ddi2sdmx --version
    ```

    Done.

## Quiz

???+ question "Question 1 (O2): Which?"
    **A.** This.

    ??? success "Answer"
        **A.** Because.

## Check yourself
"""


def test_gen_answer_keys_collects_every_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "module-09-test.md").write_text(MODULE, encoding="utf-8")
    monkeypatch.setattr(gen_answer_keys, "PAGES", {"en": tmp_path / "answer-keys.md"})
    text = gen_answer_keys.render("en")
    assert "## [Module 9: A test](module-09-test.md)" in text
    assert "#### Exercise 1 (O1, O2)\n\n```console\n$ ddi2sdmx --version\n```" in text
    assert "Done." in text
    assert "#### Question 1 (O2): Which?\n\n**A.** Because." in text
    assert "**A.** This." not in text
    assert "<!-- docs-test: skip-page each answer runs on its module page -->" in text


def test_gen_answer_keys_check_reports_a_stale_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    stale = tmp_path / "answer-keys.md"
    stale.write_text("old\n", encoding="utf-8")
    monkeypatch.setattr(gen_answer_keys, "ROOT", tmp_path)
    monkeypatch.setattr(gen_answer_keys, "PAGES", {"en": stale})
    assert gen_answer_keys.main(["--check"]) == 1
    assert "stale" in capsys.readouterr().err
    assert gen_answer_keys.main([]) == 0
    assert gen_answer_keys.main(["--check"]) == 0


def test_figures_are_current() -> None:
    for lang in gen_figures.LANGS:
        for path, text in gen_figures.outputs(lang).items():
            assert path.read_text(encoding="utf-8") == text, (
                "run: uv run python scripts/gen_figures.py"
            )


def test_every_figure_is_on_a_page_of_its_language() -> None:
    for lang in gen_figures.LANGS:
        pages = "\n".join(
            page.read_text(encoding="utf-8")
            for page in (ROOT / "docs" / lang).rglob("*.md")
        )
        for path in gen_figures.outputs(lang):
            name = path.relative_to(ROOT).as_posix()
            used = name if path.suffix == ".mmd" else f"assets/figures/{path.name}"
            assert used in pages, f"{name} is on no page"


def test_gen_figures_check_reports_a_stale_figure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(gen_figures, "ROOT", tmp_path)
    assert gen_figures.main(["--check"]) == 1
    assert "is stale" in capsys.readouterr().err
    assert gen_figures.main([]) == 0
    assert gen_figures.main(["--check"]) == 0


DOCSTRING = """Convert a file with :func:`convert`.

Args:
    path: The file.

---

Convertit un fichier avec :func:`convert`.
"""


def test_language_keeps_one_half() -> None:
    english = griffe_docs.one_language(DOCSTRING, "en")
    french = griffe_docs.one_language(DOCSTRING, "fr")
    assert english.startswith("Convert a file")
    assert "Args:" in english
    assert "Convertit" not in english
    assert french == "Convertit un fichier avec :func:`convert`."


def test_english_only_docstrings_show_on_both_sites() -> None:
    assert griffe_docs.one_language("Only English.", "fr") == "Only English."
    assert griffe_docs.one_language("English.\n\n---\n", "fr") == "English."


def test_sphinx_roles_become_code() -> None:
    assert griffe_docs.plain("See :func:`convert` and :class:`~a.B`.") == (
        "See `convert` and `a.B`."
    )


def test_language_extension_trims_loaded_docstrings() -> None:
    import griffe

    module = griffe.load(
        "ddi2sdmx",
        search_paths=[str(ROOT / "src")],
        extensions=griffe.load_extensions(
            griffe_docs.SphinxRoles, griffe_docs.Language(language="fr")
        ),
    )
    assert module.docstring is not None
    assert module.docstring.value.startswith("ddi2sdmx — Convertit")
    assert ":func:" not in module.docstring.value
    convert = module["convert"]
    assert convert.docstring is not None
    assert "---" not in convert.docstring.value


def test_language_refuses_other_languages() -> None:
    with pytest.raises(ValueError, match="'en' or 'fr'"):
        griffe_docs.Language(language="de")
