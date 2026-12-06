"""The recipe on the DCAT page runs and prints the Turtle that the page shows.

Only course pages run their code in tests/test_docs_curriculum.py; this page
is a concepts page, so it has its own test.
"""

from __future__ import annotations

import contextlib
import io
import re
import shutil
from pathlib import Path

import pytest
from rdflib import Graph
from rdflib.compare import isomorphic

ROOT = Path(__file__).parents[1]
STUDY = ROOT / "tests" / "data" / "ddi_codebook25_study.xml"
_FENCE = re.compile(r"^```(?P<lang>python|turtle)\n(?P<body>.*?)^```$", re.M | re.S)


def _blocks(lang: str) -> dict[str, str]:
    page = ROOT / "docs" / lang / "concepts" / "dcat.md"
    found = [m.groupdict() for m in _FENCE.finditer(page.read_text(encoding="utf-8"))]
    assert sorted(b["lang"] for b in found) == ["python", "turtle"], page
    return {b["lang"]: b["body"] for b in found}


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_dcat_recipe_prints_the_turtle_on_the_page(
    lang: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    blocks = _blocks(lang)
    shutil.copy(STUDY, tmp_path / "travel.xml")
    monkeypatch.chdir(tmp_path)
    out = io.StringIO()
    code = compile(blocks["python"], f"docs/{lang}/concepts/dcat.md", "exec")
    with (
        contextlib.redirect_stdout(out),
        pytest.warns(UserWarning, match="left out of the metadata report"),
    ):
        exec(code, {"__name__": "dcat_recipe"})  # noqa: S102
    printed = Graph().parse(data=out.getvalue(), format="turtle")
    shown = Graph().parse(data=blocks["turtle"], format="turtle")
    assert len(printed) == 12
    assert isomorphic(printed, shown)


def test_both_dcat_pages_run_the_same_code() -> None:
    def code(lang: str) -> list[str]:
        lines = _blocks(lang)["python"].splitlines()
        return [line.split("  #")[0] for line in lines if not line.startswith("#")]

    assert code("en") == code("fr")
