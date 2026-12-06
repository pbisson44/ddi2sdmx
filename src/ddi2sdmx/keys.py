"""Find the dimensions from the data: minimal keys of a microdata file.

In SDMX the dimensions together identify each observation. Given the
data a DDI file describes (a CSV whose columns are the DDI variable
names), :func:`minimal_keys` finds every *minimal* set of columns whose
values are unique on every row: no column can be dropped from it and
keep it unique. The smallest such set of coded variables is the natural
key, so ``convert(..., key_from="data.csv")`` (``--key-from``) uses it as
the dimensions and makes the other variables attributes.

The search is exact. It goes level by level (one column, two...),
skips every superset of a key already found, and tests a candidate with
stripped partitions (as in TANE, Huhtala et al., 1999): the rows that
share values on a column set, without the singletons. A set is a key
when that partition is empty, and the partition of a set comes from
those of two of its subsets in one pass over the rows.

---

Trouve les dimensions à partir des données : les clés minimales d'un
fichier de microdonnées, par une recherche exacte niveau par niveau.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from ddi2sdmx.exceptions import Ddi2SdmxError

__all__: list[str] = []  # internal module: nothing here is public API

#: A stripped partition: groups of row numbers sharing values, each of
#: two rows or more.
Partition = list[list[int]]


@dataclass(frozen=True, slots=True)
class KeySearch:
    """What :func:`minimal_keys` found.

    Attributes:
        rows: Rows read.
        keys: Every minimal key of at most ``max_size`` columns, smallest
            first, then in column order.
        complete: ``False`` when larger keys may exist beyond
            ``max_size`` (some column sets of that size were not keys).
    """

    rows: int
    keys: tuple[tuple[str, ...], ...]
    complete: bool


def read_columns(
    path: Path, wanted: Iterable[str] | None = None, delimiter: str | None = None
) -> tuple[dict[str, list[str]], int]:
    """Read the columns of a CSV file (the first row names them).

    Args:
        path: The CSV file (UTF-8, with or without a byte-order mark).
        wanted: Column names to keep; ``None`` keeps all. They are
            compared as ``--dimension`` names are, ignoring case, accents
            and spacing, and each kept column is returned under the
            wanted name (``"sex"`` in the file is kept as ``"SEX"``).
        delimiter: Field separator; guessed from the first line when
            ``None`` (comma, semicolon, tab or pipe).

    Returns:
        Each kept column's values, and the number of rows.

    Raises:
        Ddi2SdmxError: If the file is missing, empty, or a row has a
            different number of fields.
    """
    if not path.exists():
        raise Ddi2SdmxError(f"File not found: {path}")
    with open(path, encoding="utf-8-sig", newline="") as fh:
        first = fh.readline()
        if not first.strip():
            raise Ddi2SdmxError(
                f"{path.name} is empty: the first row must name the columns."
            )
        if delimiter is None:
            delimiter = max(",;\t|", key=first.count)
        fh.seek(0)
        reader = csv.reader(fh, delimiter=delimiter)
        header = next(reader)
        index = _wanted_columns(header, wanted)
        columns: dict[str, list[str]] = {name: [] for _, name in index}
        rows = 0
        for line, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(header):
                raise Ddi2SdmxError(
                    f"{path.name}, line {line}: {len(row)} fields, the header has "
                    f"{len(header)}."
                )
            for i, name in index:
                columns[name].append(row[i])
            rows += 1
    return columns, rows


def _wanted_columns(
    header: Sequence[str], wanted: Iterable[str] | None
) -> list[tuple[int, str]]:
    """Each kept column's position, and the name to return it under."""
    if wanted is None:
        return list(enumerate(header))
    from ddi2sdmx.transform.id_utils import sdmx_id

    by_id = {sdmx_id(name): name for name in wanted}
    found: list[tuple[int, str]] = []
    for i, name in enumerate(header):
        target = by_id.pop(sdmx_id(name), None)  # the first such column only
        if target is not None:
            found.append((i, target))
    return found


def _partition(values: Sequence[str]) -> Partition:
    groups: dict[str, list[int]] = {}
    for row, value in enumerate(values):
        groups.setdefault(value, []).append(row)
    return [g for g in groups.values() if len(g) > 1]


def _product(a: Partition, b: Partition, rows: int) -> Partition:
    """The stripped partition of the union of two column sets (TANE)."""
    owner = [-1] * rows
    for n, group in enumerate(a):
        for row in group:
            owner[row] = n
    result: Partition = []
    for group in b:
        split: dict[int, list[int]] = {}
        for row in group:
            n = owner[row]
            if n >= 0:
                split.setdefault(n, []).append(row)
        result.extend(g for g in split.values() if len(g) > 1)
    return result


def minimal_keys(
    columns: dict[str, list[str]], rows: int, max_size: int = 4
) -> KeySearch:
    """Every minimal key of at most ``max_size`` columns.

    Args:
        columns: Values of each column, as :func:`read_columns` gives
            them; every column has ``rows`` values.
        rows: Number of rows.
        max_size: Largest key searched for.

    Returns:
        A :class:`KeySearch`. With duplicate rows no key exists.

    Examples:
        >>> cols = {"A": ["1", "1", "2"], "B": ["x", "y", "x"], "C": ["p", "q", "r"]}
        >>> minimal_keys(cols, 3).keys
        (('C',), ('A', 'B'))

    ---

    Toutes les clés minimales d'au plus ``max_size`` colonnes.
    """
    names = list(columns)
    order = {name: i for i, name in enumerate(names)}
    level: dict[tuple[str, ...], Partition] = {}
    keys: list[tuple[str, ...]] = []
    for name in names:
        part = _partition(columns[name])
        if part:
            level[(name,)] = part
        else:
            keys.append((name,))
    size = 1
    while level and size < max_size:
        size += 1
        found: dict[tuple[str, ...], Partition] = {}
        sets = sorted(level, key=lambda s: [order[n] for n in s])
        for i, left in enumerate(sets):
            for right in sets[i + 1 :]:
                if left[:-1] != right[:-1]:
                    break  # sorted: no later set shares the prefix
                candidate = left + right[-1:]
                # Every (size-1)-subset must be a non-key seen at the last
                # level, else the candidate is a key's superset (or pruned).
                if any(sub not in level for sub in combinations(candidate, size - 1)):
                    continue
                part = _product(level[left], level[right], rows)
                if part:
                    found[candidate] = part
                else:
                    keys.append(candidate)
        level = found
    keys.sort(key=lambda k: (len(k), [order[n] for n in k]))
    return KeySearch(rows, tuple(keys), complete=not level)


def choose_key(search: KeySearch, coded: Sequence[str]) -> tuple[str, ...] | None:
    """The key to use as dimensions: the smallest made of coded columns.

    Among keys of the same size the first in column order wins, so the
    choice is reproducible.
    """
    allowed = set(coded)
    for key in search.keys:
        if set(key) <= allowed:
            return key
    return None
