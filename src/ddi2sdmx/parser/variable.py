"""Read Variable, CodeList, Category and Concept objects from a DDI-L file.

Variables describe the columns in a dataset. Each variable may
link to a CodeList — a fixed set of allowed values (like
1=Male, 2=Female). This module reads both from a DDI-L file and
returns plain Python dataclasses.

---

Lecture des objets Variable et CodeList depuis un fichier DDI-L.

Les variables décrivent les colonnes d'un ensemble de données. Chaque
variable peut être liée à une CodeList — un ensemble fixe de valeurs
autorisées (comme 1=Homme, 2=Femme). Ce module lit les deux depuis un
fichier DDI-L et retourne des dataclasses Python simples.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from ddi2sdmx.model import Code, CodeList, Concept, Texts, Variable
from ddi2sdmx.parser.fragments import (
    ddi_urn,
    elem_id,
    iter_objects,
    source_line,
)
from ddi2sdmx.parser.text import find_text, find_texts, pick_text

# Classes now live in ddi2sdmx.model; they stay importable from here.
__all__: list[str] = []  # internal module: nothing here is public API


#: Element names of a codelist: ``CodeList`` (DDI-L 3.2, 3.3) and
#: ``CodeScheme`` (DDI-L 3.1).
CODELIST_TYPES = ("CodeList", "CodeScheme")


def parse_variables(
    path: Path, ns: dict[str, str], lang: str | None = None
) -> list[Variable]:
    """Read all Variable elements from a DDI-L file.

    Streams through the file and collects every Variable Fragment.
    Returns a list of :class:`Variable` objects in the order they
    appear in the file.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        lang: Language for labels, e.g. ``"fr"``. ``None`` takes the
            first label found.

    Returns:
        A list of :class:`Variable` objects.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import detect_ddi_version, build_ns
        >>> from ddi2sdmx.parser.variable import parse_variables
        >>> ns = build_ns(detect_ddi_version(Path("LFS.xml")))
        >>> variables = parse_variables(Path("LFS.xml"), ns)
        >>> [v.name for v in variables]
        ['Employment Status', 'Sex', 'Age', 'Region', 'Education Level']

    ---

    Lit tous les éléments Variable d'un fichier DDI-L.

    Diffuse le fichier et collecte chaque Fragment Variable.
    Retourne une liste d'objets :class:`Variable` dans l'ordre
    où ils apparaissent dans le fichier.
    """
    variables: list[Variable] = []
    r_ns = ns["r"]
    lp_ns = ns["lp"]

    for _type, elem in iter_objects(path, ns, {"Variable"}):
        var = parse_variable_elem(elem, r_ns, lp_ns, lang)
        if var is not None:
            variables.append(var)

    return variables


def parse_categories(
    path: Path, ns: dict[str, str], lang: str | None = None
) -> dict[str, tuple[str, str]]:
    """Stream all Category fragments and return a lookup by ID.

    Each entry maps a DDI-L Category ID to a ``(category_name, label)``
    tuple.  ``category_name`` is the text from ``CategoryName/r:String``
    (may be empty); ``label`` is from ``r:Label/r:Content``.

    Pass the returned dict to :func:`parse_codelists` so that
    :class:`Code` labels and SDMX IDs are resolved from the actual
    Category text rather than from the raw UUID reference.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        lang: Language for labels. ``None`` takes the first found.

    Returns:
        A ``{category_id: (cat_name, label)}`` dict.

    ---

    Diffuse tous les fragments Category et retourne une correspondance
    par ID.

    Chaque entrée associe un ID DDI-L de Category à un tuple
    ``(cat_name, label)``.
    """
    cat_labels: dict[str, tuple[str, str]] = {}
    r_ns = ns["r"]
    lp_ns = ns["lp"]

    for _type, elem in iter_objects(path, ns, {"Category"}):
        parsed = parse_category_elem(elem, r_ns, lp_ns, lang)
        if parsed is not None:
            cat_labels[parsed[0]] = parsed[1]

    return cat_labels


def parse_codelists(
    path: Path,
    ns: dict[str, str],
    category_labels: dict[str, tuple[str, str]] | None = None,
    lang: str | None = None,
) -> list[CodeList]:
    """Read all CodeList elements from a DDI-L file.

    Streams through the file and collects every CodeList Fragment.
    Returns a list of :class:`CodeList` objects.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        category_labels: Optional dict from :func:`parse_categories`.
            When provided, :class:`Code` labels are resolved from the
            actual Category text instead of from the raw UUID reference.
        lang: Language for labels. ``None`` takes the first found.

    Returns:
        A list of :class:`CodeList` objects.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import detect_ddi_version, build_ns
        >>> from ddi2sdmx.parser.variable import parse_categories, parse_codelists
        >>> ns = build_ns(detect_ddi_version(Path("LFS.xml")))
        >>> cats = parse_categories(Path("LFS.xml"), ns)
        >>> codelists = parse_codelists(Path("LFS.xml"), ns, cats)
        >>> [cl.id for cl in codelists]
        ['CL_EMPSTAT', 'CL_SEX', 'CL_REGION', 'CL_EDLEVEL']

    ---

    Lit tous les éléments CodeList d'un fichier DDI-L.
    """
    codelists: list[CodeList] = []
    r_ns = ns["r"]
    lp_ns = ns["lp"]

    for _type, elem in iter_objects(path, ns, CODELIST_TYPES):
        cl = parse_codelist_elem(elem, r_ns, lp_ns, lang)
        if cl is not None:
            codelists.append(cl)

    if category_labels:
        resolve_code_labels(codelists, category_labels)
    return codelists


def resolve_code_labels(
    codelists: list[CodeList],
    category_labels: dict[str, tuple[str, str]],
    category_texts: dict[str, Texts] | None = None,
) -> None:
    """Fill code labels and SDMX names from their DDI-L Categories.

    A code points at a Category by ID. This sets the code's ``label``
    to the Category label and its ``sdmx_name`` to the Category name.
    Codes whose Category is unknown are left unchanged.

    Args:
        codelists: Codelists to update in place.
        category_labels: The dict from :func:`parse_categories`.
        category_texts: Optional ``{category_id: {lang: label}}`` to
            fill each code's ``labels`` in every language.

    ---

    Remplit les libellés et noms SDMX des codes à partir de leurs
    Categories DDI-L. Les listes sont modifiées sur place.
    """
    for cl in codelists:
        for code in cl.codes:
            found = category_labels.get(code.category_ref)
            if found is None:
                continue
            cat_name, cat_label = found
            code.label = cat_label or code.label
            code.sdmx_name = cat_name
            if category_texts:
                code.labels = dict(category_texts.get(code.category_ref, {}))


def parse_concepts(
    path: Path, ns: dict[str, str], lang: str | None = None
) -> dict[str, Concept]:
    """Stream all Concept fragments and return a lookup by ID.

    Concept fragments carry a ``ConceptName``, a ``r:Label``, and an
    optional ``r:Description``.  Use the returned dict in
    :func:`~ddi2sdmx.convert` to enrich :class:`Variable` objects whose
    ``concept_ref`` points to a Concept.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        lang: Language for labels. ``None`` takes the first found.

    Returns:
        A ``{concept_id: Concept}`` dict.

    ---

    Diffuse tous les fragments Concept et retourne une correspondance
    par ID.
    """
    concepts: dict[str, Concept] = {}
    r_ns = ns["r"]
    cc_ns = ns.get("cc", "")

    for _type, elem in iter_objects(path, ns, {"Concept"}):
        concept = parse_concept_elem(elem, r_ns, cc_ns, lang)
        if concept is not None:
            concepts[concept.id] = concept

    return concepts


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _ref_id(
    elem: etree._Element, r_ns: str, tag: str, tag_ns: str | None = None
) -> str | None:
    """Find a reference element by tag and return its r:ID text.

    Searches ``elem`` for the first descendant named ``tag`` in
    ``tag_ns`` (the reusable namespace by default), then returns the
    text of its ``r:ID`` child. Returns ``None`` if not found.

    ---

    Cherche un élément de référence par balise et retourne le texte r:ID.
    """
    ref = elem.find(f".//{{{tag_ns or r_ns}}}{tag}")
    if ref is not None:
        id_child = ref.find(f"{{{r_ns}}}ID")
        if id_child is not None and id_child.text:
            return str(id_child.text.strip())
    return None


def parse_category_elem(
    elem: etree._Element,
    r_ns: str,
    lp_ns: str,
    lang: str | None = None,
) -> tuple[str, tuple[str, str]] | None:
    """Parse one Category element into ``(id, (cat_name, label))``."""
    cat_id = elem_id(elem, r_ns)
    if not cat_id:
        return None
    # The name becomes an SDMX code ID, so it must not depend on lang.
    cat_name = find_text(elem, f"{{{lp_ns}}}CategoryName", r_ns)
    label = find_text(elem, f"{{{r_ns}}}Label", r_ns, lang)
    return cat_id, (cat_name, label)


def texts_of_category(elem: etree._Element, r_ns: str) -> tuple[str, Texts] | None:
    """Return a Category's ID and its label in every language."""
    cat_id = elem_id(elem, r_ns)
    if not cat_id:
        return None
    return cat_id, find_texts(elem, f"{{{r_ns}}}Label", r_ns)


