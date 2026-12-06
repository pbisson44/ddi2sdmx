"""Minimal keys of a data file, and dimensions chosen from them."""

from __future__ import annotations

import re
from itertools import combinations
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from ddi2sdmx import convert
from ddi2sdmx.cli import main
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.keys import KeySearch, choose_key, minimal_keys, read_columns

DATA = Path(__file__).parent / "data"
SERIES = DATA / "series_two_waves.xml"

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


def _brute_force(
    columns: dict[str, list[str]], rows: int, max_size: int
) -> list[tuple[str, ...]]:
    names = list(columns)

    def unique(cols: tuple[str, ...]) -> bool:
        seen = {tuple(columns[c][r] for c in cols) for r in range(rows)}
        return len(seen) == rows

    keys: list[tuple[str, ...]] = []
    for size in range(1, max_size + 1):
        for combo in combinations(names, size):
            if unique(combo) and not any(set(k) < set(combo) for k in keys):
                keys.append(combo)
    return keys


@settings(max_examples=200, deadline=None)
@given(
    table=st.integers(1, 5).flatmap(
        lambda width: st.lists(
            st.lists(st.sampled_from("abc"), min_size=width, max_size=width),
            min_size=1,
            max_size=12,
        )
    ),
    max_size=st.integers(1, 4),
)
def test_same_keys_as_brute_force(table: list[list[str]], max_size: int) -> None:
    """On random small tables, exactly the minimal keys of a full search."""
    width = len(table[0])
    columns = {f"C{i}": [row[i] for row in table] for i in range(width)}
    search = minimal_keys(columns, len(table), max_size)
    expected = _brute_force(columns, len(table), max_size)
    assert sorted(search.keys) == sorted(expected)
    assert list(search.keys) == sorted(search.keys, key=len)
    if search.complete:
        # Nothing larger can be minimal: every bigger set has a key inside.
        assert _brute_force(columns, len(table), width) == expected


def test_duplicate_rows_have_no_key() -> None:
    """Two identical rows: no key at any size, and the search says so."""
    search = minimal_keys({"A": ["1", "1"], "B": ["x", "x"]}, 2)
    assert search == KeySearch(2, (), complete=True)
    assert minimal_keys({"A": ["1", "1"]}, 2, max_size=1).complete is False


def test_choose_key_prefers_small_coded_keys() -> None:
    """Only coded columns can be dimensions; the smallest such key wins."""
    search = KeySearch(3, (("ID",), ("SEX", "AGE"), ("SEX", "REGION")), True)
    assert choose_key(search, ["SEX", "AGE", "REGION"]) == ("SEX", "AGE")
    assert choose_key(search, ["ID"]) == ("ID",)
    assert choose_key(search, ["REGION"]) is None


@pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
def test_read_columns(tmp_path: Path, delimiter: str) -> None:
    """The separator is guessed; a BOM is ignored; only wanted columns stay."""
    path = tmp_path / "d.csv"
    rows = [["SEX", "REGION", "X"], ["1", "N", "a"], ["2", "S", "b"]]
    path.write_text(
        "﻿" + "\n".join(delimiter.join(r) for r in rows) + "\n\n",
        encoding="utf-8",
    )
    columns, count = read_columns(path, wanted=["Sex", "region", "OTHER"])
    assert count == 2
    assert columns == {"Sex": ["1", "2"], "region": ["N", "S"]}


def test_read_columns_errors(tmp_path: Path) -> None:
    """Missing, empty and ragged files are named clearly."""
    with pytest.raises(Ddi2SdmxError, match="File not found"):
        read_columns(tmp_path / "none.csv")
    empty = tmp_path / "empty.csv"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(Ddi2SdmxError, match="is empty"):
        read_columns(empty)
    ragged = tmp_path / "ragged.csv"
    ragged.write_text("A,B\n1,2\n3\n", encoding="utf-8")
    with pytest.raises(Ddi2SdmxError, match="line 3: 1 fields, the header has 2"):
        read_columns(ragged)


