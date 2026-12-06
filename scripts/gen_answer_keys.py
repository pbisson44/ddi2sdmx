"""Write the course's answer-key pages from the modules.

    uv run python scripts/gen_answer_keys.py           # rewrite the pages
    uv run python scripts/gen_answer_keys.py --check   # fail if they are stale

Each module carries its own answers: a folded ``??? success`` block under
every exercise and quiz question, which is what a learner working alone
wants. Instructors also want every answer on one page. A hand-kept copy
drifts, so ``docs/<lang>/curriculum/answer-keys.md`` is generated from the
modules. ``tests/test_docs_site.py`` fails when it no longer matches them.

---

Écrit les pages du corrigé du cours à partir des modules ; ``--check``
échoue si elles ne sont plus à jour.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    lang: ROOT / "docs" / lang / "curriculum" / "answer-keys.md"
    for lang in ("en", "fr")
}

_TEXT = {
    "en": {
        "description": (
            "Every exercise solution and quiz answer of the ddi2sdmx course on "
            "one page, for instructors."
        ),
        "title": "Answer keys",
        "intro": (
            "Every exercise solution and quiz answer of the course, on one page, "
            "for instructors. Learners working through a module can open the "
            "answer under each exercise and question instead."
        ),
        "generated": (
            "This page is generated from the modules by "
            "`scripts/gen_answer_keys.py`, so it always matches them."
        ),
        "exercises": "Exercises",
        "exercise": "Exercise",
        "answer": "Answer",
    },
    "fr": {
        "description": (
            "Toutes les solutions des exercices et les réponses des quiz du cours "
            "ddi2sdmx sur une page, pour les instructeurs."
        ),
        "title": "Corrigés",
        "intro": (
            "Toutes les solutions des exercices et les réponses des quiz du cours, "
            "sur une page, pour les instructeurs. Les apprenants qui suivent un "
            "module peuvent plutôt ouvrir la réponse sous chaque exercice et "
            "question."
        ),
        "generated": (
            "Cette page est générée à partir des modules par "
            "`scripts/gen_answer_keys.py` : elle leur correspond toujours."
        ),
        "exercises": "Exercices",
        "exercise": "Exercice",
        "answer": "Réponse",
    },
}

_HEADING = re.compile(r"^(#{1,6}) (.+?)\s*$")
_FENCE = re.compile(r"^ *```")
_QUESTION = re.compile(r'^\?\?\?\+ question "(?P<title>.*)"\s*$')


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _block(lines: list[str], start: int) -> tuple[list[str], int]:
    """The dedented body of the admonition opened at ``start``, and its end."""
    depth = _indent(lines[start]) + 4
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or _indent(lines[end]) >= depth):
        end += 1
    body = [line[depth:] if line.strip() else "" for line in lines[start + 1 : end]]
    while body and not body[-1]:
        body.pop()
    return body, end


def _sections(lines: list[str]) -> dict[str, list[str]]:
    """The lines of each ``##`` section, by heading (fenced code ignored)."""
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    fenced = False
    for line in lines:
        if _FENCE.match(line):
            fenced = not fenced
        heading = _HEADING.match(line)
        if not fenced and heading and len(heading.group(1)) == 2:
            current = sections.setdefault(heading.group(2), [])
            continue
        if current is not None:
            current.append(line)
    return sections


def _exercises(lines: list[str], words: dict[str, str]) -> list[str]:
    label = re.compile(rf"^\*\*({re.escape(words['exercise'])} \d+ \(O[^)]*\))\.\*\*")
    answer = f'??? success "{words["answer"]}"'
    out: list[str] = []
    current = ""
    i = 0
    while i < len(lines):
        found = label.match(lines[i])
        if found:
            current = found.group(1)
        if lines[i] == answer:
            body, i = _block(lines, i)
            out += [f"#### {current}", "", *body, ""]
            continue
        i += 1
    return out


def _quiz(lines: list[str], words: dict[str, str]) -> list[str]:
    answer = f'??? success "{words["answer"]}"'
    out: list[str] = []
    i = 0
    while i < len(lines):
        question = _QUESTION.match(lines[i])
        if not question:
            i += 1
            continue
        body, i = _block(lines, i)
        start = body.index(answer)
        out += [f"#### {question.group('title')}", "", *_block(body, start)[0], ""]
    return out


def _module(path: Path, words: dict[str, str]) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next(m.group(2) for line in lines if (m := _HEADING.match(line)))
    sections = _sections(lines)
    out = [f"## [{title}]({path.name})", ""]
    out += [f"### {words['exercises']}", ""]
    out += _exercises(sections[words["exercises"]], words)
    out += ["### Quiz", ""]
    out += _quiz(sections["Quiz"], words)
    return "\n".join(out).rstrip() + "\n"


def render(lang: str) -> str:
    """Return the answer-key page for ``lang`` (``"en"`` or ``"fr"``)."""
    words = _TEXT[lang]
    head = "\n".join(
        [
            "---",
            "description: >-",
            *(f"  {line}" for line in _wrap(words["description"])),
            "---",
            "",
            f"# {words['title']}",
            "",
            *_wrap(words["intro"]),
            "",
            *_wrap(words["generated"]),
            "",
            # The modules run these answers; out of context they would not.
            "<!-- docs-test: skip-page each answer runs on its module page -->",
            "",
            "",
        ]
    )
    modules = sorted(PAGES[lang].parent.glob("module-*.md"))
    return head + "\n---\n\n".join(_module(path, words) for path in modules)


def _wrap(text: str, width: int = 76) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}" if line else word
    return [*lines, line]


def main(argv: list[str] | None = None) -> int:
    """Rewrite the pages, or with ``--check`` report the stale ones."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--check", action="store_true", help="fail if stale")
    args = parser.parse_args(argv)
    stale = []
    for lang, page in PAGES.items():
        text = render(lang)
        current = page.read_text(encoding="utf-8") if page.exists() else ""
        if current == text:
            continue
        if args.check:
            stale.append(page)
        else:
            page.write_text(text, encoding="utf-8")
            print(f"wrote {page.relative_to(ROOT)}")
    for page in stale:
        print(
            f"{page.relative_to(ROOT)} is stale: "
            "run uv run python scripts/gen_answer_keys.py",
            file=sys.stderr,
        )
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
