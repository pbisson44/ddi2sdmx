"""Pick the right language from multilingual DDI-L text.

DDI-L stores the same text in several languages side by side, for
example::

    <r:Label>
      <r:Content xml:lang="en">Sex</r:Content>
      <r:Content xml:lang="fr">Sexe</r:Content>
    </r:Label>

DDI-L 3.1 may instead put the text and ``xml:lang`` on the element
itself. These helpers handle both and return the text in the language
you ask for.

---

Choisit la bonne langue dans un texte DDI-L multilingue. Les deux
formes (``r:Content``/``r:String`` ou texte direct) sont prises en
charge.
"""

from __future__ import annotations

from lxml import etree

from ddi2sdmx.model import Texts

# Texts now lives in ddi2sdmx.model; it stays importable from here.
__all__: list[str] = []  # internal module: nothing here is public API

#: Clark name of the ``xml:lang`` attribute.
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def text_variants(elem: etree._Element, r_ns: str) -> list[tuple[str, str]]:
    """Return every ``(language, text)`` pair held by one DDI-L element.

    Reads ``r:Content`` and ``r:String`` children. If there are none,
    reads the element's own text. A child without ``xml:lang`` takes
    the language of its parent.

    Args:
        elem: A text container such as ``r:Label`` or ``r:Title``.
        r_ns: The DDI-L reusable namespace URI.

    Returns:
        A list of ``(language, text)`` pairs; language may be ``""``.

    ---

    Retourne chaque paire ``(langue, texte)`` d'un élément DDI-L.
    """
    outer = elem.get(XML_LANG) or ""
    inner = elem.findall(f"{{{r_ns}}}Content") + elem.findall(f"{{{r_ns}}}String")
    if inner:
        return [
            (c.get(XML_LANG) or outer, c.text.strip())
            for c in inner
            if c.text and c.text.strip()
        ]
    if elem.text and elem.text.strip():
        return [(outer, elem.text.strip())]
    return []


def pick_language(variants: list[tuple[str, str]], lang: str | None) -> str:
    """Choose the text for ``lang`` from ``(language, text)`` pairs.

    Tries an exact match (``en-IE`` = ``en-IE``), then the same primary
    language (``en`` matches ``en-IE``), then falls back to the first
    text. Matching ignores case.

    Args:
        variants: Pairs from :func:`text_variants`.
        lang: The wanted language, or ``None`` for the first text.

    Returns:
        The chosen text, or ``""`` if there is none.

    Examples:
        >>> pick_language([("en-IE", "Sex"), ("fr", "Sexe")], "fr-CA")
        'Sexe'

    ---

    Choisit le texte pour ``lang`` : correspondance exacte, puis même
    langue principale, puis le premier texte.
    """
    if not variants:
        return ""
    if lang:
        wanted = lang.lower()
        for found, text in variants:
            if found.lower() == wanted:
                return text
        primary = wanted.split("-")[0]
        for found, text in variants:
            if found.lower().split("-")[0] == primary:
                return text
    return variants[0][1]


def find_text(
    elem: etree._Element,
    tag: str,
    r_ns: str,
    lang: str | None = None,
) -> str:
    """Return the text of ``elem``'s ``tag`` children in language ``lang``.

    All direct children named ``tag`` are considered together, so both
    one ``r:Label`` with several ``r:Content`` and several ``r:Label``
    elements work.

    Args:
        elem: The parent element, e.g. a Variable.
        tag: Clark name of the text container, e.g. ``{r}Label``.
        r_ns: The DDI-L reusable namespace URI.
        lang: The wanted language, or ``None`` for the first text.

    Returns:
        The chosen text, or ``""`` if there is none.

    ---

    Retourne le texte des enfants ``tag`` de ``elem`` dans la langue
    ``lang``.
    """
    variants: list[tuple[str, str]] = []
    for child in elem.findall(tag):
        variants.extend(text_variants(child, r_ns))
    return pick_language(variants, lang)


def find_texts(elem: etree._Element, tag: str, r_ns: str) -> Texts:
    """Return every language of ``elem``'s ``tag`` children.

    Like :func:`find_text`, but keeps all languages. When a language
    appears twice, the first text wins.

    Args:
        elem: The parent element, e.g. a Variable.
        tag: Clark name of the text container, e.g. ``{r}Label``.
        r_ns: The DDI-L reusable namespace URI.

    Returns:
        A ``{language: text}`` dict in file order.

    Examples:
        >>> from lxml import etree
        >>> r_ns = "ddi:reusable:3_3"
        >>> variable_elem = etree.fromstring(
        ...     f'<Variable xmlns:r="{r_ns}"><r:Label>'
        ...     '<r:Content xml:lang="en">Sex</r:Content>'
        ...     '<r:Content xml:lang="fr">Sexe</r:Content>'
        ...     "</r:Label></Variable>"
        ... )
        >>> find_texts(variable_elem, f"{{{r_ns}}}Label", r_ns)
        {'en': 'Sex', 'fr': 'Sexe'}

    ---

    Retourne toutes les langues des enfants ``tag`` de ``elem``, sous
    forme de dict ``{langue: texte}`` dans l'ordre du fichier.
    """
    texts: Texts = {}
    for child in elem.findall(tag):
        for found, text in text_variants(child, r_ns):
            texts.setdefault(found, text)
    return texts


def match_language(texts: Texts, lang: str) -> str | None:
    """Return the text for ``lang`` only if that language is present.

    Unlike :func:`pick_language`, this never falls back to another
    language: it is used to decide whether a translation exists.
    Matches exactly, then by primary language (``fr`` matches
    ``fr-CA``), ignoring case.

    Examples:
        >>> match_language({"en": "Sex"}, "fr") is None
        True

    ---

    Retourne le texte pour ``lang`` seulement si cette langue est
    présente, sans repli sur une autre langue.
    """
    if not lang:
        return None
    variants = list(texts.items())
    wanted = lang.lower()
    for found, text in variants:
        if found.lower() == wanted:
            return text
    primary = wanted.split("-")[0]
    for found, text in variants:
        if found.lower().split("-")[0] == primary:
            return text
    return None


def pick_text(texts: Texts, lang: str | None) -> str:
    """Choose the text for ``lang`` from a :data:`Texts` dict.

    Same rules as :func:`pick_language`: exact match, same primary
    language, then the first text.

    ---

    Choisit le texte pour ``lang`` dans un dict :data:`Texts`.
    """
    return pick_language(list(texts.items()), lang)


def first_text(texts: Texts) -> str:
    """Return the first text in file order, or ``""``.

    Used where the result must not depend on the chosen language, such
    as building IDs.

    ---

    Retourne le premier texte dans l'ordre du fichier, ou ``""``.
    """
    return next(iter(texts.values()), "")
