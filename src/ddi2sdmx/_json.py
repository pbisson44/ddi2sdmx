r"""JSON with orjson when it is installed, the standard library otherwise.

orjson is faster but does not support free-threaded Python, so it is an
extra (``ddi2sdmx[fast]``), not a dependency. Both paths write the same
bytes for what ddi2sdmx stores and sends: compact separators, UTF-8 text
(no ``\uXXXX`` escapes), dataclasses as objects in field order, times in
ISO 8601. ``tests/test_json.py`` checks they agree.

---

JSON avec orjson s'il est installé, sinon la bibliothèque standard ; les
deux écrivent les mêmes octets.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import date, datetime
from types import ModuleType
from typing import Any

orjson_module: ModuleType | None
try:
    import orjson as orjson_module
except ImportError:  # free-threaded Python, or installed without [fast]
    orjson_module = None

__all__ = ["JSONDecodeError", "dumps", "loads", "using_orjson"]

#: Raised by :func:`loads` on malformed input, whichever library parses.
JSONDecodeError: type[ValueError] = (
    orjson_module.JSONDecodeError if orjson_module is not None else json.JSONDecodeError
)


def using_orjson() -> bool:
    """Whether orjson does the work."""
    return orjson_module is not None


def _default(value: Any) -> Any:  # noqa: ANN401
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: getattr(value, f.name) for f in dataclasses.fields(value)}
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    raise TypeError(f"Type is not JSON serializable: {type(value).__name__}")


def dumps(value: Any, sort_keys: bool = False, indent: bool = False) -> bytes:  # noqa: ANN401
    """``value`` as compact UTF-8 JSON.

    Keys are sorted and indented by two spaces when asked.
    """
    if orjson_module is not None:
        option = (orjson_module.OPT_SORT_KEYS if sort_keys else 0) | (
            orjson_module.OPT_INDENT_2 if indent else 0
        )
        result: bytes = orjson_module.dumps(value, option=option)
        return result
    return json.dumps(
        value,
        default=_default,
        ensure_ascii=False,
        sort_keys=sort_keys,
        indent=2 if indent else None,
        separators=(",", ": ") if indent else (",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def loads(data: bytes | str) -> Any:  # noqa: ANN401
    """The value ``data`` holds.

    Raises:
        JSONDecodeError: If ``data`` is not JSON.
    """
    if orjson_module is not None:
        return orjson_module.loads(data)
    return json.loads(data)
