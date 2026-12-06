"""Read everything ddi2sdmx needs from a DDI-L file in one pass.

The individual ``parse_*`` functions each stream the whole file. That
is fine for one object type, but :func:`ddi2sdmx.convert` needs five
of them. :func:`parse_document` reads the file once and returns them
all.

---

Lit en un seul passage tout ce dont ddi2sdmx a besoin dans un fichier
DDI-L.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree

from ddi2sdmx.model import DdiDocument, Texts
from ddi2sdmx.parser.fragments import iter_objects
from ddi2sdmx.parser.physical import (
    parse_dr,
    parse_pi_elem,
)
from ddi2sdmx.parser.question import parse_question_elem
from ddi2sdmx.parser.variable import (
    CODELIST_TYPES,
    parse_category_elem,
    parse_codelist_elem,
    parse_concept_elem,
    parse_variable_elem,
    resolve_code_labels,
    texts_of_category,
)

__all__ = ["parse_document"]


_DOCUMENT_TYPES = {
    "Variable",
    *CODELIST_TYPES,
    "Category",
    "Concept",
    "QuestionItem",
    "PhysicalInstance",
    "DataRelationship",
}


def parse_document(
    path: Path,
    ns: dict[str, str],
    lang: str | None = None,
) -> DdiDocument:
    """Read PhysicalInstances, Variables, CodeLists, Concepts and Questions.

    Streams the file once. Gives the same results as calling
    :func:`~ddi2sdmx.parser.physical.parse_all_physical_instances`,
    :func:`~ddi2sdmx.parser.variable.parse_variables`,
    :func:`~ddi2sdmx.parser.variable.parse_codelists` (with categories),
    :func:`~ddi2sdmx.parser.variable.parse_concepts` and
    :func:`~ddi2sdmx.parser.question.parse_questionnaire` one by one,
    except that a missing PhysicalInstance is not an error here.

    Args:
        path: Path to the DDI-L XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        lang: Language for labels and question text, e.g. ``"fr"``.
            ``None`` takes the first text found.

    Returns:
        A :class:`DdiDocument`.

    Raises:
        Ddi2SdmxError: If the file cannot be parsed as XML.

    ---

    Lit en un seul passage les PhysicalInstances, Variables, CodeLists,
    Concepts et Questions.
    """
    reader = _Reader(ns, lang)
    for type_name, elem in iter_objects(path, ns, _DOCUMENT_TYPES):
        reader.add(type_name, elem)
    resolve_code_labels(reader.doc.codelists, reader.categories, reader.category_texts)
    return reader.doc


@dataclass
class _Reader:
    """Collects the objects of one file into a :class:`DdiDocument`."""

    ns: dict[str, str]
    lang: str | None
    doc: DdiDocument = field(default_factory=DdiDocument)
    categories: dict[str, tuple[str, str]] = field(default_factory=dict)
    category_texts: dict[str, Texts] = field(default_factory=dict)

    def add(self, type_name: str, elem: etree._Element) -> None:
        """Read one object, by its DDI type."""
        if type_name in CODELIST_TYPES:
            self._codelist(elem)
            return
        handlers = {
            "Variable": self._variable,
            "Category": self._category,
            "Concept": self._concept,
            "QuestionItem": self._question,
            "DataRelationship": self._data_relationship,
            "PhysicalInstance": self._physical_instance,
        }
        handlers[type_name](elem)

    def _variable(self, elem: etree._Element) -> None:
        var = parse_variable_elem(elem, self.ns["r"], self.ns["lp"], self.lang)
        if var is not None:
            self.doc.variables.append(var)

    def _codelist(self, elem: etree._Element) -> None:
        cl = parse_codelist_elem(elem, self.ns["r"], self.ns["lp"], self.lang)
        if cl is not None:
            self.doc.codelists.append(cl)

    def _category(self, elem: etree._Element) -> None:
        cat = parse_category_elem(elem, self.ns["r"], self.ns["lp"], self.lang)
        texts = texts_of_category(elem, self.ns["r"])
        if cat is not None and texts is not None:
            self.categories[cat[0]] = cat[1]
            self.category_texts[texts[0]] = texts[1]

    def _concept(self, elem: etree._Element) -> None:
        concept = parse_concept_elem(
            elem, self.ns["r"], self.ns.get("cc", ""), self.lang
        )
        if concept is not None:
            self.doc.concepts[concept.id] = concept

    def _question(self, elem: etree._Element) -> None:
        question = parse_question_elem(elem, self.ns["r"], self.ns["dc"], self.lang)
        if question is not None:
            self.doc.questions[question.id] = question

    def _data_relationship(self, elem: etree._Element) -> None:
        dr = parse_dr(elem, self.ns["r"], self.ns["lp"])
        self.doc.data_relationships[dr.id] = dr

    def _physical_instance(self, elem: etree._Element) -> None:
        self.doc.physical_instances.append(
            parse_pi_elem(elem, self.ns["r"], self.ns["pi"], self.ns["lp"], self.lang)
        )
