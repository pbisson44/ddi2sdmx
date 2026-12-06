"""Read DDI-Codebook 2.5 and 2.6 files into the shared model.

DDI-Codebook describes one study in a single ``codeBook`` element. It
maps to the shared model like this:

==============================================  ===========================
DDI-Codebook 2.5                                Shared model
==============================================  ===========================
``dataDscr/var`` (``@ID``, ``@name``, ``labl``)  :class:`Variable`
``var/catgry`` (``catValu``, ``labl``)           :class:`CodeList`, :class:`Code`
``var/qstn/qstnLit``                             :class:`QuestionItem`
``var/varFormat`` (``@type``, ``@category``)     representation type
``var/@temporal="Y"``                             the time dimension
``fileDscr`` (and ``var/@files``)                :class:`PhysicalInstance`
``stdyDscr/citation/titlStmt``                   study title and agency
``dataDscr/nCube`` (``dmns``, ``measure``)        :class:`NCube`
``docDscr``, ``stdyDscr`` (their texts)           :class:`StudyText`
==============================================  ===========================

A file without ``fileDscr`` becomes one wave holding every variable.
Texts keep their ``xml:lang``; untagged text takes the language of the
nearest ancestor that has one (usually ``codeBook``).

---

Lit les fichiers DDI-Codebook 2.5 et 2.6 dans le modèle commun : ``var``
donne une variable, ``catgry`` une liste de codes, ``qstnLit`` une
question, ``fileDscr`` une vague et ``nCube`` un tableau agrégé ; les
textes de ``docDscr`` et ``stdyDscr`` documentent l'étude.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from ddi2sdmx.model import (
    Code,
    CodeList,
    DdiDocument,
    NCube,
    PhysicalInstance,
    QuestionItem,
    StudyText,
    Texts,
    Variable,
)
from ddi2sdmx.parser.fragments import iter_objects, source_line
from ddi2sdmx.parser.text import XML_LANG, pick_text

__all__: list[str] = []  # internal module: nothing here is public API

_TYPES = ("var", "fileDscr", "docDscr", "stdyDscr", "nCube")
_STRING = etree.XPath("string()")


def read_codebook(path: Path, version: str, lang: str | None = None) -> DdiDocument:
    """Read a DDI-Codebook file in one streaming pass.

    Args:
        path: The DDI-Codebook XML file.
        version: Its version, from
            :func:`~ddi2sdmx.parser.detect.detect_format` (``"2.5"`` or
            ``"2.6"``).
        lang: Preferred language for the single-language ``label``
            fields. ``None`` takes the first text found.

    Returns:
        A :class:`DdiDocument` with variables, codelists, questions,
        aggregate tables, the study's documentation and one
        PhysicalInstance per data file.

    Raises:
        Ddi2SdmxError: If the file is not valid XML.

    ---

    Lit un fichier DDI-Codebook en un seul passage.
    """
    ns = {"c": f"ddi:codebook:{version.replace('.', '_')}"}
    doc = DdiDocument()
    files: list[tuple[str, Texts]] = []
    var_files: dict[str, list[str]] = {}
    title: Texts = {}
    agency = ""

    study_paths = _study_paths()
    for kind, elem in iter_objects(path, ns, _TYPES):
        if kind in ("docDscr", "stdyDscr"):
            _study_texts(elem, "", study_paths, doc.study)
            if kind == "stdyDscr":
                title, agency = _study(elem)
        elif kind == "fileDscr":
            file_id = elem.get("ID") or f"file-{len(files) + 1}"
            files.append((file_id, _texts(elem, "fileName")))
        elif kind == "nCube":
            doc.ncubes.append(_ncube(elem, lang, len(doc.ncubes) + 1))
        else:
            var = _variable(elem, lang, doc)
            doc.variables.append(var)
            var_files[var.id] = (elem.get("files") or "").split()

    if not files:
        files = [("codebook", title)]
        var_files = {v.id: ["codebook"] for v in doc.variables}

    for file_id, labels in files:
        doc.physical_instances.append(
            PhysicalInstance(
                id=file_id,
                label=pick_text(labels, lang) or file_id,
                agency=agency,
                variable_refs=[
                    v.id for v in doc.variables if file_id in var_files[v.id]
                ],
                labels=labels,
            )
        )
    return doc


def _variable(elem: etree._Element, lang: str | None, doc: DdiDocument) -> Variable:
    """Turn one ``var`` into a Variable, adding its codes and question."""
    var_id = elem.get("ID") or elem.get("name") or f"var-{len(doc.variables) + 1}"
    name = elem.get("name") or var_id
    labels = _texts(elem, "labl", direct=True)
    var = Variable(
        id=var_id,
        name=name,
        label=pick_text(labels, lang) or name,
        labels=labels,
        representation_type=_representation(elem),
        temporal=elem.get("temporal") == "Y",
        line=source_line(elem),
    )

    codes = [
        code
        for code in (_code(c, lang) for c in _children(elem, "catgry"))
        if code is not None
    ]
    if codes:
        codelist = CodeList(
            id=f"{var_id}-categories",
            label=var.label,
            codes=codes,
            labels=dict(labels),
            line=source_line(elem),
        )
        doc.codelists.append(codelist)
        var.codelist_ref = codelist.id
        var.representation_type = "Code"

    question = _first_child(elem, "qstn")
    if question is not None:
        texts = _texts(question, "qstnLit")
        if texts:
            doc.questions[var_id] = QuestionItem(
                id=var_id, text=pick_text(texts, lang), texts=texts
            )
            var.question_ref = var_id
    return var


def _ncube(elem: etree._Element, lang: str | None, number: int) -> NCube:
    """Turn one ``nCube`` into an NCube: its dimensions by rank, its measure.

    A ``dmns`` without a numeric ``@rank`` comes after the ranked ones, in
    file order. The variable references are checked when the table is
    chosen (:func:`~ddi2sdmx.passes.select_ncube`), not here.
    """
    cube_id = elem.get("ID") or elem.get("name") or f"ncube-{number}"
    labels = _texts(elem, "labl", direct=True)
    dims = [d for d in _children(elem, "dmns") if d.get("varRef")]
    ranked = sorted(enumerate(dims), key=lambda pair: _rank(pair[1], pair[0]))
    measures = [m for m in _children(elem, "measure") if m.get("varRef")]
    first = measures[0] if measures else None
    method = first.get("aggrMeth", "") if first is not None else ""
    if method == "other" and first is not None:
        method = first.get("otherAggrMeth") or method
    return NCube(
        id=cube_id,
        name=elem.get("name") or cube_id,
        label=pick_text(labels, lang) or elem.get("name") or cube_id,
        labels=labels,
        dimension_refs=[d.get("varRef", "") for _, d in ranked],
        measure_ref=first.get("varRef", "") if first is not None else "",
        other_measures=[m.get("varRef", "") for m in measures[1:]],
        aggr_meth=method,
        meas_unit=(first.get("measUnit") or "").strip() if first is not None else "",
        scale=(first.get("scale") or "").strip() if first is not None else "",
        line=source_line(elem),
    )


def _rank(dmns: etree._Element, position: int) -> tuple[int, int, int]:
    """Sort key of one ``dmns``: ranked ones first, by rank, then file order."""
    rank = (dmns.get("rank") or "").strip()
    if rank.isdigit():
        return (0, int(rank), position)
    return (1, 0, position)


def _study_paths() -> frozenset[str]:
    """The paths whose whole text is one value of the metadata structure."""
    from ddi2sdmx.metadata import STUDY_PATHS

    return STUDY_PATHS


def _study_texts(
    elem: etree._Element, prefix: str, paths: frozenset[str], out: list[StudyText]
) -> None:
    """Collect the texts of ``elem`` and its descendants, by path.

    An element whose path is in ``paths`` gives its whole text, its
    children's included, and is not looked into. Any other element gives
    its own text, if it has some, so that what the metadata structure
    leaves out can be listed.
    """
    local = etree.QName(elem).localname
    path = f"{prefix}/{local}" if prefix else local
    if path in paths:
        text = _study_value(elem)
        if text:
            out.append(StudyText(path, _lang(elem), text, source_line(elem)))
        return
    own = " ".join((elem.text or "").split())
    if own:
        out.append(StudyText(path, _lang(elem), own, source_line(elem)))
    for child in elem:
        if isinstance(child.tag, str):  # not a comment
            _study_texts(child, path, paths, out)


def _study_value(elem: etree._Element) -> str:
    """The text of a study element, or the date a date element gives."""
    text = " ".join(str(_STRING(elem)).split())
    date = (elem.get("date") or "").strip()
    if text or not date:
        return text
    event = (elem.get("event") or "").strip()
    return f"{event}: {date}" if event else date


def _code(elem: etree._Element, lang: str | None) -> Code | None:
    """Turn one ``catgry`` into a Code; ``None`` if it has no value."""
    value_elem = _first_child(elem, "catValu")
    value = (value_elem.text or "").strip() if value_elem is not None else ""
    if not value:
        return None
    labels = _texts(elem, "labl", direct=True)
    return Code(
        value=value,
        label=pick_text(labels, lang) or value,
        labels=labels,
        line=source_line(elem),
    )


def _representation(elem: etree._Element) -> str:
    """Map ``varFormat`` to Numeric, DateTime or Text."""
    fmt = _first_child(elem, "varFormat")
    if fmt is None:
        return "Text"
    if fmt.get("category") in ("date", "time"):
        return "DateTime"
    return "Numeric" if fmt.get("type") == "numeric" else "Text"


def _study(elem: etree._Element) -> tuple[Texts, str]:
    """Return the study title (all languages) and the agency of its ID."""
    title: Texts = {}
    agency = ""
    for stmt in elem.iter("{*}titlStmt"):
        for child in stmt:
            local = etree.QName(child).localname
            text = (child.text or "").strip()
            if local in ("titl", "parTitl") and text:
                title.setdefault(_lang(child), text)
            elif local == "IDNo" and not agency:
                agency = (child.get("agency") or "").strip()
        break  # the study's own citation comes first
    return title, agency


def _texts(elem: etree._Element, local: str, direct: bool = False) -> Texts:
    """Collect ``local`` texts under ``elem``, keyed by language.

    With ``direct``, only children of ``elem`` count (a ``var``'s
    ``labl``, not the ``labl`` of its categories).
    """
    found = _children(elem, local) if direct else elem.iter(f"{{*}}{local}")
    texts: Texts = {}
    for child in found:
        text = " ".join(str(_STRING(child)).split())
        if text:
            texts.setdefault(_lang(child), text)
    return texts


def _lang(elem: etree._Element) -> str:
    """The ``xml:lang`` of ``elem`` or its nearest ancestor, or ``""``."""
    node: etree._Element | None = elem
    while node is not None:
        value = node.get(XML_LANG)
        if value:
            return value
        node = node.getparent()
    return ""


def _children(elem: etree._Element, local: str) -> list[etree._Element]:
    return [c for c in elem if etree.QName(c).localname == local]


def _first_child(elem: etree._Element, local: str) -> etree._Element | None:
    found = _children(elem, local)
    return found[0] if found else None