def parse_concept_elem(
    elem: etree._Element,
    r_ns: str,
    cc_ns: str,
    lang: str | None = None,
) -> Concept | None:
    """Parse one Concept element into a :class:`Concept`."""
    c_id = elem_id(elem, r_ns)
    if not c_id:
        return None
    name = find_text(elem, f"{{{cc_ns}}}ConceptName", r_ns) if cc_ns else ""
    labels = find_texts(elem, f"{{{r_ns}}}Label", r_ns)
    descriptions = find_texts(elem, f"{{{r_ns}}}Description", r_ns)
    return Concept(
        id=c_id,
        name=name,
        label=pick_text(labels, lang),
        description=pick_text(descriptions, lang),
        labels=labels,
        descriptions=descriptions,
    )


def parse_variable_elem(
    elem: etree._Element,
    r_ns: str,
    lp_ns: str,
    lang: str | None = None,
) -> Variable | None:
    """Parse one Variable element into a :class:`Variable`."""
    var_id = elem_id(elem, r_ns)
    if not var_id:
        return None

    # The name becomes an SDMX ID, so it must not depend on lang.
    name = find_text(elem, f"{{{lp_ns}}}VariableName", r_ns) or find_text(
        elem, f"{{{r_ns}}}VariableName", r_ns
    )
    labels = find_texts(elem, f"{{{r_ns}}}Label", r_ns)
    label = pick_text(labels, lang)

    rep_type = _representation_type(elem, r_ns, lp_ns)

    def ref(*tags: str) -> str | None:
        # References sit in r: (3.2, 3.3) or l: (3.1); the r:ID inside is r:.
        for tag in tags:
            for ns_uri in (r_ns, lp_ns):
                found = _ref_id(elem, r_ns, tag, ns_uri)
                if found:
                    return found
        return None

    return Variable(
        id=var_id,
        name=name or var_id,
        label=label or name or var_id,
        concept_ref=ref("ConceptReference"),
        codelist_ref=ref("CodeListReference", "CodeSchemeReference"),
        question_ref=ref("QuestionReference"),
        representation_type=rep_type,
        labels=labels,
        temporal=elem.get("isTemporal") in ("true", "1"),
        urn=ddi_urn(elem, r_ns, var_id),
        line=source_line(elem),
    )


