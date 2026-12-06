"""Read conversion settings from a TOML file.

A config file keeps every choice for a conversion in one place, so the
same DSD can be rebuilt later. Write a starter file with
``ddi2sdmx inspect FILE --write-config conv.toml``, edit it, then run
``ddi2sdmx convert --config conv.toml``. Example::

    physical = "LFS.xml"          # relative to this file
    agency = "IE_CSO"
    lang = ["en", "fr"]
    dimensions = ["SEX", "REGION"]
    time_dimension = true
    validate = true
    output_sdmx = "LFS_DSD.xml"

---

Lit les paramètres de conversion dans un fichier TOML. Un fichier de
configuration garde tous les choix d'une conversion au même endroit
pour pouvoir reconstruire la même DSD plus tard.
"""

from __future__ import annotations

import tomllib
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    WithJsonSchema,
    field_validator,
)
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaValue
from pydantic_core import core_schema

from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import InputLimits

__all__ = [
    "CONFIG_KEYS",
    "SCHEMA_URL",
    "ConvertConfig",
    "config_json_schema",
    "load_config",
    "read_config",
]

#: Every key a config file may hold, and the kind of value it takes.
CONFIG_KEYS: dict[str, str] = {
    "physical": "path",
    "questionnaire": "path",
    "agency": "str",
    "dsd_id": "str",
    "lang": "str-list",
    "dimensions": "str-list",
    "time_dimension": "bool",
    "physical_instance": "str",
    "ncube": "str",
    "dataflow": "bool",
    "dataflow_id": "str",
    "artefact_version": "str",
    "study_urn": "str",
    "output_sdmx": "path",
    "output_prov": "path",
    "output_msd": "path",
    "output_metadata": "path",
    "validate": "bool",
    "prepared": "datetime",
    "format": "format",
    "sandbox": "bool",
    "validate_input": "bool",
    "key_from": "path",
    "cache_dir": "path",
    "canonical": "bool",
    "mapping": "path",
    "reuse_from": "path-list",
    "reuse_codelists": "table",
    "reuse_concepts": "table",
    "max_input_mb": "int",
    "max_objects": "int",
    "sandbox_memory_mb": "int",
    "sandbox_cpu_seconds": "int",
}

#: Config keys that become fields of :class:`~ddi2sdmx.limits.InputLimits`.
_LIMIT_KEYS = {
    "max_input_mb": "max_bytes",
    "max_objects": "max_objects",
    "sandbox_memory_mb": "memory_mb",
    "sandbox_cpu_seconds": "cpu_seconds",
}

#: Config keys whose :func:`ddi2sdmx.convert` argument has another name.
_CONVERT_NAMES = {
    "physical": "physical_path",
    "questionnaire": "questionnaire_path",
    "agency": "agency_id",
    "format": "output_format",
}

#: Where the published schema lives, for editors that fetch it by URL.
SCHEMA_URL = (
    "https://raw.githubusercontent.com/pbisson44/ddi2sdmx/main/"
    "src/ddi2sdmx/schemas/config.schema.json"
)

# A string or a list of strings, as the JSON Schema shows it.
_OneOrMany = Annotated[
    list[str] | None,
    WithJsonSchema(
        {
            "anyOf": [
                {"type": "string"},
                {"type": "array", "items": {"type": "string"}},
            ]
        }
    ),
]

_WANTED = {
    "bool": "true or false",
    "str": "a string",
    "path": "a file path string",
    "str-list": "a string or a list of strings",
    "datetime": "a TOML date-time such as 2026-10-27T12:00:00Z (no quotes)",
    "format": 'one of "sdmx-ml-3.0", "sdmx-ml-2.1" or "sdmx-json-2.0"',
    "int": "a whole number of at least 1",
    "path-list": "a list of file path strings",
    "table": 'a table of strings, e.g. { CL_FREQ = "SDMX:CL_FREQ(1.0)" }',
}


