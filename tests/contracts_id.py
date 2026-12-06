"""Contracts on the SDMX ID helpers, in CrossHair's PEP 316 form.

Each function wraps one helper; its ``post:`` lines must hold for every
input. Two tools check them (``tests/test_contracts.py``):

- Hypothesis evaluates every ``post:`` line on generated strings, on every
  test run;
- CrossHair (``crosshair check --analysis_kind=PEP316 tests/contracts_id.py``)
  searches symbolically for a counterexample.

CrossHair finds some bugs Hypothesis misses (a planted ``X_`` prefix bug
falls in seconds) and misses others (it found no length bug in 20 s),
so neither replaces the other.
"""

from __future__ import annotations

import re

from ddi2sdmx.transform.id_utils import agency_id, cl_id, code_id, ncname_id

NCNAME = re.compile(r"[A-Za-z][A-Za-z0-9_\-]*")
CODE = re.compile(r"[A-Za-z0-9_@$\-]+")


def ncname_contract(value: str, upper: bool) -> str:
    """
    post: NCNAME.fullmatch(__return__)
    post: not upper or __return__ == __return__.upper()
    post: ncname_id(__return__, upper) == __return__
    """
    return ncname_id(value, upper)


def code_contract(value: str) -> str:
    """
    post: CODE.fullmatch(__return__)
    post: not CODE.fullmatch(value) or __return__ == value
    """
    return code_id(value)


def agency_contract(value: str) -> str:
    """
    post: all(NCNAME.fullmatch(part) for part in __return__.split("."))
    post: agency_id(__return__) == __return__
    """
    return agency_id(value)


def codelist_contract(value: str) -> str:
    """
    post: __return__.startswith("CL_")
    post: NCNAME.fullmatch(__return__)
    """
    return cl_id(value)