def _representation_type(elem: etree._Element, r_ns: str, lp_ns: str) -> str:
    """``Code``, ``Numeric``, ``DateTime`` or ``Text`` (the default)."""
    rep_elem = elem.find(f"{{{lp_ns}}}VariableRepresentation")
    if rep_elem is None:
        rep_elem = elem.find(f"{{{lp_ns}}}Representation")
    if rep_elem is None:
        rep_elem = elem.find(f".//{{{r_ns}}}ValueRepresentation")
    if rep_elem is None:
        return "Text"
    # DDI-L 3.2/3.3 use r:*Representation; 3.1 uses l:*Representation.
    for kind, found in (
        ("Code", "CodeRepresentation"),
        ("Numeric", "NumericRepresentation"),
        ("DateTime", "DateTimeRepresentation"),
    ):
        if any(rep_elem.find(f"{{{u}}}{found}") is not None for u in (r_ns, lp_ns)):
            return kind
    return "Text"


def parse_codelist_elem(
    elem: etree._Element,
    r_ns: str,
    lp_ns: str,
    lang: str | None = None,
) -> CodeList | None:
    """Parse one CodeList element into a :class:`CodeList`.

    Code labels are the Category IDs until
    :func:`resolve_code_labels` fills them in.
    """
    cl_id = elem_id(elem, r_ns)
    if not cl_id:
        return None

    labels = find_texts(elem, f"{{{r_ns}}}Label", r_ns)
    if not labels:
        cit = elem.find(f"{{{r_ns}}}Citation")
        if cit is not None:
            labels = find_texts(cit, f"{{{r_ns}}}Title", r_ns)
    for name_tag in ("CodeListName", "CodeSchemeName"):
        for ns_uri in (r_ns, lp_ns):
            labels = labels or find_texts(elem, f"{{{ns_uri}}}{name_tag}", r_ns)

    codes: list[Code] = []
    _collect_codes(elem, r_ns, lp_ns, "", codes)
    return CodeList(
        id=cl_id,
        label=pick_text(labels, lang) or cl_id,
        codes=codes,
        labels=labels,
        urn=ddi_urn(elem, r_ns, cl_id),
        line=source_line(elem),
    )


