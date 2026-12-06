"""A search engine for DDI metadata across files, languages and typos.

:class:`Catalog` indexes the variables, codelists, codes, concepts and
questions of any number of DDI files (DDI-L or DDI-Codebook) in SQLite,
and answers free-text queries:

- **Full text.** SQLite FTS5 with BM25 ranking, names weighted above
  labels above question text. Accents and case are folded, so
  ``region`` finds ``Région``.
- **Typos.** Query words absent from the index are matched to the
  closest indexed words (rapidfuzz, or difflib without it):
  ``employmnet`` finds ``employment``.
- **English and French.** Items labelled in both languages teach the
  index which words translate each other (co-occurrence across the two
  labels of the same item), so a French query also finds English-only
  labels, and the reverse. Nothing is translated by a model.
- **Embeddings (optional).** Any :class:`Embedder` adds vector similarity;
  :class:`HashingEmbedder` (character n-grams, no download) ships.
- **Learning to rank.** Every result is scored from a few features (BM25,
  query coverage, name match, fuzzy similarity, vector similarity).
  :meth:`Catalog.record_choice` stores which result a person picked for a
  query, and :meth:`Catalog.train` fits the weights to those choices
  (logistic regression); until then, sensible defaults apply.
- **Graph.** Variables link to their codelist, concept, question and
  waves; :meth:`Catalog.neighbours` and :meth:`Catalog.to_dot` show them.

The index can live in memory or in a file reused across sessions.

---

Un moteur de recherche pour les métadonnées DDI : plein texte, fautes de
frappe, anglais et français appris du corpus, vecteurs facultatifs,
classement qui apprend des choix, et graphe des liens.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import math
import re
import sqlite3
import unicodedata
import warnings
from array import array
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.model import DdiDocument, Texts

__all__ = ["FEATURES", "Catalog", "Embedder", "HashingEmbedder", "Hit"]

#: Ranking features, in the order of the weights.
FEATURES = ("bm25", "coverage", "name", "fuzzy", "vector", "bias")

#: Default weights: reasonable before any choice has been recorded.
_DEFAULT_WEIGHTS = (1.0, 3.0, 2.0, 1.5, 2.0, 0.0)

# kind, ident, name, label, texts, body, data
_Row = tuple[str, str, str, str, Texts, str, dict[str, str]]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS docs(
    id INTEGER PRIMARY KEY, key TEXT UNIQUE, kind TEXT, ident TEXT,
    name TEXT, label TEXT, file TEXT, data TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(
    name, en, fr, other, body, tokenize="unicode61 remove_diacritics 2");
CREATE VIRTUAL TABLE IF NOT EXISTS vocab USING fts5vocab(fts, 'row');
CREATE TABLE IF NOT EXISTS edges(src TEXT, dst TEXT, kind TEXT);
CREATE TABLE IF NOT EXISTS vectors(key TEXT PRIMARY KEY, vec BLOB);
CREATE TABLE IF NOT EXISTS align(term TEXT, other TEXT, score REAL);
CREATE TABLE IF NOT EXISTS feedback(query TEXT, key TEXT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS files(name TEXT PRIMARY KEY, path TEXT);
"""

# Words too common to carry meaning, in English and French.
_STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "de",
        "des",
        "du",
        "for",
        "from",
        "in",
        "is",
        "it",
        "la",
        "le",
        "les",
        "of",
        "on",
        "or",
        "the",
        "to",
        "with",
        "et",
        "en",
        "au",
        "aux",
        "un",
        "une",
        "ou",
        "par",
        "pour",
        "sur",
        "dans",
        "est",
        "ce",
        "cette",
        "que",
        "qui",
        "vous",
        "your",
        "you",
        "avez",
        "have",
        "has",
    ]
)


def fold(text: str) -> str:
    """Lower case, accents removed: how the index compares words."""
    plain = unicodedata.normalize("NFKD", text)
    return "".join(c for c in plain if not unicodedata.combining(c)).casefold()


def words(text: str) -> list[str]:
    """The folded words of ``text`` (letters and digits)."""
    return re.findall(r"[0-9a-z]+", fold(text))


class Embedder(Protocol):
    """Turns texts into vectors; similar meaning, similar direction."""

    @property
    def name(self) -> str:
        """Identifies the model, so vectors are never mixed across models."""
        ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """One vector per text, all the same length."""
        ...


