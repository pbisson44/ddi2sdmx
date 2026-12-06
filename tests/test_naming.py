"""Public and private names follow the rules in the developer guide.

| Form | Meaning |
| --- | --- |
| in a public module's ``__all__`` | public API, documented in the API reference |
| no underscore, not in ``__all__`` | package-internal: shared between modules |
| ``_name`` | private to its module: never used from another module |
| ``_module.py`` | package-internal module |

These checks read the source with :mod:`ast`; nothing is imported except
to resolve module names.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "ddi2sdmx"
CODE_DIRS = [
    ROOT / "src",
    ROOT / "tests",
    ROOT / "scripts",
    ROOT / "fuzz",
    ROOT / "demo",
]
API_DOCS = ROOT / "docs" / "en" / "reference" / "api"
# Public modules documented somewhere other than the Python API pages.
DOCUMENTED_ELSEWHERE = {"ddi2sdmx.cli": "docs/en/reference/cli.md"}


def _module_name(path: Path) -> str:
    parts = path.relative_to(ROOT / "src").with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


MODULES = {
    _module_name(p): p
    for p in sorted(SRC.rglob("*.py"))
    if "__pycache__" not in p.parts
}


def _is_private(name: str) -> bool:
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def _is_private_module(module: str) -> bool:
    return any(_is_private(part) for part in module.split("."))


def _declared_all(tree: ast.Module) -> list[str] | None:
    for node in tree.body:
        targets: list[ast.expr] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        for target in targets:
            if isinstance(target, ast.Name) and target.id == "__all__":
                assert isinstance(value, ast.List | ast.Tuple), "__all__ must be a list"
                return [ast.literal_eval(e) for e in value.elts]
    return None


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


@pytest.mark.parametrize("module", sorted(MODULES))
def test_every_module_declares_all(module: str) -> None:
    assert _declared_all(_tree(MODULES[module])) is not None, (
        f"{module} has no __all__ (use [] for an internal module)"
    )


@pytest.mark.parametrize("module", sorted(MODULES))
def test_all_lists_existing_public_names(module: str) -> None:
    names = _declared_all(_tree(MODULES[module])) or []
    loaded = importlib.import_module(module)
    for name in names:
        assert not _is_private(name), f"{module}.__all__ lists private {name}"
        assert hasattr(loaded, name), f"{module}.__all__ lists missing {name}"
    assert len(names) == len(set(names)), f"{module}.__all__ repeats a name"


def _documented_modules() -> set[str]:
    found = set(DOCUMENTED_ELSEWHERE)
    for page in API_DOCS.glob("*.md"):
        found |= set(re.findall(r"^::: (\S+)", page.read_text(encoding="utf-8"), re.M))
    return found


def test_public_modules_are_in_the_api_reference() -> None:
    documented = _documented_modules()
    public = {
        m
        for m, path in MODULES.items()
        if not _is_private_module(m) and _declared_all(_tree(path))
    }
    missing = sorted(public - documented)
    assert not missing, f"public modules missing from the API reference: {missing}"
    stale = sorted(m for m in documented if m not in MODULES)
    assert not stale, f"the API reference names modules that do not exist: {stale}"


@dataclass(frozen=True)
class Reach:
    """One use of another module's private name."""

    path: Path
    line: int
    module: str
    name: str

    def __str__(self) -> str:
        return f"{self.path.relative_to(ROOT)}:{self.line} {self.module}.{self.name}"


def _resolve(importer: Path, module: str | None, level: int) -> str | None:
    if level == 0:
        return module
    if not importer.is_relative_to(ROOT / "src"):
        return None
    package = _module_name(importer).split(".")
    if importer.name != "__init__.py":
        package = package[:-1]
    base = package[: len(package) - (level - 1)]
    return ".".join(base + ([module] if module else []))


def _is_submodule(module: str, name: str) -> bool:
    return f"{module}.{name}" in MODULES