class ConvertConfig(BaseModel):
    """The keys of a ddi2sdmx config file, with their types.

    ``config.schema.json``, shipped in ``ddi2sdmx/schemas/``, is this
    model as a JSON Schema, for editors that check TOML files.

    ---

    Les clés d'un fichier de configuration ddi2sdmx et leurs types.
    """

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        title="ddi2sdmx convert configuration",
        json_schema_extra={
            "description": "Settings for 'ddi2sdmx convert --config FILE'."
        },
    )

    physical: str | None = Field(
        None, description="The DDI file to convert, relative to this config file."
    )
    questionnaire: str | None = Field(
        None, description="Optional second file with question text."
    )
    agency: str | None = Field(
        None, description="Agency that owns the structures, e.g. CA_STATCAN."
    )
    dsd_id: str | None = Field(None, description="ID of the DSD.")
    lang: _OneOrMany = Field(
        None, description="Label language, or several; the first is primary."
    )
    dimensions: _OneOrMany = Field(
        None, description="Variable names to use as dimensions."
    )
    time_dimension: bool | None = Field(
        None, description="Add a TIME_PERIOD time dimension."
    )
    physical_instance: str | None = Field(
        None, description="Convert one wave of a series file (ID or title)."
    )
    ncube: str | None = Field(
        None,
        description="Convert one aggregate table (DDI-Codebook nCube): ID, "
        "name or label.",
    )
    dataflow: bool | None = Field(None, description="Also write a Dataflow.")
    dataflow_id: str | None = Field(None, description="ID of the Dataflow.")
    artefact_version: str | None = Field(
        None, description="Version of every artefact, e.g. 1.0.0."
    )
    study_urn: str | None = Field(
        None, description="Persistent identifier of the study."
    )
    output_sdmx: str | None = Field(
        None, description="Where to write the SDMX, relative to this config file."
    )
    output_prov: str | None = Field(
        None,
        description="Where to write PROV-O provenance: Turtle, or JSON-LD (.jsonld).",
    )
    output_msd: str | None = Field(
        None,
        description="Where to write the metadata structure of the study "
        "documentation (DDI-Codebook, or a DDI-L StudyUnit or Group).",
    )
    output_metadata: str | None = Field(
        None,
        description="Where to write the study documentation as an SDMX metadata "
        "report (DDI-Codebook, or a DDI-L StudyUnit or Group).",
    )
    validate_output: bool | None = Field(
        None, alias="validate", description="Check the output; fail if invalid."
    )
    prepared: datetime | None = Field(
        None,
        description="Time written in the header; fixes it for reproducible output.",
    )
    format: Literal["sdmx-ml-3.0", "sdmx-ml-2.1", "sdmx-json-2.0"] | None = Field(
        None, description="Output format; default sdmx-ml-3.0."
    )
    sandbox: bool | None = Field(
        None,
        description="Parse the input in a separate process capped in memory and CPU.",
    )
    reuse_from: list[str] | None = Field(
        None, description="SDMX-ML files with codelists and concepts to reuse."
    )
    reuse_codelists: dict[str, str] | None = Field(
        None,
        description='Local codelist ID to an existing one, e.g. "SDMX:CL_FREQ(1.0)".',
    )
    reuse_concepts: dict[str, str] | None = Field(
        None,
        description="Component ID to an existing concept, e.g. "
        '"SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ".',
    )
    cache_dir: str | None = Field(
        None, description="Folder to keep documents read in, reused while unchanged."
    )
    mapping: str | None = Field(
        None, description="Mapping file: rules choosing dimensions and reuse."
    )
    canonical: bool | None = Field(
        None,
        description="Write the output in canonical form (C14N 2.0, or sorted "
        "compact JSON).",
    )
    key_from: str | None = Field(
        None,
        description="CSV of the data: its smallest key of coded variables "
        "becomes the dimensions. Not used, with a warning, when the dimensions "
        "are given.",
    )
    validate_input: bool | None = Field(
        None,
        description="Check the input and the questionnaire against the "
        "official DDI schema first.",
    )
    max_input_mb: int | None = Field(
        None, ge=1, description="Largest input file, in MB; default 2048."
    )
    max_objects: int | None = Field(
        None, ge=1, description="Most DDI objects read from one file; default 10e6."
    )
    sandbox_memory_mb: int | None = Field(
        None, ge=1, description="Memory cap of the sandboxed parser, in MB."
    )
    sandbox_cpu_seconds: int | None = Field(
        None, ge=1, description="CPU-time cap of the sandboxed parser, in seconds."
    )

    @field_validator("lang", "dimensions", mode="before")
    @classmethod
    def _one_or_many(cls, value: Any) -> Any:  # noqa: ANN401 - raw TOML value
        return [value] if isinstance(value, str) else value


class _TomlSchema(GenerateJsonSchema):
    """Schema generator for TOML: no nulls and no defaults to show."""

    def nullable_schema(self, schema: core_schema.NullableSchema) -> JsonSchemaValue:
        return self.generate_inner(schema["schema"])

    def default_schema(self, schema: core_schema.WithDefaultSchema) -> JsonSchemaValue:
        return self.generate_inner(schema["schema"])


