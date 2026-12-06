"""A content-addressed, bitemporal store of published structures.

Every structure ddi2sdmx produces can be kept, and found again as it was:

- **Content-addressed.** Each artefact (every codelist, the concept
  scheme, the data structure, the Dataflow) is stored once under the
  BLAKE3 hash of its canonical JSON. A release is a tree listing those
  hashes; its own hash, the *root*, names the whole release. Two releases
  that share a codelist share its object; comparing two roots compares
  hashes, not content; :meth:`Store.verify` re-hashes everything, so any
  change on disk is found.
- **Bitemporal.** Each fact says which release of a subject (e.g.
  ``CA_STATCAN:LFS``) is *valid* from when to when in the real world (the
  waves it describes), and *when it was recorded*. Recording a correction
  never erases what was believed before: :meth:`Store.as_of` answers
  "which release was valid on 2024-06-30, as we knew it on 2025-01-15?".

---

Un magasin adressé par contenu et bitemporel des structures publiées :
chaque artefact une fois, sous son empreinte ; chaque fait avec sa
période de validité et sa date d'enregistrement.
"""

from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ddi2sdmx import _json
from ddi2sdmx.backends.structure import (
    Code,
    Codelist,
    Component,
    Concept,
    Ref,
    StructureMessage,
)
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.reproducible import canonical_json, object_hash

if TYPE_CHECKING:
    from ddi2sdmx.lineage import Lineage

