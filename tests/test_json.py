"""orjson and the standard library write the same JSON bytes."""

from __future__ import annotations

import warnings
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TypeVar

import pytest

from ddi2sdmx import _json, convert
from ddi2sdmx.frontends import read_document
from ddi2sdmx.model import decode_document, encode_document

DATA = Path(__file__).parent / "data"
FIXTURES = sorted(DATA.glob("*.xml"))
WHEN = datetime(2026, 11, 18, tzinfo=UTC)
T = TypeVar("T")


@pytest.fixture
def stdlib(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_json, "orjson_module", None)
    monkeypatch.setattr(_json, "JSONDecodeError", __import__("json").JSONDecodeError)


def _both(func: Callable[[], T]) -> tuple[T, T]:
    """``func()`` with orjson, then with the standard library."""
    fast = func()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(_json, "orjson_module", None)
        slow = func()
    return fast, slow


VALUES = [
    {"b": 1, "a": [True, None, "é€\U0001f600", 'q"\\\n\t'], "c": {"z": -2, "y": 0}},
    [],
    {},
    "plain",
    [1, 2.5, -0.0, 10**18],
    {"when": WHEN},
]


@pytest.mark.skipif(not _json.using_orjson(), reason="needs orjson to compare")
@pytest.mark.parametrize("value", VALUES)
@pytest.mark.parametrize("options", [{}, {"sort_keys": True}, {"indent": True}])
def test_same_bytes_for_plain_values(value: object, options: dict[str, bool]) -> None:
    fast, slow = _both(lambda: _json.dumps(value, **options))
    assert fast == slow


@pytest.mark.skipif(not _json.using_orjson(), reason="needs orjson to compare")
@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.name)
def test_same_bytes_for_documents_and_outputs(path: Path) -> None:
    doc = read_document(path, "en")[1]
    fast, slow = _both(lambda: encode_document(doc))
    assert fast == slow
    assert decode_document(_json.loads(slow)) == doc

    def outputs() -> tuple[bytes, ...]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return tuple(
                convert(
                    path, prepared=WHEN, output_format=fmt, lang=["en", "fr"]
                ).sdmx_bytes
                for fmt in ("sdmx-ml-3.0", "sdmx-json-2.0")
            )

    fast_out, slow_out = _both(outputs)
    assert fast_out == slow_out


def test_standard_library_path(stdlib: None) -> None:
    assert not _json.using_orjson()
    assert _json.dumps({"b": 1, "a": "é"}, sort_keys=True) == '{"a":"é","b":1}'.encode()
    assert _json.loads(b'{"a": [1]}') == {"a": [1]}
    with pytest.raises(_json.JSONDecodeError):
        _json.loads(b"{")
    with pytest.raises(TypeError, match="not JSON serializable"):
        _json.dumps({"x": object()})
    with pytest.raises(ValueError, match=r"(?i)out of range|nan|not JSON compliant"):
        _json.dumps(float("nan"))
