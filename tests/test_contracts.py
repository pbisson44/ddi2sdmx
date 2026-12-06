"""The contracts of ``tests/contracts_id.py``, checked two ways."""

from __future__ import annotations

import inspect
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests import contracts_id

CONTRACTS = [
    f
    for name, f in inspect.getmembers(contracts_id, inspect.isfunction)
    if name.endswith("_contract")
]
#: Any text, with the characters that matter to IDs over-represented.
TEXT = st.text(
    st.one_of(st.characters(), st.sampled_from("._-@$ éÉß0aZ\t\n")), max_size=30
)


def _conditions(func: Callable[..., Any]) -> list[str]:
    doc = inspect.getdoc(func) or ""
    return [
        line.split(":", 1)[1].strip()
        for line in doc.splitlines()
        if line.startswith("post:")
    ]


def test_every_contract_has_conditions() -> None:
    assert len(CONTRACTS) == 4
    assert all(_conditions(f) for f in CONTRACTS)


@pytest.mark.parametrize("func", CONTRACTS, ids=lambda f: f.__name__)
@given(value=TEXT, upper=st.booleans())
def test_conditions_hold_on_generated_text(
    func: Callable[..., Any], value: str, upper: bool
) -> None:
    names = list(inspect.signature(func).parameters)
    args = {"value": value, "upper": upper}
    kwargs = {k: args[k] for k in names}
    scope = {**vars(contracts_id), **kwargs, "__return__": func(**kwargs)}
    for condition in _conditions(func):
        assert eval(condition, scope), f"{func.__name__}: {condition} with {kwargs}"  # noqa: S307


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("crosshair") is None, reason="needs crosshair-tool")
def test_crosshair_finds_no_counterexample() -> None:
    root = Path(__file__).parents[1]
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "crosshair",
            "check",
            "--analysis_kind=PEP316",
            "--per_condition_timeout=4",
            "tests/contracts_id.py",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert run.returncode == 0, run.stdout + run.stderr
