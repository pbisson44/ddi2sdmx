"""Output formats: one writer per format, all from the same message.

:func:`~ddi2sdmx.backends.structure.resolve_structure` settles the
content once; each writer lays it out, and :func:`validate_output`
checks the result against that format's official schema and the SDMX
ID and reference rules.

==================  =====================================  =============
Name                Format                                 Validated by
==================  =====================================  =============
``sdmx-ml-3.0``     SDMX-ML 3.0 structure message          bundled XSD
``sdmx-ml-2.1``     SDMX-ML 2.1 structure message          bundled XSD
``sdmx-json-2.0``   SDMX-JSON 2.0.0 structure message      bundled JSON Schema
==================  =====================================  =============

---

Formats de sortie : un rédacteur par format, tous à partir du même
message, chacun vérifié avec le schéma officiel de son format.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ddi2sdmx.backends import sdmx_json20, sdmx_ml21, sdmx_ml30
from ddi2sdmx.backends.structure import StructureMessage
from ddi2sdmx.exceptions import Ddi2SdmxError

__all__ = ["BACKENDS", "DEFAULT_FORMAT", "Backend", "get_backend", "validate_output"]

DEFAULT_FORMAT = "sdmx-ml-3.0"


@dataclass(frozen=True, slots=True)
class Backend:
    """One output format.

    Attributes:
        label: Name shown to people.
        extension: Usual file extension, with the dot.
        media_type: MIME type, for registries and web servers.
        render: ``render(message) -> bytes``.
        errors: ``errors(data, external) -> list[str]``: schema and rule
            problems; references to the ``external`` keys (reused
            artefacts) need not resolve in the message.
    """

    label: str
    extension: str
    media_type: str
    render: Callable[[StructureMessage], bytes]
    errors: Callable[[bytes, frozenset[str]], list[str]]


def _ml30_errors(data: bytes, external: frozenset[str] = frozenset()) -> list[str]:
    from ddi2sdmx.transform.validate import parse_message, schema_errors
    from ddi2sdmx.transform.validate import structure_errors as rules

    root = parse_message(data)
    return schema_errors(root) + rules(root, external)


def _ml21_errors(data: bytes, external: frozenset[str] = frozenset()) -> list[str]:
    from ddi2sdmx.transform.validate import (
        parse_message,
        schema_errors,
        structure_errors_ml21,
    )

    root = parse_message(data)
    return schema_errors(root, "sdmx_ml21") + structure_errors_ml21(root, external)


def _json_errors(data: bytes, external: frozenset[str] = frozenset()) -> list[str]:
    from ddi2sdmx.transform.validate import json_errors

    return json_errors(data, external)


#: Every output format, by name.
BACKENDS: dict[str, Backend] = {
    "sdmx-ml-3.0": Backend(
        "SDMX-ML 3.0",
        ".xml",
        "application/vnd.sdmx.structure+xml;version=3.0.0",
        sdmx_ml30.render,
        _ml30_errors,
    ),
    "sdmx-ml-2.1": Backend(
        "SDMX-ML 2.1",
        ".xml",
        "application/vnd.sdmx.structure+xml;version=2.1",
        sdmx_ml21.render,
        _ml21_errors,
    ),
    "sdmx-json-2.0": Backend(
        "SDMX-JSON 2.0",
        ".json",
        "application/vnd.sdmx.structure+json;version=2.0.0",
        sdmx_json20.render,
        _json_errors,
    ),
}


def get_backend(name: str) -> Backend:
    """Return the output format called ``name``.

    Raises:
        Ddi2SdmxError: If there is no such format; the message lists them.

    ---

    Retourne le format de sortie nommé ``name``.
    """
    try:
        return BACKENDS[name]
    except KeyError:
        raise Ddi2SdmxError(
            f"Unknown output format {name!r}. Choose one of: {', '.join(BACKENDS)}."
        ) from None


def validate_output(
    data: bytes, name: str = DEFAULT_FORMAT, external: frozenset[str] = frozenset()
) -> None:
    """Check output in format ``name``; raise listing the first problems.

    Runs the format's schema check and the SDMX ID and reference rules.
    For the XML formats, if ``sdmx1`` is installed, it must also read
    the message.

    Raises:
        Ddi2SdmxError: If the output is not valid.

    ---

    Vérifie une sortie au format ``name`` ; lève une erreur listant les
    premiers problèmes.
    """
    from lxml import etree

    from ddi2sdmx.transform.validate import check_with_sdmx1, report

    backend = get_backend(name)
    try:
        problems = backend.errors(data, external)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(
            f"SDMX validation failed: not well-formed XML: {exc}"
        ) from exc
    report(problems)
    if name != "sdmx-json-2.0":
        check_with_sdmx1(data)
