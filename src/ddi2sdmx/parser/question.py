"""Read QuestionItem elements from a DDI-L questionnaire file.

A DDI-L questionnaire file holds the question text that was shown to
survey respondents. Linking questions to variables makes the SDMX
output richer — concept descriptions get the actual question wording.

---

Lecture des éléments QuestionItem d'un fichier de questionnaire DDI-L.

Un fichier de questionnaire DDI-L contient le texte des questions
posées aux répondants d'une enquête. Lier les questions aux variables
enrichit la sortie SDMX — les descriptions de concepts obtiennent le
libellé exact des questions.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from ddi2sdmx.model import QuestionItem, Texts
from ddi2sdmx.parser.fragments import elem_id, iter_objects
from ddi2sdmx.parser.text import XML_LANG, pick_text

# Classes now live in ddi2sdmx.model; they stay importable from here.
__all__: list[str] = []  # internal module: nothing here is public API


def parse_questionnaire(
    path: Path,
    ns: dict[str, str],
    needed_q_ids: set[str] | None = None,
    lang: str | None = None,
) -> dict[str, QuestionItem]:
    """Read QuestionItem elements from a DDI-L questionnaire file.

    Returns a dict mapping question ID to :class:`QuestionItem`.
    If ``needed_q_ids`` is given, only those IDs are collected. This
    makes parsing faster when you only need a small subset of questions.

    Args:
        path: Path to the DDI-L questionnaire XML file.
        ns: Namespace map from
            :func:`ddi2sdmx.parser.detect.build_ns`.
        needed_q_ids: Optional set of question IDs to collect.
            Pass ``None`` to collect every question in the file.
        lang: Language for question text. ``None`` takes the first.

    Returns:
        A dict of question ID → :class:`QuestionItem`.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx.parser.detect import detect_ddi_version, build_ns
        >>> from ddi2sdmx.parser.question import parse_questionnaire
        >>> ns = build_ns(detect_ddi_version(Path("LFS.xml")))
        >>> questions = parse_questionnaire(Path("Ireland_LabourSurvey.xml"), ns)
        >>> print(questions["Q_SEX"].text)
        What is your sex? Male or Female.

    ---

    Lit les éléments QuestionItem d'un fichier de questionnaire DDI-L.

    Retourne un dict associant l'ID de question à :class:`QuestionItem`.
    Si ``needed_q_ids`` est fourni, seuls ces IDs sont collectés.

    Args:
        path: Chemin vers le fichier XML du questionnaire DDI-L.
        ns: Carte d'espaces de noms.
        needed_q_ids: Ensemble optionnel d'IDs de questions à collecter.
            Passer ``None`` pour tout collecter.

    Returns:
        Un dict ID de question → :class:`QuestionItem`.
    """
    r_ns = ns["r"]
    dc_ns = ns["dc"]

    questions: dict[str, QuestionItem] = {}

    for _type, elem in iter_objects(path, ns, {"QuestionItem"}):
        question = parse_question_elem(elem, r_ns, dc_ns, lang)
        if question is None:
            continue

        if needed_q_ids is not None and question.id not in needed_q_ids:
            continue

        questions[question.id] = question

    return questions


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def parse_question_elem(
    elem: etree._Element,
    r_ns: str,
    dc_ns: str,
    lang: str | None = None,
) -> QuestionItem | None:
    """Parse one QuestionItem element, or return ``None`` without an ID."""
    q_id = elem_id(elem, r_ns)
    if not q_id:
        return None
    texts = _question_texts(elem, r_ns, dc_ns)
    return QuestionItem(id=q_id, text=pick_text(texts, lang), texts=texts)


def _question_texts(
    elem: etree._Element,
    r_ns: str,
    dc_ns: str,
) -> Texts:
    """Return a QuestionItem's text in every language, ``{lang: text}``.

    Each ``QuestionText`` gives one language. Its language comes from
    ``audienceLanguage`` or ``xml:lang`` on the QuestionText, or else
    from ``xml:lang`` on its ``Text``. The literal text pieces inside
    one QuestionText are joined with spaces. Without any QuestionText,
    the first ``r:Text`` is used.
    """
    texts: Texts = {}
    for qt in elem.findall(f"{{{dc_ns}}}QuestionText"):
        qt_lang = qt.get("audienceLanguage") or qt.get(XML_LANG) or ""
        pieces: list[str] = []
        text_lang = ""
        for t in qt.iter(f"{{{dc_ns}}}Text", f"{{{r_ns}}}Text"):
            if t.text and t.text.strip():
                pieces.append(t.text.strip())
                text_lang = text_lang or t.get(XML_LANG) or ""
        if pieces:
            texts.setdefault(qt_lang or text_lang, " ".join(pieces))
    if not texts:
        for t in elem.iter(f"{{{r_ns}}}Text"):
            if t.text and t.text.strip():
                texts[t.get(XML_LANG) or ""] = t.text.strip()
                break
    return texts