def _collect_codes(
    parent: etree._Element,
    r_ns: str,
    lp_ns: str,
    parent_value: str,
    out: list[Code],
) -> None:
    """Append the codes under ``parent`` to ``out``, flattening nesting."""
    for ns_uri in (lp_ns, r_ns):
        for code_elem in parent.findall(f"{{{ns_uri}}}Code"):
            code = _parse_code_elem(code_elem, r_ns, lp_ns)
            if code is None:
                continue
            code.parent = parent_value
            out.append(code)
            _collect_codes(code_elem, r_ns, lp_ns, code.value, out)


def _parse_code_elem(
    elem: etree._Element,
    r_ns: str,
    lp_ns: str,
) -> Code | None:
    """Parse one Code element (its own children only, not nested codes).

    DDI-L 3.2 and 3.3 put ``Value`` and ``CategoryReference`` in the
    reusable namespace; DDI-L 3.1 puts them in the logical product one.
    """
    value = elem.get("codeValue") or elem.get("value") or ""
    cat_ref_id = ""
    for ns_uri in (r_ns, lp_ns):
        val_elem = elem.find(f"{{{ns_uri}}}Value")
        if not value and val_elem is not None and val_elem.text:
            value = val_elem.text.strip()
        ref = elem.find(f"{{{ns_uri}}}CategoryReference")
        if not cat_ref_id and ref is not None:
            id_child = ref.find(f"{{{r_ns}}}ID")
            if id_child is not None and id_child.text:
                cat_ref_id = id_child.text.strip()
    if not value:
        return None
    return Code(
        value=value,
        label=cat_ref_id or value,
        category_ref=cat_ref_id,
        urn=ddi_urn(elem, r_ns, elem_id(elem, r_ns)),
        line=source_line(elem),
    )