@dataclass(frozen=True)
class HashingEmbedder:
    """Character n-grams hashed into a fixed-size, normalised vector.

    Needs no model and gives the same vector everywhere. It sees spelling,
    not meaning: ``employment`` is close to ``employed`` and
    ``unemployment``. Plug in a real sentence embedder for meaning.
    """

    dim: int = 256
    n: int = 3
    name: str = "hashing-3gram-256"

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """One vector per text in ``texts``, in order."""
        out: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self.dim
            for word in words(text):
                padded = f"#{word}#"
                for i in range(max(1, len(padded) - self.n + 1)):
                    digest = hashlib.blake2b(
                        padded[i : i + self.n].encode(), digest_size=8
                    ).digest()
                    h = int.from_bytes(digest, "little")
                    vec[h % self.dim] += 1.0 if h >> 63 else -1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


@dataclass(frozen=True, slots=True)
class Hit:
    """One search result.

    Attributes:
        key: Stable key, ``file:kind:id``.
        kind: ``variable``, ``codelist``, ``code``, ``concept`` or
            ``question``.
        ident: The DDI ID (for a code: ``codelist/value``).
        name: Its name (variable name, code value...).
        label: Its label, in the first language that has one.
        file: The file it comes from.
        score: Ranking score; higher is better.
        features: The feature values behind the score.
    """

    key: str
    kind: str
    ident: str
    name: str
    label: str
    file: str
    score: float
    features: tuple[float, ...] = field(repr=False, default=())


def _split_texts(texts: Texts) -> tuple[str, str, str]:
    en = " ".join(t for lang, t in texts.items() if lang.lower().startswith("en"))
    fr = " ".join(t for lang, t in texts.items() if lang.lower().startswith("fr"))
    other = " ".join(
        t for lang, t in texts.items() if not lang.lower().startswith(("en", "fr"))
    )
    return en, fr, other


