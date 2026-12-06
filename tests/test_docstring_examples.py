"""Every example in a docstring runs and prints what it shows.

The examples run as doctests, in a folder holding what
``ddi2sdmx demo --with-inputs`` writes (``LFS.xml``,
``Ireland_LabourSurvey.xml``, ``Survey_series.xml``...), as a reader who
has run that command would run them. ``...`` in an expected output stands
for any text, and runs of spaces count as one. A module whose docstrings
gain a first example is picked up without changing this file.

---

Chaque exemple d'une docstring tourne et affiche ce qu'il montre, dans un
dossier qui contient les fichiers de ``ddi2sdmx demo --with-inputs``.
"""

from __future__ import annotations

import doctest
import importlib
import io
from pathlib import Path

import pytest
from click.testing import CliRunner

import ddi2sdmx
from ddi2sdmx.cli import main
from tests.docs_harness import EPOCH

SOURCE = Path(ddi2sdmx.__file__).parent

#: The modules whose docstrings hold at least one example.
MODULES = sorted(
    ".".join(
        ("ddi2sdmx", *path.relative_to(SOURCE).with_suffix("").parts)
    ).removesuffix(".__init__")
    for path in SOURCE.rglob("*.py")
    if ">>> " in path.read_text(encoding="utf-8")
)


def test_the_modules_with_examples_are_found() -> None:
    assert "ddi2sdmx" in MODULES
    assert "ddi2sdmx.parser.physical" in MODULES
    assert len(MODULES) >= 20


@pytest.mark.parametrize("name", MODULES)
def test_the_examples_of_a_module_run(
    name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SOURCE_DATE_EPOCH", EPOCH)
    seeded = CliRunner().invoke(main, ["demo", "--with-inputs"])
    assert seeded.exit_code == 0, seeded.output
    module = importlib.import_module(name)
    tests = [t for t in doctest.DocTestFinder().find(module, name) if t.examples]
    assert tests, f"{name} has no example"
    runner = doctest.DocTestRunner(
        optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
    )
    report = io.StringIO()
    for test in tests:
        runner.run(test, out=report.write)
    assert runner.failures == 0, report.getvalue()