def _data(tmp_path: Path, header: str, *rows: str) -> Path:
    path = tmp_path / "data.csv"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def test_convert_takes_the_dimensions_from_the_data(tmp_path: Path) -> None:
    """SEX alone repeats; SEX and REGION together identify each row."""
    data = _data(tmp_path, "SEX,REGION,WEIGHT", "1,N,3", "1,S,3", "2,N,3", "2,S,4")
    result = convert(SERIES, physical_instance="pi-2025", key_from=data)
    assert result.stats.key == ("SEX", "REGION")
    assert result.stats.n_dimensions == 2
    assert "Key from data  : SEX, REGION" in str(result.stats)
    # Given dimensions win over the data, and the unused file is named.
    with pytest.warns(UserWarning, match=r"--key-from .*data\.csv is not used"):
        chosen = convert(
            SERIES, physical_instance="pi-2025", key_from=data, dimensions=["SEX"]
        )
    assert chosen.stats.key == ()
    assert chosen.stats.n_dimensions == 1


def test_key_columns_are_named_like_dimensions(tmp_path: Path) -> None:
    """Column names ignore case and spacing, as --dimension names do, and
    the key follows the DDI file's order, not the columns'."""
    data = _data(tmp_path, "region,Sex ,WEIGHT", "N,1,3", "S,1,3", "N,2,3", "S,2,4")
    result = convert(SERIES, physical_instance="pi-2025", key_from=data)
    assert result.stats.key == ("SEX", "REGION")


def test_convert_key_errors(tmp_path: Path) -> None:
    """No matching column, or no key among coded variables."""
    with pytest.raises(Ddi2SdmxError, match=re.escape("No column of data.csv")):
        convert(SERIES, key_from=_data(tmp_path, "A,B", "1,2"))
    with pytest.raises(Ddi2SdmxError, match="No set of up to 4 coded variables"):
        convert(
            SERIES,
            physical_instance="pi-2025",
            key_from=_data(tmp_path, "SEX,REGION", "1,N", "1,N"),
        )


def test_cli_and_config(tmp_path: Path) -> None:
    """--key-from, and the config key key_from (relative to the config)."""
    data = _data(tmp_path, "SEX,REGION", "1,N", "1,S", "2,N")
    runner = CliRunner()
    out = tmp_path / "out.xml"
    result = runner.invoke(
        main,
        [
            "convert",
            "--physical",
            str(SERIES),
            "--physical-instance",
            "pi-2025",
            "--key-from",
            str(data),
            "--output-sdmx",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Key from data  : SEX, REGION" in result.stderr
    cfg = tmp_path / "c.toml"
    cfg.write_text(
        f'physical = "{SERIES.as_posix()}"\nphysical_instance = "pi-2025"\n'
        'key_from = "data.csv"\n',
        encoding="utf-8",
    )
    result = runner.invoke(
        main, ["convert", "--config", str(cfg), "--output-sdmx", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert "Key from data  : SEX, REGION" in result.stderr


def test_doctest_example() -> None:
    """The docstring example holds."""
    cols = {"A": ["1", "1", "2"], "B": ["x", "y", "x"], "C": ["p", "q", "r"]}
    assert read_columns is not None
    assert minimal_keys(cols, 3).keys == (("C",), ("A", "B"))


def test_an_unused_key_from_warns_on_the_command_line(tmp_path: Path) -> None:
    """A mapping rule that makes a dimension also leaves --key-from unused."""
    data = _data(tmp_path, "SEX,REGION", "1,N", "1,S", "2,N")
    rules = tmp_path / "rules.toml"
    rules.write_text(
        '[[rule]]\nwhen = { name = "SEX" }\nrole = "dimension"\n', encoding="utf-8"
    )
    result = CliRunner().invoke(
        main,
        [
            "convert",
            "--physical",
            str(SERIES),
            "--physical-instance",
            "pi-2025",
            "--mapping",
            str(rules),
            "--key-from",
            str(data),
            "--output-sdmx",
            str(tmp_path / "out.xml"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "data.csv is not used: the dimensions are given" in result.stderr
    assert "Key from data" not in result.stderr
