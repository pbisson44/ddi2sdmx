"""Properties that hold for any DDI-L survey, checked on random ones.

Hypothesis draws surveys with odd names, accents, other scripts,
duplicate code values and missing translations (``tests/strategies.py``),
writes them as DDI-L ``FragmentInstance`` files and converts them.
Run more examples with ``pytest --hypothesis-profile=ci``.
"""

from __future__ import annotations

import random
import tempfile
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from lxml import etree

from ddi2sdmx import convert
from ddi2sdmx.parser.detect import build_ns
from ddi2sdmx.parser.document import parse_document
from ddi2sdmx.transform.validate import schema_errors, structure_errors
from tests.helpers import found
from tests.strategies import Survey, fragments, surveys, write_fragment_instance

WHEN = datetime(2026, 10, 27, 12, 0, tzinfo=UTC)
STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
# Names ddi2sdmx writes itself in French (see sdmx_builder._FIXED_NAMES).
FIXED_FR = ("Concepts pour ", "Période", "Valeur de l'observation", "Flux de données")


@contextmanager
def _file(data: bytes) -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "survey.xml"
        path.write_bytes(data)
        yield path


def _convert(data: bytes, **kwargs: object) -> bytes:
    with _file(data) as path, warnings.catch_warnings():
        warnings.simplefilter("ignore")  # merge and naming notices
        result = convert(path, prepared=WHEN, **kwargs)  # type: ignore[arg-type]
    return result.sdmx_bytes


def _xml(survey: Survey) -> bytes:
    return write_fragment_instance(fragments(survey))


@given(surveys(), st.booleans(), st.booleans())
def test_every_survey_gives_valid_sdmx(
    survey: Survey, bilingual: bool, dataflow: bool
) -> None:
    """Whatever the names and labels, the output is valid SDMX-ML 3.0.

    The schema check covers ID syntax; the structure check covers unique
    artefact, component and code IDs and resolved references.
    """
    lang = ["en", "fr"] if bilingual else "en"
    out = _convert(_xml(survey), lang=lang, dataflow=dataflow, time_dimension=True)
    root = etree.fromstring(out)
    assert schema_errors(root) == []
    assert structure_errors(root) == []
    for codelist in root.iter(f"{STR}Codelist"):
        ids = [c.get("id") for c in codelist.iter(f"{STR}Code")]
        assert len(ids) == len(set(ids))


@given(surveys())
def test_same_input_same_bytes(survey: Survey) -> None:
    """Two conversions of the same file are identical, byte for byte."""
    data = _xml(survey)
    assert _convert(data, lang=["en", "fr"]) == _convert(data, lang=["en", "fr"])


@given(surveys(), st.randoms(use_true_random=False))
def test_fragment_order_does_not_matter(survey: Survey, rnd: random.Random) -> None:
    """References are resolved by ID, so moving Fragments around changes
    nothing, as long as the variables keep their order (it is the order
    of the DSD components)."""
    frags = fragments(survey)
    others = [f for f in frags if f[0].tag.rsplit("}", 1)[1] != "Variable"]
    variables = [f for f in frags if f[0].tag.rsplit("}", 1)[1] == "Variable"]
    rnd.shuffle(others)
    # Put the variables back, in order, at random places among the others.
    mixed = list(others)
    for frag in variables:
        low = (
            mixed.index(variables[variables.index(frag) - 1]) + 1
            if (variables.index(frag) > 0)
            else 0
        )
        mixed.insert(rnd.randint(low, len(mixed)), frag)

    original = _convert(_xml(survey), lang=["en", "fr"])
    shuffled = _convert(write_fragment_instance(mixed), lang=["en", "fr"])
    assert shuffled == original


@given(surveys())
def test_parsing_gives_back_what_was_written(survey: Survey) -> None:
    """Names, labels in both languages and code values survive parsing."""
    with _file(_xml(survey)) as path:
        doc = parse_document(path, build_ns("3.3"), "en")

    assert [v.name for v in doc.variables] == [v.name for v in survey.variables]
    for parsed, spec in zip(doc.variables, survey.variables, strict=True):
        expected = {"en": spec.label.en}
        if spec.label.fr is not None:
            expected["fr"] = spec.label.fr
        assert parsed.labels == expected
        wanted_list = (
            survey.codelists[spec.codelist].id if spec.codelist is not None else None
        )
        assert parsed.codelist_ref == wanted_list

    by_id = {cl.id: cl for cl in doc.codelists}
    for spec_cl in survey.codelists:
        if spec_cl.id in by_id:  # only codelists in use need to be read
            values = [c.value for c in by_id[spec_cl.id].codes]
            assert values == [c.value for c in spec_cl.codes]


@given(surveys())
def test_french_text_is_never_faked(survey: Survey) -> None:
    """Every text tagged French is a French label from the file, or one
    of the few names ddi2sdmx writes itself; English is never relabelled."""
    french = {t.fr for t in _all_texts(survey) if t.fr is not None}
    root = etree.fromstring(_convert(_xml(survey), lang=["en", "fr"]))
    for elem in root.iter(f"{COM}Name", f"{COM}Description"):
        assert elem.get(XML_LANG) in ("en", "fr")
        if elem.get(XML_LANG) == "fr":
            text = found(elem.text)
            assert text in french or text.startswith(FIXED_FR), text


def _all_texts(survey: Survey) -> list:  # type: ignore[type-arg]
    texts = [v.label for v in survey.variables]
    for cl in survey.codelists:
        texts.append(cl.label)
        texts.extend(code.label for code in cl.codes)
    return texts


@settings(max_examples=25)
@given(surveys(), st.sampled_from(["sdmx-ml-2.1", "sdmx-json-2.0"]))
def test_every_survey_is_valid_in_other_formats(survey: Survey, fmt: str) -> None:
    """The 2.1 and JSON writers are as robust as the 3.0 one."""
    from ddi2sdmx.backends import validate_output

    out = _convert(_xml(survey), lang=["en", "fr"], output_format=fmt, dataflow=True)
    validate_output(out, fmt)
