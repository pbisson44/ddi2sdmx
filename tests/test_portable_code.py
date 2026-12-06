"""The code reads and writes text the same way on every system.

Without ``encoding=``, Python uses the system's encoding: UTF-8 on Linux and
macOS, but often cp1252 on Windows, where a French label then reads or
writes as other bytes. Ruff's own rule for this (PLW1514) is in preview
and misses ``Path`` objects it cannot infer, such as ``tmp_path / "x"``,
so this test reads the source with :mod:`ast` instead.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE_DIRS = ["src", "tests", "scripts", "fuzz", "demo"]
#: Calls that open text with the system's encoding unless told otherwise,
#: and where their encoding goes when it is passed by position.
TEXT_CALLS = {"read_text": 0, "write_text": 1, "TextIOWrapper": 1}


def _mode(call: ast.Call) -> ast.expr | None:
    # open(path, mode) or path.open(mode)
    at = 1 if isinstance(call.func, ast.Name) else 0
    if len(call.args) > at:
        return call.args[at]
    return next((k.value for k in call.keywords if k.arg == "mode"), None)


def _names_encoding(call: ast.Call) -> bool:
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
    # open(file, mode, buffering, encoding); path.open(mode, buffering, encoding)
    at = TEXT_CALLS.get(name, 3 if isinstance(func, ast.Name) else 2)
    return len(call.args) > at or any(k.arg == "encoding" for k in call.keywords)


def _opens_text(call: ast.Call) -> bool:
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
    if name in TEXT_CALLS:
        return True
    if name != "open":
        return False
    mode = _mode(call)
    # A mode we cannot read is given the benefit of the doubt.
    return mode is None or (
        isinstance(mode, ast.Constant) and "b" not in str(mode.value)
    )


def test_every_text_read_and_write_names_its_encoding() -> None:
    missing = [
        f"{path.relative_to(ROOT)}:{node.lineno}"
        for folder in CODE_DIRS
        for path in sorted((ROOT / folder).rglob("*.py"))
        if "__pycache__" not in path.parts
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call)
        and _opens_text(node)
        and not _names_encoding(node)
    ]
    assert not missing, "add encoding='utf-8' at:\n" + "\n".join(missing)


def test_the_check_finds_what_it_should() -> None:
    def flagged(source: str) -> bool:
        call = ast.parse(source).body[0].value  # type: ignore[attr-defined]
        return _opens_text(call) and not _names_encoding(call)

    assert flagged("p.write_text('é')")
    assert flagged("open(p)")
    assert flagged("p.open('w')")
    assert flagged("io.TextIOWrapper(raw)")
    assert not flagged("open(p, 'rb')")
    assert not flagged("p.read_text(encoding='utf-8')")
    assert not flagged("p.read_text('utf-8')")
    assert not flagged("p.write_text('é', 'utf-8')")
    assert not flagged("open(p, 'w', -1, 'utf-8')")
    assert not flagged("p.read_bytes()")
