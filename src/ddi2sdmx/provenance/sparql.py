"""Ask questions of many conversions' provenance with SPARQL.

A :class:`ProvStore` is an Oxigraph database (on disk, or in memory)
holding the PROV-O graphs of any number of conversions, each in a named
graph of its own. Queries see every graph at once.

:meth:`ProvStore.trace` answers the most common question, "where did this
SDMX item come from?": the DDI items it was derived from, with their
file, line and byte range. For the DSD and the concept scheme, which come
from the file as a whole, it is the file; for a Dataflow, its DSD.

Queries run on the local database only: a query with ``SERVICE``, which
would make Oxigraph fetch data over the network, is refused.

Install with ``pip install 'ddi2sdmx[sparql]'``.

---

Interroger en SPARQL la provenance de nombreuses conversions.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from rdflib import Graph

from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = ["ProvStore"]

_SERVICE = re.compile(r"\bSERVICE\b", re.IGNORECASE)

_PREFIXES = {
    "prov": "http://www.w3.org/ns/prov#",
    "ddi2sdmx": "https://ddi2sdmx.example.org/prov#",
}

# A source is a DDI item (with its file, line and bytes), another SDMX
# item (a Dataflow comes from its DSD), or a whole input file (the DSD and
# the concept scheme come from the file as a whole).
_TRACE = """
SELECT ?item ?graph ?source ?kind ?id ?file ?line ?start ?end WHERE {
  GRAPH ?graph {
    ?item prov:wasDerivedFrom ?source .
    {
      ?source ddi2sdmx:ddiType ?kind ; ddi2sdmx:ddiId ?id .
      OPTIONAL { ?source ddi2sdmx:inFile/prov:value ?file }
      OPTIONAL { ?source ddi2sdmx:line ?line }
      OPTIONAL { ?source ddi2sdmx:byteStart ?start ; ddi2sdmx:byteEnd ?end }
    } UNION {
      ?source ddi2sdmx:sdmxType ?kind .
      BIND(STR(?source) AS ?id)
    } UNION {
      ?source prov:value ?file .
      FILTER NOT EXISTS { ?source ddi2sdmx:ddiType ?ddi }
      FILTER NOT EXISTS { ?source ddi2sdmx:sdmxType ?sdmx }
      BIND("File" AS ?kind)
      BIND(?file AS ?id)
    }
  }
}
ORDER BY ?graph ?kind ?id
"""


def _oxigraph() -> Any:  # noqa: ANN401 - pyoxigraph is typed, but optional
    try:
        import pyoxigraph
    except ImportError:
        raise Ddi2SdmxError(
            "The SPARQL store needs pyoxigraph: pip install 'ddi2sdmx[sparql]'."
        ) from None
    return pyoxigraph


def _text(term: Any) -> str | None:  # noqa: ANN401
    return None if term is None else str(term.value)


class ProvStore:
    """Provenance of many conversions, queryable with SPARQL.

    Args:
        path: Folder of the database; ``None`` keeps it in memory.

    ---

    La provenance de nombreuses conversions, interrogeable en SPARQL.
    """

    def __init__(self, path: Path | str | None = None) -> None:
        """Open the store in the folder ``path``, or in memory."""
        ox = _oxigraph()
        self._ox = ox
        self._store: Any = ox.Store(str(path)) if path is not None else ox.Store()

    def close(self) -> None:
        """Release the database (another process may then open it)."""
        self._store = None

    def __enter__(self) -> ProvStore:
        """Use the store in a ``with`` block; it is closed at the end."""
        return self

    def __exit__(self, *_: object) -> None:
        """Close the store."""
        self.close()

    def __len__(self) -> int:
        """How many quads the store holds."""
        return len(self._store)

    def add(self, graph: Graph, name: str) -> None:
        """Keep ``graph`` as the named graph ``name`` (an IRI).

        Any graph of that name is replaced.
        """
        ox = self._ox
        data = graph.serialize(format="nt", encoding="utf-8")
        self._replace(name, list(ox.parse(data, format=ox.RdfFormat.N_TRIPLES)))

    def load(self, path: Path | str) -> str:
        """Read a provenance file (Turtle or JSON-LD) and keep it.

        It is kept under its own name, ``file:`` plus its file name, which
        is returned.
        """
        path = Path(path)
        if not path.is_file():
            raise Ddi2SdmxError(f"File not found: {path}")
        ox = self._ox
        json_ld = path.suffix.lower() in (".jsonld", ".json")
        fmt = "json-ld" if json_ld else "turtle"
        # pyoxigraph reads both formats itself. rdflib 7.6 would warn that its
        # own JSON-LD reader uses the deprecated ConjunctiveGraph.
        try:
            quads = list(
                ox.parse(
                    path=path,
                    format=ox.RdfFormat.JSON_LD if json_ld else ox.RdfFormat.TURTLE,
                    base_iri=path.resolve().as_uri(),
                )
            )
        except (SyntaxError, OSError, ValueError) as exc:
            raise Ddi2SdmxError(f"Could not read {path.name} as {fmt}: {exc}") from exc
        name = f"file:///{path.name}"
        self._replace(name, quads)
        return name

    def _replace(self, name: str, quads: list[Any]) -> None:
        """Make ``quads`` the named graph ``name``, in place of any before."""
        ox = self._ox
        target = ox.NamedNode(name)
        if self._store.contains_named_graph(target):
            self._store.remove_graph(target)
        self._store.extend(
            ox.Quad(q.subject, q.predicate, q.object, target) for q in quads
        )
        self._store.flush()

    def query(self, sparql: str) -> list[dict[str, str | None]] | bool:
        """Run a SELECT or ASK query over every graph.

        Returns:
            One ``{variable: value}`` per SELECT row, or the ASK answer.

        Raises:
            Ddi2SdmxError: If the query is not valid SPARQL, uses
                ``SERVICE``, or is a CONSTRUCT or DESCRIBE.
        """
        if _SERVICE.search(sparql):
            raise Ddi2SdmxError("SERVICE is not allowed: queries stay local.")
        ox = self._ox
        try:
            result = self._store.query(
                sparql, prefixes=_PREFIXES, use_default_graph_as_union=True
            )
        except SyntaxError as exc:
            raise Ddi2SdmxError(f"Not a valid SPARQL query: {exc}") from exc
        if isinstance(result, ox.QueryBoolean):
            return bool(result)
        if not isinstance(result, ox.QuerySolutions):
            raise Ddi2SdmxError("Only SELECT and ASK queries are supported.")
        names = [v.value for v in result.variables]
        return [{name: _text(row[name]) for name in names} for row in result]

    def trace(self, sdmx_urn: str) -> list[dict[str, str | None]]:
        """What an SDMX item (by URN) was derived from.

        One row per source and graph (``graph``: which provenance file).
        ``kind`` is the DDI item type (``Variable``, ``CodeList``,
        ``Code``), an SDMX type (``DataStructure``, for a Dataflow), or
        ``File`` (for the DSD and the concept scheme); ``id`` is the DDI
        ID, the SDMX URN or the file name.

        ---

        Ce dont un élément SDMX (par URN) est dérivé : élément DDI,
        élément SDMX ou fichier.
        """
        ox = self._ox
        rows = self._store.query(
            _TRACE,
            prefixes=_PREFIXES,
            substitutions={ox.Variable("item"): ox.NamedNode(sdmx_urn)},
        )
        names = [v.value for v in rows.variables if v.value != "item"]
        return [{name: _text(row[name]) for name in names} for row in rows]

    def graphs(self) -> list[str]:
        """Names of the graphs kept."""
        return sorted(str(g.value) for g in self._store.named_graphs())
