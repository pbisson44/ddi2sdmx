"""Hypothesis strategies for random DDI-L surveys, and a writer for them.

A :class:`Survey` is a plain description of a study: codelists with
codes, and variables that are coded, numeric or text, each with English
and maybe French labels. :func:`write_fragment_instance` turns it into a
DDI-L 3.3 ``FragmentInstance`` file, one Fragment per object, that the
parser reads like a Colectica export.
"""

from __future__ import annotations

from dataclasses import dataclass

from hypothesis import strategies as st
from lxml import etree

AGENCY = "ca.example"
NS = {
    None: "ddi:instance:3_3",
    "r": "ddi:reusable:3_3",
    "l": "ddi:logicalproduct:3_3",
    "pi": "ddi:physicalinstance:3_3",
}
_R = "{ddi:reusable:3_3}"
_L = "{ddi:logicalproduct:3_3}"
_PI = "{ddi:physicalinstance:3_3}"
_I = "{ddi:instance:3_3}"
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


@dataclass(frozen=True)
class Texts:
    """A label: English always, French sometimes."""

    en: str
    fr: str | None


@dataclass(frozen=True)
class CodeSpec:
    """One code: its value and the label of its category."""

    value: str
    label: Texts


@dataclass(frozen=True)
class CodeListSpec:
    """One codelist."""

    id: str
    label: Texts
    codes: tuple[CodeSpec, ...]


@dataclass(frozen=True)
class VariableSpec:
    """One variable: coded (``codelist`` is an index) or not."""

    id: str
    name: str
    label: Texts
    codelist: int | None
    kind: str  # "Code", "Numeric" or "Text"


@dataclass(frozen=True)
class Survey:
    """A whole study."""

    codelists: tuple[CodeListSpec, ...]
    variables: tuple[VariableSpec, ...]


# Text that is valid XML and keeps its meaning after parsing: no control
# characters, no surrogates, and no leading or trailing spaces (parsers
# strip them). Accents, digits, punctuation and other scripts are kept.
_char = st.characters(
    codec="utf-8",
    exclude_categories=("Cc", "Cs", "Co", "Cn", "Zl", "Zp"),
)
_text = st.text(_char, min_size=1, max_size=20).map(str.strip).filter(bool)
_names = (
    st.text(
        st.sampled_from("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdeé_-0123456789 "),
        min_size=1,
        max_size=12,
    )
    .map(str.strip)
    .filter(bool)
)
_values = st.text(st.sampled_from("0123456789ABCabc-_.é"), min_size=1, max_size=4)


def _texts() -> st.SearchStrategy[Texts]:
    return st.builds(Texts, en=_text, fr=st.none() | _text)


@st.composite
def surveys(draw: st.DrawFn, max_variables: int = 6) -> Survey:
    """Draw a survey with at least one coded variable."""
    n_lists = draw(st.integers(1, 3))
    codelists = []
    for i in range(n_lists):
        values = draw(st.lists(_values, min_size=1, max_size=5))
        codes = tuple(CodeSpec(v, draw(_texts())) for v in values)
        codelists.append(CodeListSpec(f"cl-{i}", draw(_texts()), codes))

    n_vars = draw(st.integers(1, max_variables))
    variables = []
    for i in range(n_vars):
        kind = "Code" if i == 0 else draw(st.sampled_from(["Code", "Numeric", "Text"]))
        codelist = draw(st.integers(0, n_lists - 1)) if kind == "Code" else None
        variables.append(
            VariableSpec(f"v-{i}", draw(_names), draw(_texts()), codelist, kind)
        )
    return Survey(tuple(codelists), tuple(variables))


# ---------------------------------------------------------------------------
# Writer
# ---------------------------------------------------------------------------


def _identify(elem: etree._Element, obj_id: str) -> None:
    etree.SubElement(elem, f"{_R}Agency").text = AGENCY
    etree.SubElement(elem, f"{_R}ID").text = obj_id
    etree.SubElement(elem, f"{_R}Version").text = "1"


