"""Helpers that clean strings into valid SDMX identifiers.

SDMX (Statistical Data and Metadata eXchange) has two kinds of ID:

- **NCName IDs** for concepts, components, codelists and DSDs. Only
  letters, digits, underscores and hyphens, and the first character
  must be a letter.
- **Code IDs** (``IDType``). Letters, digits and ``_ @ $ -``. A code
  may start with a digit, so ``"1"`` is a valid code ID.

These helpers take any string and return a safe SDMX ID of the right
kind. :class:`UniqueIds` adds a numeric suffix when two different
things clean to the same ID.

---

Utilitaires qui nettoient les chaînes en identifiants SDMX valides.

SDMX a deux sortes d'identifiants :

- **IDs NCName** pour les concepts, composantes, listes de codes et
  DSD. Uniquement des lettres, chiffres, tirets bas et tirets ; le
  premier caractère doit être une lettre.
- **IDs de code** (``IDType``). Lettres, chiffres et ``_ @ $ -``. Un
  code peut commencer par un chiffre : ``"1"`` est un ID de code valide.

:class:`UniqueIds` ajoute un suffixe numérique lorsque deux éléments
différents donnent le même ID.
"""

from __future__ import annotations

import re
import unicodedata

__all__: list[str] = []  # internal module: nothing here is public API

_NCNAME_ILLEGAL = re.compile(r"[^A-Za-z0-9_\-]")
_CODE_ILLEGAL = re.compile(r"[^A-Za-z0-9_@$\-]")
_UNDERSCORES = re.compile(r"_+")

#: Prefix added when a cleaned NCName ID does not start with a letter.
_NCNAME_PREFIX = "X_"


def _fold(value: str) -> str:
    """Drop accents so ``"Géographie"`` becomes ``"Geographie"``."""
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _clean_ncname(value: str) -> str:
    """Drop accents, replace illegal characters, trim underscores."""
    cleaned = _NCNAME_ILLEGAL.sub("_", _fold(value))
    cleaned = _UNDERSCORES.sub("_", cleaned)
    return cleaned.strip("_")


def ncname_id(value: str, upper: bool = True) -> str:
    """Turn any string into a valid SDMX NCName identifier.

    Drops accents (``é`` → ``e``), replaces spaces and illegal
    characters with underscores, collapses repeated underscores, and
    adds the ``X_`` prefix when the result does not start with a letter.

    Args:
        value: Any string.
        upper: Convert the result to uppercase. Defaults to ``True``.

    Returns:
        An ID matching ``[A-Za-z][A-Za-z0-9_-]*``.

    Examples:
        >>> ncname_id("employment status")
        'EMPLOYMENT_STATUS'
        >>> ncname_id("123abc")
        'X_123ABC'
        >>> ncname_id("my-dsd", upper=False)
        'my-dsd'
        >>> ncname_id("Géographie")
        'GEOGRAPHIE'

    ---

    Transforme n'importe quelle chaîne en identifiant NCName SDMX valide.

    Remplace les espaces et caractères interdits par des tirets bas et
    ajoute le préfixe ``X_`` si le résultat ne commence pas par une
    lettre.
    """
    cleaned = _clean_ncname(value) or "EMPTY"
    if not cleaned[0].isalpha():
        cleaned = _NCNAME_PREFIX + cleaned
    return cleaned.upper() if upper else cleaned


def sdmx_id(value: str) -> str:
    """Turn any string into an uppercase SDMX NCName identifier.

    Used for concept and component IDs. Same as
    ``ncname_id(value, upper=True)``.

    Examples:
        >>> sdmx_id("employment status")
        'EMPLOYMENT_STATUS'

    ---

    Transforme n'importe quelle chaîne en identifiant NCName SDMX en
    majuscules.
    """
    return ncname_id(value, upper=True)


def agency_id(value: str) -> str:
    """Turn an agency name into a valid SDMX agency ID.

    Agency IDs may be nested with dots (``"ie.cso"``), so each
    dot-separated part is cleaned on its own. Case is kept.

    Examples:
        >>> agency_id("ie.cso")
        'ie.cso'
        >>> agency_id("Stat Can")
        'Stat_Can'

    ---

    Transforme un nom d'organisme en ID d'organisme SDMX valide. Les
    parties séparées par des points sont nettoyées une à une.
    """
    parts = [p for p in value.split(".") if p.strip()]
    if not parts:
        return "AGENCY"
    return ".".join(ncname_id(p, upper=False) for p in parts)


def sender_id(value: str) -> str:
    """Turn an agency name into a valid message ``Sender`` ID.

    The header ``Sender`` uses the plain ``IDType``, which does not
    allow dots, so they become underscores.

    Examples:
        >>> sender_id("ie.cso")
        'ie_cso'

    ---

    Transforme un nom d'organisme en ID ``Sender`` valide. Les points
    deviennent des tirets bas.
    """
    return code_id(value) if value else "AGENCY"


def cl_id(codelist_label: str) -> str:
    """Turn a codelist name into a valid SDMX Codelist ID.

    Adds the ``CL_`` prefix that is conventional for SDMX codelists.

    Args:
        codelist_label: The human-readable codelist name.

    Returns:
        An SDMX-safe ID with a ``CL_`` prefix.

    Examples:
        >>> cl_id("Employment Status")
        'CL_EMPLOYMENT_STATUS'

    ---

    Transforme un nom de liste de codes en ID SDMX valide.

    Ajoute le préfixe ``CL_`` conventionnel pour les listes de codes SDMX.
    """
    return "CL_" + (_clean_ncname(codelist_label) or "EMPTY").upper()


def code_id(code_value: str) -> str:
    """Turn a raw code value into a valid SDMX Code ID.

    Valid characters are kept as they are, including case and leading
    digits, so code IDs match the values found in the data. Only
    characters outside ``[A-Za-z0-9_@$-]`` are replaced by
    underscores.

    Args:
        code_value: The raw code value string, e.g. ``"1"`` or
            ``"male"``.

    Returns:
        An SDMX-safe ID for the code.

    Examples:
        >>> code_id("1")
        '1'
        >>> code_id("male")
        'male'
        >>> code_id("1.5")
        '1_5'

    ---

    Transforme une valeur de code brute en ID SDMX valide. Les
    caractères valides (y compris la casse et les chiffres initiaux)
    sont conservés pour que les IDs correspondent aux données.
    """
    return _CODE_ILLEGAL.sub("_", _fold(code_value.strip())) or "EMPTY"


class UniqueIds:
    """Hand out IDs that are unique within one scope.

    The first request for an ID gets it unchanged. Later requests for
    the same ID get ``_2``, ``_3`` and so on.

    Examples:
        >>> ids = UniqueIds()
        >>> ids.claim("SEX"), ids.claim("SEX"), ids.claim("SEX")
        ('SEX', 'SEX_2', 'SEX_3')

    ---

    Distribue des IDs uniques dans une même portée. Les demandes
    répétées reçoivent ``_2``, ``_3``, etc.
    """

    def __init__(self, reserved: list[str] | None = None) -> None:
        """Create an empty scope, optionally with IDs already taken."""
        self._taken: set[str] = set(reserved or [])

    def __contains__(self, candidate: object) -> bool:
        """Return ``True`` if ``candidate`` has already been handed out."""
        return candidate in self._taken

    def claim(self, candidate: str) -> str:
        """Return ``candidate``, or the first free suffixed version of it."""
        result = candidate
        n = 2
        while result in self._taken:
            result = f"{candidate}_{n}"
            n += 1
        self._taken.add(result)
        return result