def _code_files() -> Iterator[Path]:
    for folder in CODE_DIRS:
        for path in sorted(folder.rglob("*.py")):
            if "__pycache__" not in path.parts:
                yield path


def _imports(
    path: Path, tree: ast.Module, own: str | None
) -> tuple[dict[str, str], list[Reach]]:
    """Local names bound to ddi2sdmx modules, and private names imported."""
    aliases: dict[str, str] = {}
    reaches: list[Reach] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "ddi2sdmx":
                    aliases[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom):
            source = _resolve(path, node.module, node.level)
            if not source or source.split(".")[0] != "ddi2sdmx":
                continue
            for alias in node.names:
                if _is_submodule(source, alias.name):
                    aliases[alias.asname or alias.name] = f"{source}.{alias.name}"
                elif _is_private(alias.name) and source != own:
                    reaches.append(Reach(path, node.lineno, source, alias.name))
    return aliases, reaches


def _attribute(node: ast.AST, aliases: dict[str, str]) -> tuple[str, str] | None:
    """``(module, name)`` when ``node`` reads or patches a module attribute."""
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        target = aliases.get(node.value.id)
        return (target, node.attr) if target else None
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"setattr", "delattr"}
        and len(node.args) >= 2
        and isinstance(node.args[0], ast.Name)
        and isinstance(node.args[1], ast.Constant)
        and isinstance(node.args[1].value, str)
    ):
        target = aliases.get(node.args[0].id)
        return (target, node.args[1].value) if target else None
    return None


def _reaches(path: Path) -> Iterator[Reach]:
    tree = _tree(path)
    own = _module_name(path) if path.is_relative_to(ROOT / "src") else None
    aliases, reaches = _imports(path, tree, own)
    yield from reaches
    for node in ast.walk(tree):
        found = _attribute(node, aliases)
        if found is None:
            continue
        target, name = found
        if _is_private(name) and target != own and not _is_submodule(target, name):
            yield Reach(path, getattr(node, "lineno", 0), target, name)


def test_no_module_reaches_into_another_modules_private_names() -> None:
    reaches = [str(r) for path in _code_files() for r in _reaches(path)]
    assert not reaches, "private names used from another module:\n" + "\n".join(reaches)


def test_checker_finds_a_private_reach(tmp_path: Path) -> None:
    """The check above is not vacuous: it sees both kinds of reach."""
    probe = ROOT / "tests" / "_naming_probe.py"
    probe.write_text(
        "from ddi2sdmx.sandbox import _secret\n"
        "from ddi2sdmx import sandbox\n"
        "sandbox._hidden\n"
        "def f(monkeypatch):\n"
        "    monkeypatch.setattr(sandbox, '_patched', None)\n",
        encoding="utf-8",
    )
    try:
        found = {(r.module, r.name) for r in _reaches(probe)}
    finally:
        probe.unlink()
    assert found == {
        ("ddi2sdmx.sandbox", "_secret"),
        ("ddi2sdmx.sandbox", "_hidden"),
        ("ddi2sdmx.sandbox", "_patched"),
    }


def test_file_names_are_snake_case() -> None:
    for path in _code_files():
        assert re.fullmatch(r"_{0,2}[a-z][a-z0-9_]*(__)?\.py", path.name), path


def test_test_helpers_are_not_named_like_tests() -> None:
    """pytest collects ``test_*.py``; helpers must not be collected."""
    for path in (ROOT / "tests").glob("*.py"):
        if path.name.startswith("test_"):
            tree = _tree(path)
            tests = [
                n
                for n in ast.walk(tree)
                if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
                and n.name.startswith("test_")
            ]
            assert tests or "scenarios(" in path.read_text(encoding="utf-8"), (
                f"{path.name} is named like a test file but holds no tests"
            )


def test_spec_of_every_module_resolves() -> None:
    for module in MODULES:
        assert importlib.util.find_spec(module) is not None, module