__all__ = ["Fact", "Store", "message_tree"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS objects(hash TEXT PRIMARY KEY, kind TEXT, data BLOB);
CREATE TABLE IF NOT EXISTS facts(
    id INTEGER PRIMARY KEY, subject TEXT, root TEXT,
    valid_from TEXT, valid_to TEXT, recorded_at TEXT, superseded_at TEXT);
CREATE INDEX IF NOT EXISTS facts_subject ON facts(subject);
"""

#: Far future: an open-ended validity or a fact still believed.
_FOREVER = "9999-12-31T00:00:00+00:00"
#: Hex digits in a BLAKE3 hash; a shorter name is a prefix to look up.
_HASH_LENGTH = 64


def _time(value: datetime | date | str | None) -> str:
    if value is None:
        return datetime.now(UTC).isoformat(timespec="seconds")
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        value = datetime(value.year, value.month, value.day)
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat(timespec="seconds")


def message_tree(msg: StructureMessage) -> dict[str, Any]:
    """Split a message into its artefacts, as canonical-JSON-ready dicts.

    The message ID and preparation time are left out: the same structures
    give the same tree whenever they were made. There is a ``"dataflow"``
    entry only when the message has a Dataflow.
    """
    body = asdict(msg)
    tree: dict[str, Any] = {
        "context": {
            **{k: body[k] for k in ("languages", "agency", "version", "sender")},
            "codelists": [cl["id"] for cl in body["codelists"]],
        },
        "conceptscheme": {
            k: body[k] for k in ("scheme_id", "scheme_names", "concepts")
        },
        "datastructure": {
            k: body[k]
            for k in (
                "dsd_id",
                "dsd_names",
                "study_urn",
                "dimensions",
                "time_dimension",
                "attributes",
                "concept_refs",
                "codelist_refs",
            )
        },
    }
    if body["dataflow_id"]:
        tree["dataflow"] = {k: body[k] for k in ("dataflow_id", "dataflow_names")}
    for cl in body["codelists"]:
        tree[f"codelist/{cl['id']}"] = cl
    return tree


def _pairs(value: Any) -> tuple[tuple[str, str], ...]:  # noqa: ANN401
    return tuple((str(a), str(b)) for a, b in value)


def _message(tree: dict[str, Any], recorded_at: str) -> StructureMessage:
    from ddi2sdmx.backends.structure import fingerprint_source
    from ddi2sdmx.reproducible import content_id

    ctx, cs, dsd, df = (
        tree["context"],
        tree["conceptscheme"],
        tree["datastructure"],
        tree.get("dataflow", {"dataflow_id": None, "dataflow_names": []}),
    )
    codelists = tuple(
        Codelist(
            v["id"],
            _pairs(v["names"]),
            tuple(Code(c["id"], _pairs(c["names"]), c["parent"]) for c in v["codes"]),
        )
        for v in (tree[f"codelist/{cl_id}"] for cl_id in ctx["codelists"])
    )
    body = StructureMessage(
        message_id="",
        prepared=datetime.fromisoformat(recorded_at),
        sender=ctx["sender"],
        languages=tuple(ctx["languages"]),
        agency=ctx["agency"],
        version=ctx["version"],
        codelists=codelists,
        scheme_id=cs["scheme_id"],
        scheme_names=_pairs(cs["scheme_names"]),
        concepts=tuple(
            Concept(c["id"], _pairs(c["names"]), _pairs(c["descriptions"]))
            for c in cs["concepts"]
        ),
        dsd_id=dsd["dsd_id"],
        dsd_names=_pairs(dsd["dsd_names"]),
        study_urn=dsd["study_urn"],
        dimensions=tuple(Component(**c) for c in dsd["dimensions"]),
        time_dimension=dsd["time_dimension"],
        attributes=tuple(Component(**c) for c in dsd["attributes"]),
        dataflow_id=df["dataflow_id"],
        dataflow_names=_pairs(df["dataflow_names"]),
        concept_refs=tuple((k, Ref(**r)) for k, r in dsd["concept_refs"]),
        codelist_refs=tuple((k, Ref(**r)) for k, r in dsd["codelist_refs"]),
    )
    return replace(body, message_id=content_id(fingerprint_source(body)))


@dataclass(frozen=True, slots=True)
class Fact:
    """Which release of a subject was valid when, as recorded when.

    Times are ISO 8601 in UTC. ``valid_to`` is exclusive; ``superseded_at``
    is when a later recording replaced this belief (``None``: still held).
    """

    subject: str
    root: str
    valid_from: str
    valid_to: str | None
    recorded_at: str
    superseded_at: str | None


class Store:
    """The store, in one SQLite file (or in memory).

    Examples:
        >>> from ddi2sdmx import convert
        >>> from ddi2sdmx.store import Store
        >>> store = Store("releases.db")
        >>> msg = convert("LFS.xml", agency_id="IE_CSO").structure
        >>> root = store.record("IE_CSO:LFS", msg, valid_from="2024-01-01")
        >>> store.as_of("IE_CSO:LFS", "2024-06-30") == root
        True
        >>> store.close()

    ---

    Le magasin, dans un fichier SQLite (ou en mémoire).
    """

    def __init__(self, path: Path | str | None = None) -> None:
        """Open the store in the file ``path``, or in memory."""
        self._db = sqlite3.connect(":memory:" if path is None else str(path))
        self._db.executescript(_SCHEMA)

    def close(self) -> None:
        """Save what was stored, then close the file."""
        self._db.commit()
        self._db.close()

    def __enter__(self) -> Store:
        """Use the store in a ``with`` block; it is closed at the end."""
        return self

    def __exit__(self, *exc: object) -> None:
        """Close the store (saving what was stored)."""
        self.close()

    # -- objects -----------------------------------------------------------

    def put(self, kind: str, value: Any) -> str:  # noqa: ANN401
        """Store ``value`` (JSON-ready) under its hash; return the hash."""
        data = value if isinstance(value, bytes) else canonical_json(value)
        digest = object_hash(kind, data)
        self._db.execute(
            "INSERT OR IGNORE INTO objects VALUES (?, ?, ?)", (digest, kind, data)
        )
        return digest

    def resolve(self, prefix: str) -> str:
        """The full hash that starts with ``prefix``, as printed by ``history``.

        Raises:
            Ddi2SdmxError: If no hash, or more than one, starts with it.

        ---

        L'empreinte complète qui commence par ``prefix``.
        """
        found = [
            digest
            for (digest,) in self._db.execute(
                "SELECT hash FROM objects WHERE substr(hash, 1, ?) = ? LIMIT 2",
                (len(prefix), prefix.lower()),
            )
        ]
        if not found or not prefix:
            raise Ddi2SdmxError(f"No object {prefix} in the store.")
        if len(found) > 1:
            raise Ddi2SdmxError(
                f"More than one object starts with {prefix}; give more of it."
            )
        return str(found[0])

    def get(self, digest: str) -> Any:  # noqa: ANN401
        """The object stored under ``digest`` (or the one hash it starts).

        Raises:
            Ddi2SdmxError: If there is none, or the start is not unique.
        """
        if len(digest) < _HASH_LENGTH:
            digest = self.resolve(digest)
        row = self._db.execute(
            "SELECT kind, data FROM objects WHERE hash = ?", (digest,)
        ).fetchone()
        if row is None:
            raise Ddi2SdmxError(f"No object {digest} in the store.")
        kind, data = row
        return data if kind == "bytes" else _json.loads(data)

    def put_message(self, msg: StructureMessage) -> str:
        """Store a message's artefacts and its tree; return the root hash."""
        tree = message_tree(msg)
        entries = {name: self.put("artefact", value) for name, value in tree.items()}
        return self.put("tree", entries)

    def tree(self, root: str) -> dict[str, str]:
        """A release's artefacts: name to hash. ``root`` may be shortened."""
        entries = self.get(root)
        if not isinstance(entries, dict):
            raise Ddi2SdmxError(f"{root} is not a release.")
        return {str(k): str(v) for k, v in entries.items()}

    def load_message(
        self, root: str, prepared: datetime | str | None = None
    ) -> StructureMessage:
        """Rebuild the message of a release (header time ``prepared``).

        Without ``prepared``, the header time is ``SOURCE_DATE_EPOCH`` when
        it is set, else now.
        """
        from ddi2sdmx.reproducible import prepared_time

        tree = {name: self.get(h) for name, h in self.tree(root).items()}
        return _message(tree, _time(prepared or prepared_time(None)))

    def diff(self, old: str, new: str) -> dict[str, list[str]]:
        """Artefacts added, removed and changed between two releases.

        Compares hashes only: an unchanged codelist is not even read.
        """
        a, b = self.tree(old), self.tree(new)
        return {
            "added": sorted(set(b) - set(a)),
            "removed": sorted(set(a) - set(b)),
            "changed": sorted(k for k in set(a) & set(b) if a[k] != b[k]),
        }

    def put_lineage(self, lineage: Lineage) -> str:
        """Keep every node of a :class:`~ddi2sdmx.lineage.Lineage`; return its root."""
        for name, node in lineage.nodes.items():
            if self.put("lineage", node) != name:  # pragma: no cover - same hash
                raise Ddi2SdmxError(f"Lineage node {name} does not match its hash.")
        self._db.commit()
        return lineage.root

    def lineage(self, root: str) -> list[tuple[str, dict[str, Any]]]:
        """The lineage under ``root`` (which may be shortened), root first.

        Raises:
            Ddi2SdmxError: If a node is missing.
        """
        from ddi2sdmx.lineage import walk

        root = self.resolve(root) if len(root) < _HASH_LENGTH else root

        def get(name: str) -> dict[str, Any]:
            node = self.get(name)
            if not isinstance(node, dict) or "parents" not in node:
                raise Ddi2SdmxError(f"{name} is not a lineage node.")
            return node

        return walk(root, get)

    def verify(self) -> list[str]:
        """Hashes that no longer match their content (empty: all sound)."""
        bad = []
        for digest, kind, data in self._db.execute(
            "SELECT hash, kind, data FROM objects"
        ):
            if object_hash(kind, data) != digest:
                bad.append(digest)
        return bad

    # -- bitemporal facts ---------------------------------------------------

    def record(
        self,
        subject: str,
        msg: StructureMessage | str,
        valid_from: datetime | date | str,
        valid_to: datetime | date | str | None = None,
        recorded_at: datetime | str | None = None,
    ) -> str:
        """Record that ``msg`` (or a stored root) is valid in an interval.

        Earlier beliefs overlapping the interval are superseded at
        ``recorded_at`` (now by default), and their parts outside the
        interval are recorded again, so nothing else changes.

        Returns:
            The release's root hash.

        Raises:
            Ddi2SdmxError: If the interval is empty or ``recorded_at`` is
                earlier than the latest recording.
        """
        root = msg if isinstance(msg, str) else self.put_message(msg)
        start, end, now = (
            _time(valid_from),
            (_time(valid_to) if valid_to else _FOREVER),
            _time(recorded_at),
        )
        if end <= start:
            raise Ddi2SdmxError("valid_to must be after valid_from.")
        latest = self._db.execute(
            "SELECT MAX(recorded_at) FROM facts WHERE subject = ?", (subject,)
        ).fetchone()[0]
        if latest is not None and now < latest:
            raise Ddi2SdmxError(
                f"Facts about {subject} were recorded up to {latest}; "
                "recording time cannot go backwards."
            )
        overlapping = self._db.execute(
            "SELECT id, root, valid_from, valid_to FROM facts WHERE subject = ?"
            " AND superseded_at IS NULL AND valid_from < ? AND valid_to > ?",
            (subject, end, start),
        ).fetchall()
        for fact_id, old_root, old_from, old_to in overlapping:
            self._db.execute(
                "UPDATE facts SET superseded_at = ? WHERE id = ?", (now, fact_id)
            )
            # The old belief still holds outside the new interval.
            if old_from < start:
                self._insert(subject, old_root, old_from, start, now)
            if old_to > end:
                self._insert(subject, old_root, end, old_to, now)
        self._insert(subject, root, start, end, now)
        self._db.commit()
        return root

    def _insert(self, subject: str, root: str, start: str, end: str, now: str) -> None:
        self._db.execute(
            "INSERT INTO facts(subject, root, valid_from, valid_to, recorded_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (subject, root, start, end, now),
        )

    def as_of(
        self,
        subject: str,
        valid_at: datetime | date | str,
        known_at: datetime | str | None = None,
    ) -> str | None:
        """The release valid at ``valid_at``, as believed at ``known_at``.

        ``known_at`` defaults to now: the current belief.
        """
        when, known = _time(valid_at), _time(known_at)
        row = self._db.execute(
            "SELECT root FROM facts WHERE subject = ? AND valid_from <= ?"
            " AND valid_to > ? AND recorded_at <= ?"
            " AND (superseded_at IS NULL OR superseded_at > ?)"
            " ORDER BY recorded_at DESC, id DESC LIMIT 1",
            (subject, when, when, known, known),
        ).fetchone()
        return None if row is None else str(row[0])

    def history(self, subject: str) -> list[Fact]:
        """Every fact recorded about ``subject``, oldest first."""
        rows = self._db.execute(
            "SELECT subject, root, valid_from, valid_to, recorded_at, superseded_at"
            " FROM facts WHERE subject = ? ORDER BY recorded_at, valid_from, id",
            (subject,),
        )
        return [
            Fact(s, r, vf, None if vt == _FOREVER else vt, ra, sa)
            for s, r, vf, vt, ra, sa in rows
        ]