def _ref(parent: etree._Element, tag: str, obj_id: str, kind: str) -> None:
    ref = etree.SubElement(parent, tag)
    _identify(ref, obj_id)
    etree.SubElement(ref, f"{_R}TypeOfObject").text = kind


def _label(parent: etree._Element, texts: Texts) -> None:
    label = etree.SubElement(parent, f"{_R}Label")
    for lang, text in (("en", texts.en), ("fr", texts.fr)):
        if text is not None:
            content = etree.SubElement(label, f"{_R}Content")
            content.set(_XML_LANG, lang)
            content.text = text


def fragments(survey: Survey) -> list[etree._Element]:
    """Return one ``Fragment`` element per DDI-L object of ``survey``."""
    out: list[etree._Element] = []

    def fragment() -> etree._Element:
        # lxml takes None for the default namespace; its stubs do not say so.
        frag = etree.Element(f"{_I}Fragment", nsmap=NS)  # type: ignore[arg-type]
        out.append(frag)
        return frag

    pi = etree.SubElement(fragment(), f"{_PI}PhysicalInstance")
    _identify(pi, "pi-1")
    _ref(pi, f"{_R}DataRelationshipReference", "dr-1", "DataRelationship")

    dr = etree.SubElement(fragment(), f"{_L}DataRelationship")
    _identify(dr, "dr-1")
    record = etree.SubElement(dr, f"{_L}LogicalRecord")
    _identify(record, "lr-1")
    in_record = etree.SubElement(record, f"{_L}VariablesInRecord")
    for var in survey.variables:
        _ref(in_record, f"{_L}VariableUsedReference", var.id, "Variable")

    for cl in survey.codelists:
        for j, code in enumerate(cl.codes):
            cat = etree.SubElement(fragment(), f"{_L}Category")
            _identify(cat, f"cat-{cl.id}-{j}")
            _label(cat, code.label)
        cl_elem = etree.SubElement(fragment(), f"{_L}CodeList")
        _identify(cl_elem, cl.id)
        _label(cl_elem, cl.label)
        for j, code in enumerate(cl.codes):
            code_elem = etree.SubElement(cl_elem, f"{_L}Code")
            _identify(code_elem, f"c-{cl.id}-{j}")
            _ref(code_elem, f"{_R}CategoryReference", f"cat-{cl.id}-{j}", "Category")
            etree.SubElement(code_elem, f"{_R}Value").text = code.value

    for var in survey.variables:
        var_elem = etree.SubElement(fragment(), f"{_L}Variable")
        _identify(var_elem, var.id)
        name = etree.SubElement(var_elem, f"{_L}VariableName")
        etree.SubElement(name, f"{_R}String").text = var.name
        _label(var_elem, var.label)
        rep = etree.SubElement(var_elem, f"{_L}VariableRepresentation")
        if var.codelist is not None:
            code_rep = etree.SubElement(rep, f"{_R}CodeRepresentation")
            _ref(
                code_rep,
                f"{_R}CodeListReference",
                survey.codelists[var.codelist].id,
                "CodeList",
            )
        elif var.kind == "Numeric":
            num = etree.SubElement(rep, f"{_R}NumericRepresentation")
            etree.SubElement(num, f"{_R}NumericTypeCode").text = "Decimal"
        else:
            etree.SubElement(rep, f"{_R}TextRepresentation")
    return out


def write_fragment_instance(fragment_list: list[etree._Element]) -> bytes:
    """Wrap Fragments in a ``FragmentInstance`` and serialise it."""
    root = etree.Element(f"{_I}FragmentInstance", nsmap=NS)  # type: ignore[arg-type]
    top = etree.SubElement(root, f"{_I}TopLevelReference")
    _identify(top, "pi-1")
    etree.SubElement(top, f"{_R}TypeOfObject").text = "PhysicalInstance"
    for frag in fragment_list:
        root.append(frag)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")
