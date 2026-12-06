"""Check a DDI input file against the official DDI XML Schema.

ddi2sdmx reads what it needs from a DDI file even when the file breaks
the schema elsewhere. With ``convert(..., validate_input=True)`` (or
``--validate-input``) the file must first pass the DDI Alliance's own
schema for its version:

=================  ==================================  ===================
Input              Schema                              Bundled from
=================  ==================================  ===================
DDI-L 3.1          ``schemas/ddi_l_3_1/instance.xsd``   ddi-l_3, tag DDI_3.1
DDI-L 3.2          ``schemas/ddi_l_3_2/instance.xsd``   ddi-l_3, tag DDI_3.2
DDI-L 3.3          ``schemas/ddi_l_3_3/instance.xsd``   ddi-l_3, tag DDI_3.3
DDI-Codebook 2.5   ``schemas/ddi_c_2_5/codebook.xsd``   ddi-c_2, release 2.5.1
=================  ==================================  ===================

No DDI-Codebook 2.6 schema is bundled yet: ddi2sdmx reads 2.6 files, but
cannot check them against their schema.

The schemas are © DDI Alliance, under CC BY 4.0 (``schemas/DDI-LICENSE.txt``).
Validation needs the whole file in memory, as an lxml tree.

---

Vérifie un fichier DDI d'entrée avec le schéma XML officiel de sa
version, fourni avec le paquet (© DDI Alliance, CC BY 4.0).
"""

from __future__ import annotations

from functools import lru_cache
from importlib.resources import files
from pathlib import Path

from lxml import etree

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import check_size
from ddi2sdmx.parser.detect import detect_format

__all__ = ["DDI_SCHEMAS", "ddi_schema", "input_errors", "validate_input"]

#: Schema entry point for each input standard and version.
DDI_SCHEMAS: dict[tuple[str, str], str] = {
    ("ddi-lifecycle", "3.1"): "ddi_l_3_1/instance.xsd",
    ("ddi-lifecycle", "3.2"): "ddi_l_3_2/instance.xsd",
    ("ddi-lifecycle", "3.3"): "ddi_l_3_3/instance.xsd",
    ("ddi-codebook", "2.5"): "ddi_c_2_5/codebook.xsd",
}

_LABELS = {"ddi-lifecycle": "DDI-L", "ddi-codebook": "DDI-Codebook"}

#: No entities, no DTD, no network: for the input and the schemas alike.
_PARSER = etree.XMLParser(
    resolve_entities=False, no_network=True, huge_tree=False, load_dtd=False
)


@lru_cache(maxsize=len(DDI_SCHEMAS))
def ddi_schema(entry: str) -> etree.XMLSchema:
    """Compile one bundled DDI schema, once.

    Args:
        entry: A value of :data:`DDI_SCHEMAS`, such as
            ``"ddi_l_3_3/instance.xsd"``.

    ---

    Compile une fois un schéma DDI fourni.
    """
    xsd = files("ddi2sdmx").joinpath("schemas", *entry.split("/"))
    return etree.XMLSchema(etree.parse(str(xsd), _PARSER))


def input_errors(path: Path, limit: int | None = None) -> list[str]:
    """Check ``path`` against its DDI schema; return its problems.

    Args:
        path: A DDI-L 3.1/3.2/3.3 or DDI-Codebook 2.5 file. A DDI-Codebook
            2.6 file is refused: its schema is not bundled.
        limit: Most problems returned; all of them when ``None``.

    Returns:
        ``"line N: message"`` for each problem; empty when the file is
        valid.

    Raises:
        Ddi2SdmxError: If the file is missing, over the input limits, not
            XML, not a DDI version ddi2sdmx reads, or a version whose
            schema is not bundled.

    ---

    Vérifie ``path`` avec son schéma DDI ; retourne ses problèmes.
    """
    check_size(path)
    frontend, version = detect_format(path)
    entry = DDI_SCHEMAS.get((frontend, version))
    if entry is None:
        raise Ddi2SdmxError(
            f"{path} is {_LABELS[frontend]} {version}, and no {_LABELS[frontend]} "
            f"{version} schema is bundled with ddi2sdmx, so it cannot be checked. "
            "Convert it without --validate-input (validate_input=False)."
        )
    schema = ddi_schema(entry)
    try:
        doc = etree.parse(str(path), _PARSER)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(
            f"Could not parse {path} — is it a valid XML file? ({exc})"
        ) from exc
    try:
        valid = schema.validate(doc)
    except etree.XMLSchemaValidateError as exc:
        raise Ddi2SdmxError(
            f"Could not check {path} against the DDI schema: {exc}"
        ) from exc
    if valid:
        return []
    log: list[etree._LogEntry] = list(schema.error_log)  # type: ignore[call-overload]
    return [f"line {entry.line}: {entry.message}" for entry in log[:limit]]


def validate_input(path: Path, errors: list[str] | None = None) -> None:
    """Raise unless ``path`` is valid against its DDI schema.

    Args:
        path: The DDI file.
        errors: Problems already found (by the sandbox); checked here if
            ``None``.

    Raises:
        Ddi2SdmxError: Naming the first problems.

    ---

    Lève une erreur si ``path`` n'est pas valide selon son schéma DDI.
    """
    if errors is None:
        errors = input_errors(path)
    if not errors:
        return
    frontend, version = detect_format(path)
    shown = "\n  ".join(errors[:5])
    more = f"\n  ... and {len(errors) - 5} more" if len(errors) > 5 else ""
    raise Ddi2SdmxError(
        f"{path.name} is not valid {_LABELS[frontend]} {version} "
        f"(official DDI schema):\n  {shown}{more}"
    )
