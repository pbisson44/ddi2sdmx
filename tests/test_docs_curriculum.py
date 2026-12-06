"""The course pages keep their shape, and every command on them works.

Two kinds of test:

- **Structure.** Each module has a description, numbered objectives, the
  prerequisites, time and "new in this module" lines, exercises and quiz
  questions tagged with the objectives they practise, an answer under each,
  and a "Check yourself" line per objective. The English and French pages
  have the same objectives, exercises and questions, and the index lists
  every module with the times the module gives.
- **Execution.** Every block on each course page runs, in order, in a
  fresh folder where ``ddi2sdmx demo --with-inputs`` has run, like a
  learner's course folder, under the rules of :mod:`tests.docs_harness`.
  French pages run with ``LANG=fr_CA.UTF-8``.

---

Les pages du cours gardent leur forme, et chaque commande qu'elles montrent
fonctionne.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.docs_harness import run_page

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "fr")
COURSE = {lang: ROOT / "docs" / lang / "curriculum" for lang in LANGS}
MODULES = sorted(p.name for p in COURSE["en"].glob("module-*.md"))
PAGES = sorted(p.name for p in COURSE["en"].glob("*.md"))

TIME = {
    "en": re.compile(
        r"^\*\*Time:\*\* (\d+) min self-paced / (\d+) min instructor-led\.$", re.M
    ),
    "fr": re.compile(
        r"^\*\*Durée :\*\* (\d+) min en autonomie / (\d+) min avec instructeur\.$",
        re.M,
    ),
}
WORDS: dict[str, dict[str, str]] = {
    "en": {
        "objectives": '!!! info "Learning objectives"',
        "prerequisites": "**Prerequisites:**",
        "new": "**New in this module:**",
        "exercises": "Exercises",
        "exercise": "Exercise",
        "answer": '??? success "Answer"',
        "check": "Check yourself",
    },
    "fr": {
        "objectives": '!!! info "Objectifs d\'apprentissage"',
        "prerequisites": "**Prérequis :**",
        "new": "**Nouveau dans ce module :**",
        "exercises": "Exercices",
        "exercise": "Exercice",
        "answer": '??? success "Réponse"',
        "check": "Faites le point",
    },
}

_FRONT_MATTER = re.compile(r"\A---\ndescription: (?:>-\n(?:  \S.*\n)+|\S.*\n)---\n")
_OBJECTIVE = re.compile(r"^    - \*\*O(\d+)\.\*\* ", re.M)
_TAGS = r"\((O\d+(?:, O\d+)*)\)"
_QUESTION = re.compile(rf'^\?\?\?\+ question "Question (\d+) {_TAGS} ?: .+"$')
_MODULE_LINK = re.compile(r"\]\((module-\d\d-[\w-]+\.md)\)")


def _page(lang: str, name: str) -> str:
    return (COURSE[lang] / name).read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    """The body of the ``## heading`` section, up to the next ``##``."""
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, f"no '## {heading}' section"
    return match.group(1)


@dataclass
class Module:
    """What the structure tests read from one module page."""

    objectives: list[int]
    times: tuple[int, int]
    prerequisites: list[str]
    exercises: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    checks: list[int] = field(default_factory=list)


def _tags(text: str) -> set[int]:
    return {int(t) for t in re.findall(r"O(\d+)", text)}


def _read_module(lang: str, name: str) -> Module:
    words = WORDS[lang]
    text = _page(lang, name)
    assert _FRONT_MATTER.match(text), "front matter with a description"
    head = text.split("\n## ", 1)[0]
    assert words["objectives"] in head
    assert words["prerequisites"] in head
    assert words["new"] in head
    time = TIME[lang].search(head)
    assert time, "the Time line"
    prereq_line = next(
        line for line in head.splitlines() if line.startswith(words["prerequisites"])
    )
    module = Module(
        objectives=[int(n) for n in _OBJECTIVE.findall(head)],
        times=(int(time.group(1)), int(time.group(2))),
        prerequisites=_MODULE_LINK.findall(prereq_line),
    )

    exercises = _section(text, words["exercises"])
    assert '!!! example "' in exercises.split(f"**{words['exercise']} 1 ")[0]
    numbered = re.compile(rf"^\*\*{words['exercise']} (\d+) {_TAGS}\.\*\*", re.M)
    found = numbered.findall(exercises)
    assert [int(n) for n, _ in found] == list(range(1, len(found) + 1))
    module.exercises = [tags for _, tags in found]
    # An answer under every exercise, before the next one.
    for part in numbered.split(exercises)[3::3]:
        assert re.search(rf"^{re.escape(words['answer'])}$", part, re.M), part[:80]

    quiz = _section(text, "Quiz")
    lines = quiz.splitlines()
    numbers = []
    for i, line in enumerate(lines):
        match = _QUESTION.match(line)
        if match:
            numbers.append(int(match.group(1)))
            module.questions.append(match.group(2))
            rest = []
            for after in lines[i + 1 :]:
                if after.startswith("???+ question"):
                    break
                rest.append(after)
            assert f"    {words['answer']}" in rest, line
    assert numbers == list(range(1, len(numbers) + 1))

    check = _section(text, words["check"])
    module.checks = [int(n) for n in re.findall(r"\(O(\d+)\)\s*$", check, re.M)]
    assert check.count("- [ ] ") == len(module.checks)
    return module


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("name", MODULES)
def test_a_module_has_the_course_shape(lang: str, name: str) -> None:
    module = _read_module(lang, name)
    n = len(module.objectives)
    assert module.objectives == list(range(1, n + 1)), "O1, O2... in order"
    assert n >= 3
    assert module.exercises, "at least one exercise"
    assert len(module.questions) >= 3, "at least three quiz questions"
    practised = set().union(*(_tags(t) for t in module.exercises + module.questions))
    assert practised <= set(module.objectives), "a tag names an objective"
    assert practised == set(module.objectives), "every objective is practised"
    assert module.checks == module.objectives, "one Check yourself line each"


@pytest.mark.parametrize("name", MODULES)
def test_english_and_french_modules_match(name: str) -> None:
    en, fr = _read_module("en", name), _read_module("fr", name)
    assert fr.objectives == en.objectives
    assert fr.times == en.times
    assert fr.prerequisites == en.prerequisites
    assert fr.exercises == en.exercises
    assert fr.questions == en.questions


@pytest.mark.parametrize("lang", LANGS)
def test_both_languages_have_the_same_course_pages(lang: str) -> None:
    assert sorted(p.name for p in COURSE[lang].glob("*.md")) == PAGES


@pytest.mark.parametrize("lang", LANGS)
def test_the_index_lists_every_module_with_its_times(lang: str) -> None:
    index = _page(lang, "index.md")
    row = (
        r"^\| (\d+) \| \[[^]]+\]\((module-[\w-]+\.md)\)[^|]*"
        r" \| (\d+) min \| (\d+) min \|"
    )
    rows = re.findall(row, index, re.M)
    assert [page for _, page, _, _ in rows] == MODULES, "every module, in order"
    for number, page, alone, led in rows:
        assert page.startswith(f"module-{int(number):02d}-")
        assert _read_module(lang, page).times == (int(alone), int(led)), page


# -- Running the pages ----------------------------------------------------


@pytest.mark.course
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("name", PAGES)
def test_the_commands_on_a_course_page_work(
    lang: str, name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_page(COURSE[lang] / name, lang, tmp_path, monkeypatch)
