"""Canonical output and content IDs.

**Canonical bytes.** :func:`canonical` writes a message in one fixed
form, so that two files with the same content compare equal byte for
byte whatever wrote them: Canonical XML 2.0 (W3C C14N 2.0) for SDMX-ML,
with the whitespace between elements removed; compact JSON with sorted
keys for SDMX-JSON. Use it to diff, hash or sign outputs.

**Content IDs.** :func:`content_ids` names each artefact of a message
(codelist, concept scheme, data structure, dataflow) by the BLAKE3 hash
of its content, and the whole message by the hash of those names: the
same hashes a :class:`~ddi2sdmx.store.Store` files them under. The
header (message ID, time) is left out, so the same structures get the
same IDs whenever and in whatever format they are written.

---

Sortie canonique (C14N 2.0 pour le XML, JSON compact à clés triées) et
identifiants de contenu (empreintes BLAKE3 de chaque artefact).
"""

from __future__ import annotations

from dataclasses import dataclass

from lxml import etree

from ddi2sdmx import _json
from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.reproducible import canonical_json, object_hash

__all__ = ["ContentIds", "canonical", "content_ids"]

_PARSER = etree.XMLParser(
    remove_blank_text=True, resolve_entities=False, no_network=True, load_dtd=False
)


def canonical(data: bytes, output_format: str = "sdmx-ml-3.0") -> bytes:
    """``data`` (a message in ``output_format``) in canonical form.

    XML: C14N 2.0, without comments, with the whitespace-only text
    between elements removed; there is no XML declaration, and the
    encoding is UTF-8. JSON: compact, keys sorted.

    Raises:
        Ddi2SdmxError: If ``data`` is not well-formed.

    ---

    ``data`` sous forme canonique : C14N 2.0 pour le XML, JSON compact
    à clés triées.
    """
    if output_format == "sdmx-json-2.0":
        try:
            return canonical_json(_json.loads(data))
        except _json.JSONDecodeError as exc:
            raise Ddi2SdmxError(f"Not well-formed JSON: {exc}") from exc
    try:
        root = etree.fromstring(data, _PARSER)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(f"Not well-formed XML: {exc}") from exc
    result: bytes = etree.tostring(root, method="c14n2", with_comments=False)
    return result


@dataclass(frozen=True, slots=True)
class ContentIds:
    """The content IDs of a message.

    Attributes:
        root: Hash of the whole message (of its artefacts' hashes).
        artefacts: Each artefact's hash, by name (``"datastructure"``,
            ``"codelist/CL_SEX"``...).
    """

    root: str
    artefacts: dict[str, str]


def content_ids(msg: StructureMessage) -> ContentIds:
    """The BLAKE3 content IDs of ``msg`` and of each of its artefacts.

    ``content_ids(msg).root`` is the hash
    :meth:`Store.put_message <ddi2sdmx.store.Store.put_message>` returns.

    ---

    Les identifiants de contenu BLAKE3 de ``msg`` et de chacun de ses
    artefacts.
    """
    from ddi2sdmx.store import message_tree

    artefacts = {
        name: object_hash("artefact", canonical_json(value))
        for name, value in message_tree(msg).items()
    }
    return ContentIds(object_hash("tree", canonical_json(artefacts)), artefacts)