class Catalog:
    """A searchable index of DDI metadata.

    Args:
        path: SQLite file to keep the index in; ``None`` keeps it in
            memory.
        embedder: Optional vector model, used when indexing and searching.

    Examples:
        >>> from ddi2sdmx.search import Catalog
        >>> cat = Catalog()
        >>> cat.add_file("LFS.xml")  # how many items it indexed
        27
        >>> [h.key for h in cat.search("sexe", limit=2)]  # a typo, in French
        ['LFS.xml:variable:V_SEX', 'LFS.xml:codelist:CL_SEX']
        >>> cat.close()

    ---

    Un index de recherche des métadonnées DDI.
    """

    def __init__(
        self, path: Path | str | None = None, embedder: Embedder | None = None
    ) -> None:
        """Open the catalog in the file ``path``, or in memory.

        ``embedder`` adds vector ranking (``--vectors``); without it, words only.
        """
        self._db = sqlite3.connect(":memory:" if path is None else str(path))
        self._db.executescript(_SCHEMA)
        self.embedder = embedder
        self._vocab: list[str] | None = None

    def close(self) -> None:
        """Close the index file."""
        self._db.close()

    def __enter__(self) -> Catalog:
        """Use the catalog in a ``with`` block; it is closed at the end."""
        return self

    def __exit__(self, *_: object) -> None:
        """Close the catalog."""
        self.close()

    # -- building ----------------------------------------------------------

    def add_file(self, path: Path | str, lang: str | None = None) -> int:
        """Index every item of a DDI file; return how many were added.

        Items are keyed by file name, so indexing the same file again
        replaces its items. A file with the same name from another folder
        replaces them too, with a warning that names both folders.

        Raises:
            Ddi2SdmxError: If the file cannot be read.
        """
        from ddi2sdmx.frontends import read_document

        path = Path(path)
        _fmt, doc = read_document(path, lang)
        where = str(path.resolve())
        row = self._db.execute(
            "SELECT path FROM files WHERE name = ?", (path.name,)
        ).fetchone()
        if row is not None and row[0] != where:
            # Choices made on the other file's items do not carry over.
            self._db.execute(
                "DELETE FROM feedback WHERE substr(key, 1, ?) = ?",
                (len(path.name) + 1, f"{path.name}:"),
            )
            warnings.warn(
                f"{path.name} from {path.resolve().parent} replaces the "
                f"{path.name} indexed from {Path(row[0]).parent}: the index "
                "keeps one file per name.",
                UserWarning,
                stacklevel=2,
            )
        n = self.add_document(doc, path.name)
        self._db.execute("INSERT INTO files VALUES (?, ?)", (path.name, where))
        self._db.commit()
        return n

    def add_document(self, doc: DdiDocument, source: str) -> int:
        """Index a document read elsewhere, under the name ``source``."""
        stem = source
        self._forget(stem)
        # Edges in the same order as always: variables, waves, codes.
        rows = self._variable_rows(doc, stem)
        self._add_waves(doc, stem)
        rows += self._codelist_rows(doc, stem)
        rows += _concept_and_question_rows(doc)
        for row in rows:
            self._add_row(stem, row)
        # A recorded choice whose item is gone can no longer be learnt from.
        self._db.execute("DELETE FROM feedback WHERE key NOT IN (SELECT key FROM docs)")
        if self.embedder is not None:
            self._db.execute(
                "INSERT OR REPLACE INTO meta VALUES ('embedder', ?)",
                (self.embedder.name,),
            )
        self._learn_translations()
        self._db.commit()
        self._vocab = None
        return len(rows)

    def _variable_rows(self, doc: DdiDocument, stem: str) -> list[_Row]:
        """A row per variable, with its question and concept text as body."""
        rows: list[_Row] = []
        for var in doc.variables:
            q = doc.questions.get(var.question_ref or "")
            body = " ".join(q.texts.values()) if q else ""
            concept = doc.concepts.get(var.concept_ref or "")
            if concept:
                body += " " + " ".join(concept.labels.values())
            rows.append(("variable", var.id, var.name, var.label, var.labels, body, {}))
            for target, kind in (
                (var.codelist_ref, "codelist"),
                (var.concept_ref, "concept"),
                (var.question_ref, "question"),
            ):
                if target:
                    self._edge(
                        f"{stem}:variable:{var.id}", f"{stem}:{kind}:{target}", kind
                    )
        return rows

    def _codelist_rows(self, doc: DdiDocument, stem: str) -> list[_Row]:
        """A row per codelist and per code, linked to each other."""
        rows: list[_Row] = []
        for cl in doc.codelists:
            rows.append(("codelist", cl.id, cl.id, cl.label, cl.labels, "", {}))
            for code in cl.codes:
                ident = f"{cl.id}/{code.value}"
                rows.append(
                    ("code", ident, code.value, code.label, code.labels, cl.label, {})
                )
                self._edge(f"{stem}:codelist:{cl.id}", f"{stem}:code:{ident}", "code")
        return rows

    def _add_waves(self, doc: DdiDocument, stem: str) -> None:
        """Each wave, linked to its variables (waves are not searched)."""
        for pi in doc.physical_instances:
            for var in doc.variables_of(pi):
                self._edge(f"{stem}:variable:{var.id}", f"{stem}:wave:{pi.id}", "wave")
            self._db.execute(
                "INSERT OR REPLACE INTO docs(key, kind, ident, name, label, file, data)"
                " VALUES (?, 'wave', ?, ?, ?, ?, '{}')",
                (f"{stem}:wave:{pi.id}", pi.id, pi.id, pi.label, stem),
            )

    def _add_row(self, stem: str, row: _Row) -> None:
        """Index one row: its document, its full text and, maybe, its vector."""
        kind, ident, name, label, texts, body, data = row
        key = f"{stem}:{kind}:{ident}"
        cur = self._db.execute(
            "INSERT INTO docs(key, kind, ident, name, label, file, data)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (key, kind, ident, name, label, stem, json.dumps(data)),
        )
        en, fr, other = _split_texts(texts or {"": label})
        self._db.execute(
            "INSERT INTO fts(rowid, name, en, fr, other, body)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (cur.lastrowid, name, en, fr, other, body),
        )
        if self.embedder is not None:
            vec = self.embedder.embed([f"{name} {label} {body}"])[0]
            self._db.execute(
                "INSERT OR REPLACE INTO vectors VALUES (?, ?)",
                (key, array("f", vec).tobytes()),
            )

    def _edge(self, src: str, dst: str, kind: str) -> None:
        self._db.execute("INSERT INTO edges VALUES (?, ?, ?)", (src, dst, kind))

    def _forget(self, stem: str) -> None:
        """Remove the items and links of the file ``stem``.

        Keys start with ``stem:``, compared as plain text (a ``_`` in a
        file name is not a LIKE wildcard).
        """
        ids = [
            r[0]
            for r in self._db.execute("SELECT id FROM docs WHERE file = ?", (stem,))
        ]
        self._db.executemany("DELETE FROM fts WHERE rowid = ?", [(i,) for i in ids])
        self._db.execute("DELETE FROM docs WHERE file = ?", (stem,))
        prefix = (len(stem) + 1, f"{stem}:")
        self._db.execute("DELETE FROM edges WHERE substr(src, 1, ?) = ?", prefix)
        self._db.execute("DELETE FROM vectors WHERE substr(key, 1, ?) = ?", prefix)
        self._db.execute("DELETE FROM files WHERE name = ?", (stem,))

    def _learn_translations(self) -> None:
        """Pair English and French words that label the same items.

        Dice coefficient over items labelled in both languages; a pair
        must co-occur at least twice and reach 0.5.
        """
        pairs: Counter[tuple[str, str]] = Counter()
        seen_en: Counter[str] = Counter()
        seen_fr: Counter[str] = Counter()
        for en, fr in self._db.execute(
            "SELECT en, fr FROM fts WHERE en != '' AND fr != ''"
        ):
            en_words = {w for w in words(en) if w not in _STOP and len(w) > 2}
            fr_words = {w for w in words(fr) if w not in _STOP and len(w) > 2}
            seen_en.update(en_words)
            seen_fr.update(fr_words)
            pairs.update((e, f) for e in en_words for f in fr_words if e != f)
        self._db.execute("DELETE FROM align")
        rows = []
        for (e, f), n in pairs.items():
            dice = 2 * n / (seen_en[e] + seen_fr[f])
            if n >= 2 and dice >= 0.5:
                rows += [(e, f, dice), (f, e, dice)]
        self._db.executemany("INSERT INTO align VALUES (?, ?, ?)", rows)

    # -- searching ---------------------------------------------------------

    def _vocabulary(self) -> list[str]:
        if self._vocab is None:
            self._vocab = [r[0] for r in self._db.execute("SELECT term FROM vocab")]
        return self._vocab

    def _close_words(self, word: str) -> list[str]:
        """Indexed words within a small edit distance of ``word``."""
        vocab = self._vocabulary()
        if word in vocab or len(word) < 4:
            return []
        try:
            from rapidfuzz import fuzz, process

            found = process.extract(
                word, vocab, scorer=fuzz.ratio, limit=3, score_cutoff=80
            )
            return [term for term, _score, _i in found]
        except ImportError:
            return difflib.get_close_matches(word, vocab, n=3, cutoff=0.8)

    def _translations(self, word: str) -> list[str]:
        rows = self._db.execute(
            "SELECT other FROM align WHERE term = ? ORDER BY score DESC LIMIT 2",
            (word,),
        )
        return [r[0] for r in rows]

    def expand(self, query: str) -> dict[str, list[str]]:
        """Each query word with the words it also matches.

        Those are close spellings and learned translations.
        """
        result: dict[str, list[str]] = {}
        for word in words(query):
            if word in _STOP:
                continue
            extra = self._close_words(word)
            extra += [t for w in [word, *extra] for t in self._translations(w)]
            result[word] = list(dict.fromkeys(e for e in extra if e != word))
        return result

    def search(
        self, query: str, limit: int = 20, kinds: Iterable[str] | None = None
    ) -> list[Hit]:
        """Find items matching ``query``, best first.

        Args:
            query: Free text, in English or French, typos allowed.
            limit: Most results returned.
            kinds: Only these kinds (``variable``, ``code``...).

        ---

        Trouve les éléments qui correspondent à ``query``.
        """
        return self._search(query, limit, kinds, self.weights())

    def _search(
        self,
        query: str,
        limit: int,
        kinds: Iterable[str] | None,
        weights: tuple[float, ...],
    ) -> list[Hit]:
        expanded = self.expand(query)
        if not expanded:
            return []
        terms = sorted({t for w, more in expanded.items() for t in (w, *more)})
        match = " OR ".join(f'"{t}"' for t in terms)
        rows = self._db.execute(
            "SELECT d.key, d.kind, d.ident, d.name, d.label, d.file,"
            " bm25(fts, 4.0, 2.0, 2.0, 1.0, 1.0), fts.name, fts.en, fts.fr,"
            " fts.other, fts.body FROM fts JOIN docs d ON d.id = fts.rowid"
            " WHERE fts MATCH ? ORDER BY bm25(fts, 4.0, 2.0, 2.0, 1.0, 1.0) LIMIT 300",
            (match,),
        ).fetchall()
        wanted = set(kinds) if kinds is not None else None
        qvec = None
        if self.embedder is not None:
            row = self._db.execute("SELECT v FROM meta WHERE k = 'embedder'").fetchone()
            # Vectors from another model mean nothing to this one.
            if row is not None and row[0] == self.embedder.name:
                qvec = self.embedder.embed([query])[0]
        hits = []
        for key, kind, ident, name, label, file, bm25, *fields in rows:
            if wanted is not None and kind not in wanted:
                continue
            feats = self._features(
                query, expanded, -bm25, name, label, fields, key, qvec
            )
            score = sum(w * f for w, f in zip(weights, feats, strict=True))
            hits.append(
                Hit(key, kind, ident, name, label, file, round(score, 6), feats)
            )
        hits.sort(key=lambda h: (-h.score, h.key))
        return hits[:limit]

    def _features(
        self,
        query: str,
        expanded: dict[str, list[str]],
        bm25: float,
        name: str,
        label: str,
        fields: list[str],
        key: str,
        qvec: list[float] | None,
    ) -> tuple[float, ...]:
        text = set(words(" ".join(fields)))
        covered = sum(
            1
            for w, more in expanded.items()
            if w in text or any(m in text for m in more)
        )
        coverage = covered / len(expanded)
        name_match = 1.0 if fold(name) == fold(query).strip() else 0.0
        fuzzy = difflib.SequenceMatcher(
            None, fold(query), fold(f"{name} {label}")
        ).ratio()
        vector = 0.0
        if qvec is not None:
            row = self._db.execute(
                "SELECT vec FROM vectors WHERE key = ?", (key,)
            ).fetchone()
            if row is not None:
                vec = array("f")
                vec.frombytes(row[0])
                vector = sum(a * b for a, b in zip(qvec, vec, strict=False))
        return (math.log1p(max(bm25, 0.0)), coverage, name_match, fuzzy, vector, 1.0)

    # -- learning to rank --------------------------------------------------

    def weights(self) -> tuple[float, ...]:
        """The ranking weights in use, learned or default."""
        row = self._db.execute("SELECT v FROM meta WHERE k = 'weights'").fetchone()
        return tuple(json.loads(row[0])) if row else _DEFAULT_WEIGHTS

    def record_choice(self, query: str, key: str) -> None:
        """Remember that for ``query`` a person picked the result ``key``.

        Raises:
            Ddi2SdmxError: If ``query`` is empty or no indexed item has the
                key ``key``.
        """
        if not query.strip():
            raise Ddi2SdmxError(
                f"No query to record {key} for: give the query it answers."
            )
        if not self._db.execute("SELECT 1 FROM docs WHERE key = ?", (key,)).fetchone():
            raise Ddi2SdmxError(_unknown_key(key))
        self._db.execute("INSERT INTO feedback VALUES (?, ?)", (query, key))
        self._db.commit()

    def train(self, epochs: int = 300, rate: float = 0.1, l2: float = 0.01) -> int:
        """Fit the ranking weights to the recorded choices.

        Logistic regression on pairs: for each recorded choice, the picked
        result should outscore every other result shown for that query.
        Each run starts again from the default weights, ranks the results
        with them, and is pulled back toward them (``l2``): training twice
        on the same choices gives the same weights, and a few choices move
        the weights only a little.

        Returns:
            How many pairs were learned from (0 leaves the weights alone).

        ---

        Ajuste les poids du classement aux choix enregistrés, en repartant
        chaque fois des poids par défaut.
        """
        pairs: list[list[float]] = []
        for query, chosen in self._db.execute(
            "SELECT query, key FROM feedback"
        ).fetchall():
            # Ranked with the defaults, not the weights being replaced.
            hits = self._search(query, 20, None, _DEFAULT_WEIGHTS)
            picked = next((h for h in hits if h.key == chosen), None)
            if picked is None:
                continue
            pairs += [
                [a - b for a, b in zip(picked.features, h.features, strict=True)]
                for h in hits
                if h.key != chosen
            ]
        if not pairs:
            return 0
        w = list(_DEFAULT_WEIGHTS)
        for _ in range(epochs):
            for diff in pairs:
                margin = sum(wi * di for wi, di in zip(w, diff, strict=True))
                g = 1.0 / (1.0 + math.exp(margin))  # gradient of log(1+e^-m)
                w = [
                    wi + rate * (g * di - l2 * (wi - w0))
                    for wi, di, w0 in zip(w, diff, _DEFAULT_WEIGHTS, strict=True)
                ]
        self._db.execute(
            "INSERT OR REPLACE INTO meta VALUES ('weights', ?)",
            (json.dumps([round(x, 6) for x in w]),),
        )
        self._db.commit()
        return len(pairs)

    # -- graph -------------------------------------------------------------

    def _has(self, key: str) -> bool:
        """Whether ``key`` is an indexed item or the end of a link."""
        return bool(
            self._db.execute(
                "SELECT 1 FROM docs WHERE key = ?"
                " UNION ALL SELECT 1 FROM edges WHERE src = ? OR dst = ? LIMIT 1",
                (key, key, key),
            ).fetchone()
        )

    def neighbours(self, key: str) -> list[tuple[str, str, str]]:
        """Items linked to ``key``: ``(direction, kind, other key)``.

        A link names its target in its own file. When that file does not
        hold the target (a questionnaire kept apart from the variables,
        say), the link goes to the item of the same kind and ID in the
        other indexed files, and is seen from both ends.

        Raises:
            Ddi2SdmxError: If ``key`` is neither an indexed item nor the end
                of a link.
        """
        if not self._has(key):
            raise Ddi2SdmxError(_unknown_key(key))
        out = [
            ("out", k, target)
            for d, k in self._db.execute(
                "SELECT dst, kind FROM edges WHERE src = ? ORDER BY dst", (key,)
            )
            for target in self._targets(key, d, k)
        ]
        row = self._db.execute(
            "SELECT kind, ident FROM docs WHERE key = ?", (key,)
        ).fetchone()
        sources = self._db.execute(
            "SELECT e.src, e.kind FROM edges e WHERE e.dst = ?"
            " UNION SELECT e.src, e.kind FROM edges e JOIN docs s ON s.key = e.src"
            " WHERE e.kind = ? AND e.dst = s.file || ':' || e.kind || ':' || ?"
            " AND NOT EXISTS (SELECT 1 FROM docs d WHERE d.key = e.dst)"
            " ORDER BY 1",
            (key, *(row or ("", ""))),
        )
        out += [("in", k, s) for s, k in sources]
        return out

    def _targets(self, src: str, dst: str, kind: str) -> list[str]:
        """Where a link from ``src`` lands.

        That is ``dst`` if it is indexed, else the items of the same kind
        and ID in other files.
        """
        if self._db.execute("SELECT 1 FROM docs WHERE key = ?", (dst,)).fetchone():
            return [dst]
        row = self._db.execute("SELECT file FROM docs WHERE key = ?", (src,)).fetchone()
        prefix = f"{row[0] if row else ''}:{kind}:"
        found = [
            k
            for (k,) in self._db.execute(
                "SELECT key FROM docs WHERE kind = ? AND ident = ? ORDER BY key",
                (kind, dst.removeprefix(prefix)),
            )
        ]
        return found if dst.startswith(prefix) and found else [dst]

    def to_dot(self, key: str, depth: int = 1) -> str:
        """The neighbourhood of ``key`` as a Graphviz graph."""
        seen = {key}
        frontier = [key]
        edges: set[tuple[str, str, str]] = set()
        for _ in range(depth):
            nxt = []
            for node in frontier:
                for direction, kind, other in self.neighbours(node):
                    src, dst = (node, other) if direction == "out" else (other, node)
                    edges.add((src, dst, kind))
                    if other not in seen:
                        seen.add(other)
                        nxt.append(other)
            frontier = nxt
        lines = ["digraph ddi {", "  rankdir=LR;"]
        for node in sorted(seen):
            row = self._db.execute(
                "SELECT label FROM docs WHERE key = ?", (node,)
            ).fetchone()
            label = f"{node.split(':', 1)[-1]}\\n{row[0] if row else ''}".replace(
                '"', "'"
            )
            lines.append(f'  "{node}" [label="{label}"];')
        lines += [f'  "{s}" -> "{d}" [label="{k}"];' for s, d, k in sorted(edges)]
        lines.append("}")
        return "\n".join(lines)


def _unknown_key(key: str) -> str:
    """The error for a key the index does not hold."""
    return (
        f"No item {key} in the index. Keys look like FILE:KIND:ID; search "
        "first and copy one from the brackets at the end of a result."
    )


def _concept_and_question_rows(doc: DdiDocument) -> list[_Row]:
    """A row per concept and per question."""
    rows: list[_Row] = [
        (
            "concept",
            concept.id,
            concept.name or concept.id,
            concept.label,
            concept.labels,
            " ".join(concept.descriptions.values()),
            {},
        )
        for concept in doc.concepts.values()
    ]
    rows.extend(
        ("question", q.id, q.id, q.text, q.texts, "", {})
        for q in doc.questions.values()
    )
    return rows
