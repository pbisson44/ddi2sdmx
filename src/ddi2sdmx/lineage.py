"""A Merkle DAG of where each output came from.

Every conversion leaves a small graph of nodes, each named by the BLAKE3
hash of its content and of its parents' names:

- one ``input`` node per input file (its name and content hash);
- one ``settings`` node (the conversion settings, as canonical JSON);
- one ``artefact`` node per artefact written (its content ID), whose
  parents are the inputs and the settings;
- one ``message`` node (the message's content ID) over the artefacts;
- one ``output`` node (format and hash of the bytes written) over the
  message. Its name is the *lineage root*.

Changing any input byte, any setting or any output byte changes the
root, as in a Git commit; two runs with the same inputs and settings
give the same root. :meth:`Store.put_lineage
<ddi2sdmx.store.Store.put_lineage>` keeps the nodes with the releases,
and :func:`check_inputs` tells which of a set of files still match.

---

Un graphe de Merkle de l'origine de chaque sortie : entrées, paramètres,
artefacts, message et sortie, chacun nommé par l'empreinte de son
contenu et de ses parents.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from blake3 import blake3

from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.reproducible import canonical_json, object_hash

__all__ = ["Lineage", "build_lineage", "check_inputs", "file_hash", "node_id", "walk"]


def file_hash(path: Path) -> str:
    """BLAKE3 hash of a file's bytes."""
    digest = blake3()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def node_id(node: Mapping[str, Any]) -> str:
    """The name of a node: the hash :class:`~ddi2sdmx.store.Store` files it under."""
    return object_hash("lineage", canonical_json(node))


def _node(
    kind: str, content: Mapping[str, Any], parents: Sequence[str]
) -> dict[str, Any]:
    return {"kind": kind, "content": dict(content), "parents": sorted(parents)}


@dataclass(frozen=True, slots=True)
class Lineage:
    """The lineage of one output.

    Attributes:
        root: Name of the ``output`` node.
        nodes: Every node, by name.
    """

    root: str
    nodes: dict[str, dict[str, Any]]

    def walk(self) -> list[tuple[str, dict[str, Any]]]:
        """Nodes from the root down, each after every node that names it."""
        return walk(self.root, self.nodes.__getitem__)


def walk(
    root: str,
    get: Any,  # noqa: ANN401 - a callable name -> node
) -> list[tuple[str, dict[str, Any]]]:
    """Nodes under ``root`` (root first), reading each with ``get``."""
    order: list[tuple[str, dict[str, Any]]] = []
    seen: set[str] = set()
    todo = [root]
    while todo:
        name = todo.pop(0)
        if name in seen:
            continue
        seen.add(name)
        node = get(name)
        order.append((name, node))
        todo.extend(node["parents"])
    return order


def build_lineage(
    inputs: Sequence[Path],
    settings: Mapping[str, Any],
    msg: StructureMessage,
    output: bytes,
    output_format: str,
) -> Lineage:
    """The lineage of ``output``, written from ``msg`` by a conversion.

    ---

    La lignée de ``output`` : entrées, paramètres, artefacts, message.
    """
    from ddi2sdmx.canonical import content_ids

    nodes: dict[str, dict[str, Any]] = {}

    def add(node: dict[str, Any]) -> str:
        name = node_id(node)
        nodes[name] = node
        return name

    sources = [
        add(_node("input", {"name": p.name, "blake3": file_hash(p)}, ()))
        for p in inputs
    ]
    config = add(_node("settings", {"settings": dict(settings)}, ()))
    ids = content_ids(msg)
    artefacts = [
        add(_node("artefact", {"name": name, "id": digest}, [*sources, config]))
        for name, digest in sorted(ids.artefacts.items())
    ]
    message = add(_node("message", {"id": ids.root}, artefacts))
    root = add(
        _node(
            "output",
            {"format": output_format, "blake3": blake3(output).hexdigest()},
            [message],
        )
    )
    return Lineage(root, nodes)


def check_inputs(
    lineage: Sequence[tuple[str, dict[str, Any]]], paths: Sequence[Path]
) -> dict[str, str]:
    """For each file, whether the lineage's input of that name still matches.

    Two inputs can share a name when they came from different folders
    (a DDI file and a questionnaire both called ``LFS.xml``): a file
    matches when its content is that of any input with its name.

    Returns:
        File name to ``"matches"``, ``"changed"`` or ``"not an input"``.
    """
    recorded: dict[str, set[str]] = {}
    for _, node in lineage:
        if node["kind"] == "input":
            content = node["content"]
            recorded.setdefault(content["name"], set()).add(content["blake3"])
    result = {}
    for path in paths:
        if path.name not in recorded:
            result[path.name] = "not an input"
        else:
            same = file_hash(path) in recorded[path.name]
            result[path.name] = "matches" if same else "changed"
    return result