def config_json_schema() -> dict[str, Any]:
    """Return the JSON Schema of a config file.

    It is the source of ``ddi2sdmx/schemas/config.schema.json``. Editors
    such as VS Code with Even Better TOML use it when the config file
    starts with ``#:schema <URL>``.

    ---

    Retourne le schéma JSON d'un fichier de configuration.
    """
    schema = ConvertConfig.model_json_schema(
        by_alias=True, schema_generator=_TomlSchema
    )
    for prop in schema["properties"].values():
        prop.pop("title", None)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": SCHEMA_URL,
        **schema,
    }


def read_config(path: Path | str) -> dict[str, Any]:
    """Read and check a config file, keyed by config key names.

    Paths are resolved relative to the config file's folder. ``lang``
    may be a single string or a list.

    Args:
        path: Path to the TOML file.

    Returns:
        A dict of config key to checked value.

    Raises:
        Ddi2SdmxError: If the file is missing, is not valid TOML, has
            an unknown key, or a value of the wrong type.

    ---

    Lit et vérifie un fichier de configuration. Les chemins sont
    résolus par rapport au dossier du fichier.
    """
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise Ddi2SdmxError(f"File not found: {cfg_path}")
    try:
        raw = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise Ddi2SdmxError(f"{cfg_path} is not valid TOML: {exc}") from exc

    try:
        model = ConvertConfig.model_validate(raw)
    except ValidationError as exc:
        raise Ddi2SdmxError(_explain(exc, cfg_path)) from None

    checked = model.model_dump(by_alias=True, exclude_unset=True)
    base = cfg_path.parent
    return {
        key: _resolve(CONFIG_KEYS[key], value, base) for key, value in checked.items()
    }


def _resolve(kind: str, value: Any, base: Path) -> Any:  # noqa: ANN401
    """Paths in a config file are relative to the file."""
    if kind == "path":
        return base / value
    if kind == "path-list":
        return [base / v for v in value]
    return value


def _explain(exc: ValidationError, cfg_path: Path) -> str:
    """Turn pydantic's errors into one plain sentence about the first."""
    errors = exc.errors()
    unknown = sorted(str(e["loc"][0]) for e in errors if e["type"] == "extra_forbidden")
    if unknown:
        return (
            f"Unknown key(s) in {cfg_path}: {', '.join(unknown)}. "
            f"Allowed: {', '.join(CONFIG_KEYS)}."
        )
    first = errors[0]
    key = str(first["loc"][0])
    if len(first["loc"]) > 1 and CONFIG_KEYS[key] == "str-list":
        return f"{key} in {cfg_path} must list strings only."
    return f"{key} in {cfg_path} must be {_WANTED[CONFIG_KEYS[key]]}."


def load_config(path: Path | str) -> dict[str, Any]:
    r"""Read a config file as keyword arguments for :func:`ddi2sdmx.convert`.

    Examples:
        >>> from pathlib import Path
        >>> from ddi2sdmx import convert
        >>> from ddi2sdmx.config import load_config
        >>> _ = Path("lfs.toml").write_text(
        ...     'physical = "LFS.xml"\nagency = "IE_CSO"\n', encoding="utf-8"
        ... )
        >>> result = convert(**load_config("lfs.toml"))
        >>> result.structure.agency
        'IE_CSO'

    Raises:
        Ddi2SdmxError: As :func:`read_config`, or if ``physical`` is
            missing.

    ---

    Lit un fichier de configuration sous forme d'arguments nommés pour
    :func:`ddi2sdmx.convert`.
    """
    checked = read_config(path)
    if "physical" not in checked:
        raise Ddi2SdmxError(f'{path} must set physical = "<DDI-L file>".')
    limits = limits_from(checked)
    kwargs = {
        _CONVERT_NAMES.get(k, k): v for k, v in checked.items() if k not in _LIMIT_KEYS
    }
    if limits is not None:
        kwargs["limits"] = limits
    return kwargs


def limits_from(settings: dict[str, Any]) -> InputLimits | None:
    """Build :class:`~ddi2sdmx.limits.InputLimits` from the limit keys set.

    Returns:
        ``None`` when no limit key is set (the defaults apply).

    ---

    Construit les limites d'entrée à partir des clés de limite.
    """
    chosen = {
        field: settings[key]
        for key, field in _LIMIT_KEYS.items()
        if settings.get(key) is not None
    }
    if not chosen:
        return None
    if "max_bytes" in chosen:
        chosen["max_bytes"] *= 1024 * 1024
    return InputLimits(**chosen)
