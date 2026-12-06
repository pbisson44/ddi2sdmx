"""Griffe extensions for the documentation site.

Zensical loads them through ``zensical.toml`` and ``zensical.fr.toml``;
they are not part of the package.

- :class:`SphinxRoles` shows Sphinx roles (``:func:`convert```) as inline
  code, since Markdown would show them as written.
- :class:`Language` keeps one language of a bilingual docstring: the
  English text comes first, then the French after a line holding ``---``.

---

Extensions Griffe pour le site : les rôles Sphinx deviennent du code, et
chaque site ne garde que sa langue des docstrings bilingues.
"""

from __future__ import annotations

import re
from typing import Any

import griffe

_ROLE = re.compile(r":(?:func|class|mod|meth|data|attr|exc|obj|ref):`~?([^`]+)`")
_RULE = re.compile(r"^\s*---\s*$", re.MULTILINE)


def plain(text: str) -> str:
    """``text`` with every Sphinx role replaced by inline code."""
    return _ROLE.sub(r"`\1`", text)


def one_language(text: str, language: str) -> str:
    """The English or French half of a bilingual docstring.

    A docstring with no ``---`` line is English only, and both sites show
    it whole.
    """
    parts = _RULE.split(text, maxsplit=1)
    if len(parts) == 1:
        return text
    english, french = (part.strip("\n") for part in parts)
    return french if language == "fr" and french.strip() else english


def _docstrings(obj: griffe.Object) -> list[griffe.Docstring]:
    return [obj.docstring] if obj.docstring is not None else []


class SphinxRoles(griffe.Extension):
    """Rewrite Sphinx roles in every docstring Griffe loads."""

    def on_object(self, *, obj: griffe.Object, **kwargs: Any) -> None:  # noqa: ANN401
        """Rewrite ``obj``'s docstring, if it has one."""
        for docstring in _docstrings(obj):
            docstring.value = plain(docstring.value)

    def on_package(self, *, pkg: griffe.Module, **kwargs: Any) -> None:  # noqa: ANN401
        """Rewrite the top package's docstring, which no other hook sees."""
        self.on_object(obj=pkg)


class Language(griffe.Extension):
    """Keep only ``language``'s half of every bilingual docstring."""

    def __init__(self, language: str = "en") -> None:
        """Choose the language: ``"en"`` or ``"fr"``."""
        super().__init__()
        if language not in {"en", "fr"}:
            raise ValueError(f"language must be 'en' or 'fr', not {language!r}")
        self.language = language

    def on_object(self, *, obj: griffe.Object, **kwargs: Any) -> None:  # noqa: ANN401
        """Trim ``obj``'s docstring, if it has one."""
        for docstring in _docstrings(obj):
            docstring.value = one_language(docstring.value, self.language)

    def on_package(self, *, pkg: griffe.Module, **kwargs: Any) -> None:  # noqa: ANN401
        """Trim the top package's docstring, which no other hook sees."""
        self.on_object(obj=pkg)
