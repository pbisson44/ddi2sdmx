"""Command-line interface for ddi2sdmx.

Two commands are available:

- ``ddi2sdmx convert`` — convert a DDI-L file to SDMX.
- ``ddi2sdmx demo`` — run the bundled Labour Force Survey example.

---

Interface en ligne de commande pour ddi2sdmx.

Deux commandes sont disponibles :

- ``ddi2sdmx convert`` — convertit un fichier DDI-L en SDMX.
- ``ddi2sdmx demo`` — exécute l'exemple du sondage sur la
  population active fourni avec le paquet.
"""

from __future__ import annotations

import locale
import os
import sys
import warnings
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import click

from ddi2sdmx._version import __version__
from ddi2sdmx.exceptions import Ddi2SdmxError

if TYPE_CHECKING:
    from ddi2sdmx import ConversionResult
    from ddi2sdmx.backends.structure import StructureMessage
    from ddi2sdmx.inspection import Inspection
    from ddi2sdmx.model import Variable
    from ddi2sdmx.search.engine import Catalog, Hit

__all__ = ["main"]


def lang_is_french() -> bool:
    """Return True if the user's locale appears to be French.

    Checks the ``LANG`` and ``LANGUAGE`` environment variables and
    the system locale.

    ---

    Retourne True si la langue de l'utilisateur semble être le français.
    """
    for env_var in ("LANGUAGE", "LANG", "LC_ALL", "LC_MESSAGES"):
        val = os.environ.get(env_var, "")
        if val.lower().startswith("fr"):
            return True
    try:
        loc = locale.getlocale()[0] or ""
    except ValueError:  # an environment locale Python does not know
        return False
    return loc.lower().startswith("fr")


def _structure(result: ConversionResult) -> StructureMessage:
    """The message of a :func:`convert` result, which always sets it."""
    if result.structure is None:  # pragma: no cover - convert() always sets it
        raise Ddi2SdmxError("The conversion produced no structure.")
    return result.structure


def _h(en: str, fr: str) -> str:
    """Return the help string in French or English based on locale.

    Args:
        en: English help text.
        fr: French help text.

    Returns:
        The appropriate help string.

    ---

    Retourne le texte d'aide en français ou en anglais selon la locale.
    """
    return fr if lang_is_french() else en


def _one_language(text: str | None) -> str | None:
    """The half of a bilingual help text in the user's language.

    Command descriptions hold English, a ``---`` line, then French.
    """
    if not text:
        return text
    lines = text.splitlines()
    cut = next((i for i, line in enumerate(lines) if line.strip() == "---"), None)
    if cut is None:
        return text
    half = lines[cut + 1 :] if lang_is_french() else lines[:cut]
    return "\n".join(half).strip("\n")


class _OneLanguage:
    """Show a command's description in one language, not both."""

    help: str | None

    def format_help_text(
        self, ctx: click.Context, formatter: click.HelpFormatter
    ) -> None:
        """Write the description in the user's language."""
        saved, self.help = self.help, _one_language(self.help)
        try:
            super().format_help_text(ctx, formatter)  # type: ignore[misc]
        finally:
            self.help = saved

    def get_short_help_str(self, limit: int = 45) -> str:
        """The first sentence, in the user's language."""
        saved, self.help = self.help, _one_language(self.help)
        try:
            return str(super().get_short_help_str(limit))  # type: ignore[misc]
        finally:
            self.help = saved


class _Command(_OneLanguage, click.Command):
    """A command whose help is shown in the user's language."""


class _Group(_OneLanguage, click.Group):
    """A group whose help, and its commands' help, are in one language."""

    command_class = _Command
    group_class = type


#: Config keys whose command-line parameter has another name.
_PARAM_NAMES = {
    "format": "output_format",
    "reuse_codelists": "reuse",
    "reuse_concepts": "reuse_concept",
}


#: Settings that stop a conversion from writing any file, for the commands
#: that run one from a config file only to look at its result.
_NO_OUTPUTS: dict[str, None] = dict.fromkeys(
    ("output_sdmx", "output_prov", "output_msd", "output_metadata")
)

#: Help for --ncube, shared by convert, inspect and mapping.
_NCUBE_HELP = _h(
    "Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, "
    "name or label: its dimensions in rank order, OBS_VALUE named after "
    "its measure, and the measure's unit, method and scale as attributes. "
    "List them with 'ddi2sdmx inspect'.",
    "Construit la DSD d'un tableau agrégé (nCube DDI-Codebook), par ID, "
    "nom ou libellé : ses dimensions par rang, OBS_VALUE nommé d'après sa "
    "mesure, et l'unité, la méthode et l'échelle de la mesure comme "
    "attributs. Listez-les avec 'ddi2sdmx inspect'.",
)


def _parse_time(value: str | datetime | None) -> datetime | None:
    """Read an ISO 8601 time from the command line or a config file."""
    if value is None or isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise Ddi2SdmxError(
            f"--prepared must be an ISO 8601 time such as 2026-10-27T12:00:00Z, "
            f"not {value!r}."
        ) from None


@contextmanager
def _warnings_to_stderr() -> Iterator[None]:
    """Print warnings raised inside the block as plain ``Warning:`` lines.

    ---

    Affiche les avertissements levés dans le bloc sous forme de lignes
    ``Warning:`` simples.
    """
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            yield
        finally:
            seen: set[str] = set()
            for w in caught:
                text = str(w.message)
                if text not in seen:
                    seen.add(text)
                    click.echo(f"Warning: {text}", err=True)


@click.group(cls=_Group)
@click.version_option(__version__, prog_name="ddi2sdmx")
def main() -> None:
    """ddi2sdmx — Convert DDI-L metadata to SDMX.

    Run 'ddi2sdmx demo' to try the package with a built-in example.
    Run 'ddi2sdmx convert --help' for full conversion options.

    ---

    ddi2sdmx — Convertit les métadonnées DDI-L en SDMX.

    Exécutez 'ddi2sdmx demo' pour tester le paquet avec un exemple
    intégré. Exécutez 'ddi2sdmx convert --help' pour toutes les
    options de conversion.
    """


#: The input limits, on every command that reads a DDI file (config keys
#: of the same names: :func:`ddi2sdmx.config.limits_from`).
_LIMIT_OPTIONS = (
    click.option(
        "--max-input-mb",
        type=click.IntRange(min=1),
        default=None,
        metavar="MB",
        help=_h(
            "Refuse input files larger than this. Default 2048.",
            "Refuse les fichiers d'entrée plus gros. Défaut 2048.",
        ),
    ),
    click.option(
        "--max-objects",
        type=click.IntRange(min=1),
        default=None,
        metavar="N",
        help=_h(
            "Stop reading a file past this many DDI objects. Default 10000000.",
            "Arrête la lecture d'un fichier au-delà d'autant d'objets DDI. "
            "Défaut 10000000.",
        ),
    ),
    click.option(
        "--sandbox-memory-mb",
        type=click.IntRange(min=1),
        default=None,
        metavar="MB",
        help=_h(
            "Memory cap of the --sandbox parser. Default 4096.",
            "Plafond de mémoire de l'analyseur --sandbox. Défaut 4096.",
        ),
    ),
    click.option(
        "--sandbox-cpu-seconds",
        type=click.IntRange(min=1),
        default=None,
        metavar="SECONDS",
        help=_h(
            "CPU-time cap of the --sandbox parser. Default 600.",
            "Plafond de temps de calcul de l'analyseur --sandbox. Défaut 600.",
        ),
    ),
)


def _limit_options(command: Callable[..., Any]) -> Callable[..., Any]:
    """Add the input-limit options to a command."""
    for option in reversed(_LIMIT_OPTIONS):
        command = option(command)
    return command


@main.command("convert")
@click.option(
    "--config",
    "config_file",
    default=None,
    metavar="FILE",
    help=_h(
        "Read settings from a TOML config file (see 'ddi2sdmx inspect "
        "--write-config'). Flags given on the command line win.",
        "Lit les paramètres dans un fichier TOML (voir 'ddi2sdmx inspect "
        "--write-config'). Les indicateurs de la ligne de commande "
        "l'emportent.",
    ),
)
@click.option(
    "--physical",
    default=None,
    metavar="FILE",
    help=_h(
        "Path to the DDI-L XML file. Required unless --config sets it.",
        "Chemin vers le fichier XML DDI-L. Obligatoire sauf si --config le définit.",
    ),
)
@click.option(
    "--questionnaire",
    default=None,
    metavar="FILE",
    help=_h(
        "Optional DDI-L questionnaire file with question text.",
        "Fichier de questionnaire DDI-L optionnel avec le texte des questions.",
    ),
)
@click.option(
    "--agency",
    default="AGENCY",
    metavar="ID",
    help=_h(
        "Short code for the organisation that owns the data. Example: IE_CSO. "
        "Defaults to the agency the DDI file names, else AGENCY.",
        "Code court pour l'organisation propriétaire des données. Exemple : "
        "IE_CSO. Par défaut, l'agence que nomme le fichier DDI, sinon AGENCY.",
    ),
)
@click.option(
    "--dsd-id",
    default=None,
    metavar="ID",
    help=_h(
        "ID for the output DSD. Defaults to the chosen wave's first title in "
        "the file, whatever --lang is, else the input file name in capitals, "
        "without its extension.",
        "ID pour la DSD de sortie. Par défaut, le premier titre de la vague "
        "choisie dans le fichier, quel que soit --lang, sinon le nom du fichier "
        "d'entrée en majuscules, sans extension.",
    ),
)
@click.option(
    "--output-sdmx",
    default=None,
    metavar="FILE",
    help=_h(
        "Write SDMX XML to this file. If omitted, write to stdout.",
        "Écrit le XML SDMX dans ce fichier. Si omis, écrit sur stdout.",
    ),
)
@click.option(
    "--output-prov",
    default=None,
    metavar="FILE",
    help=_h(
        "Write PROV-O provenance here: Turtle, or JSON-LD for a .jsonld or "
        ".json name. If omitted, skip provenance.",
        "Écrit la provenance PROV-O ici : Turtle, ou JSON-LD pour un nom en "
        ".jsonld ou .json. Si omis, ignore la provenance.",
    ),
)
@click.option(
    "--output-msd",
    default=None,
    metavar="FILE",
    help=_h(
        "Write the metadata structure of the study documentation here "
        "(SDMX-ML 3.0), from DDI-Codebook or a DDI-L study.",
        "Écrit ici la structure de métadonnées de la documentation d'étude "
        "(SDMX-ML 3.0), d'après DDI-Codebook ou une étude DDI-L.",
    ),
)
@click.option(
    "--output-metadata",
    default=None,
    metavar="FILE",
    help=_h(
        "Write the study documentation here as an SDMX metadata report "
        "(SDMX-ML 3.0), from DDI-Codebook or a DDI-L study.",
        "Écrit ici la documentation d'étude en rapport de métadonnées SDMX "
        "(SDMX-ML 3.0), d'après DDI-Codebook ou une étude DDI-L.",
    ),
)
@click.option(
    "--lang",
    multiple=True,
    default=("en",),
    show_default=True,
    metavar="CODE",
    help=_h(
        "Language for labels, e.g. en or fr. Repeat for a bilingual DSD "
        "(--lang en --lang fr); the first is the primary language.",
        "Langue des libellés, ex. en ou fr. Répétez pour une DSD bilingue "
        "(--lang en --lang fr) ; la première est la langue principale.",
    ),
)
@click.option(
    "--study-urn",
    default=None,
    metavar="URN",
    help=_h(
        "Optional persistent identifier for the source study.",
        "Identifiant persistant optionnel pour l'étude source.",
    ),
)
@click.option(
    "--validate",
    is_flag=True,
    default=False,
    help=_h(
        "Check the output against the official SDMX-ML 3.0 schema and "
        "SDMX ID and reference rules (and with sdmx1, if installed).",
        "Vérifie la sortie avec le schéma officiel SDMX-ML 3.0 et les "
        "règles SDMX d'IDs et de références (et avec sdmx1, si installé).",
    ),
)
@click.option(
    "--dimension",
    "dimensions",
    multiple=True,
    metavar="NAME",
    help=_h(
        "DDI-L variable to use as a dimension. Repeat for several. "
        "Default: every coded variable.",
        "Variable DDI-L à utiliser comme dimension. Répétez pour en "
        "indiquer plusieurs. Défaut : chaque variable codée.",
    ),
)
@click.option(
    "--time-dimension",
    is_flag=True,
    default=False,
    help=_h(
        "Add a TIME_PERIOD time dimension.",
        "Ajoute une dimension temporelle TIME_PERIOD.",
    ),
)
@click.option(
    "--physical-instance",
    default=None,
    metavar="ID|LABEL",
    help=_h(
        "Build the DSD for one wave of a series file, by ID or label. "
        "List them with 'ddi2sdmx inspect'.",
        "Construit la DSD d'une seule vague d'un fichier de série, par ID "
        "ou libellé. Listez-les avec 'ddi2sdmx inspect'.",
    ),
)
@click.option(
    "--ncube",
    default=None,
    metavar="ID|NAME|LABEL",
    help=_NCUBE_HELP,
)
@click.option(
    "--dataflow",
    is_flag=True,
    default=False,
    help=_h(
        "Also write a Dataflow pointing at the DSD.",
        "Écrit aussi un Dataflow qui pointe vers la DSD.",
    ),
)
@click.option(
    "--dataflow-id",
    default=None,
    metavar="ID",
    help=_h(
        "ID of the Dataflow. Default: DF_ followed by the DSD ID.",
        "ID du Dataflow. Défaut : DF_ suivi de l'ID de la DSD.",
    ),
)
@click.option(
    "--artefact-version",
    default="1.0.0",
    show_default=True,
    metavar="VERSION",
    help=_h(
        "Version of every SDMX artefact written.",
        "Version de tous les artefacts SDMX écrits.",
    ),
)
@click.option(
    "--prepared",
    default=None,
    metavar="TIME",
    help=_h(
        "Time to write in the header, e.g. 2026-10-27T12:00:00Z. "
        "Default: SOURCE_DATE_EPOCH if set, else now. The same input and "
        "time give identical output.",
        "Heure écrite dans l'en-tête, p. ex. 2026-10-27T12:00:00Z. "
        "Défaut : SOURCE_DATE_EPOCH si défini, sinon maintenant.",
    ),
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["sdmx-ml-3.0", "sdmx-ml-2.1", "sdmx-json-2.0"]),
    default="sdmx-ml-3.0",
    show_default=True,
    help=_h(
        "Output format. --validate checks against its official schema.",
        "Format de sortie. --validate vérifie avec son schéma officiel.",
    ),
)
@click.option(
    "--sandbox",
    is_flag=True,
    default=False,
    help=_h(
        "Parse the input in a separate process capped in memory and CPU time. "
        "Use for files from untrusted sources (Linux, macOS).",
        "Analyse l'entrée dans un processus séparé, limité en mémoire et en "
        "temps de calcul. Pour les fichiers de source non fiable.",
    ),
)
@click.option(
    "--reuse",
    multiple=True,
    metavar="LOCAL=REF",
    help=_h(
        "Refer to an existing codelist instead of writing a local one, e.g. "
        "CL_FREQ=SDMX:CL_FREQ(1.0). Repeat for several; see 'ddi2sdmx suggest'.",
        "Référence une liste de codes existante au lieu d'écrire la sienne, "
        "p. ex. CL_FREQ=SDMX:CL_FREQ(1.0).",
    ),
)
@click.option(
    "--reuse-concept",
    multiple=True,
    metavar="LOCAL=REF",
    help=_h(
        "Refer to an existing concept, e.g. FREQ=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ.",
        "Référence un concept existant.",
    ),
)
@click.option(
    "--reuse-from",
    multiple=True,
    type=click.Path(dir_okay=False),
    metavar="FILE",
    help=_h(
        "SDMX-ML file with more codelists and concepts to reuse (the SDMX COG "
        "set is built in).",
        "Fichier SDMX-ML d'autres listes de codes et concepts réutilisables.",
    ),
)
@click.option(
    "--cache-dir",
    type=click.Path(file_okay=False),
    default=None,
    metavar="DIR",
    help=_h(
        "Keep documents read here and reuse them while the input is unchanged.",
        "Garde ici les documents lus et les réutilise tant que l'entrée ne change pas.",
    ),
)
@click.option(
    "--mapping",
    type=click.Path(dir_okay=False),
    default=None,
    metavar="TOML",
    help=_h(
        "Mapping file: rules choosing the dimensions and what to reuse.",
        "Fichier de règles : dimensions et éléments à réutiliser.",
    ),
)
@click.option(
    "--canonical",
    is_flag=True,
    default=False,
    help=_h(
        "Write the output in canonical form (C14N 2.0, or sorted compact JSON).",
        "Écrit la sortie sous forme canonique (C14N 2.0, ou JSON compact trié).",
    ),
)
@click.option(
    "--key-from",
    "key_from",
    type=click.Path(dir_okay=False),
    default=None,
    metavar="CSV",
    help=_h(
        "Data file whose smallest key of coded variables becomes the "
        "dimensions. Not used, with a warning, when the dimensions are given.",
        "Fichier de données dont la plus petite clé de variables codées devient "
        "les dimensions. Inutilisé, avec un avertissement, si elles sont données.",
    ),
)
@click.option(
    "--validate-input",
    is_flag=True,
    default=False,
    help=_h(
        "Check the input and the questionnaire against the official DDI "
        "schema of their version first.",
        "Vérifie d'abord l'entrée et le questionnaire avec le schéma DDI "
        "officiel de leur version.",
    ),
)
@_limit_options
@click.pass_context
def _convert_cmd(
    ctx: click.Context,
    config_file: str | None,
    physical: str | None,
    questionnaire: str | None,
    agency: str,
    dsd_id: str | None,
    output_sdmx: str | None,
    output_prov: str | None,
    output_msd: str | None,
    output_metadata: str | None,
    lang: tuple[str, ...],
    study_urn: str | None,
    validate: bool,
    dimensions: tuple[str, ...],
    time_dimension: bool,
    physical_instance: str | None,
    ncube: str | None,
    dataflow: bool,
    dataflow_id: str | None,
    artefact_version: str,
    prepared: str | None,
    output_format: str,
    sandbox: bool,
    reuse: tuple[str, ...],
    reuse_concept: tuple[str, ...],
    reuse_from: tuple[str, ...],
    cache_dir: str | None,
    mapping: str | None,
    canonical: bool,
    key_from: str | None,
    validate_input: bool,
    max_input_mb: int | None,
    max_objects: int | None,
    sandbox_memory_mb: int | None,
    sandbox_cpu_seconds: int | None,
) -> None:
    """Convert a DDI-L file to an SDMX Data Structure Definition.

    Give the file with --physical, or put every setting in a TOML file
    and pass --config. Stats are printed to stderr so they do not
    pollute piped SDMX output.

    ---

    Convertit un fichier DDI-L en définition de structure de données SDMX.

    Indiquez le fichier avec --physical, ou mettez tous les paramètres
    dans un fichier TOML et passez --config. Les statistiques sont
    affichées sur stderr pour ne pas polluer la sortie SDMX canalisée.
    """
    from ddi2sdmx import convert
    from ddi2sdmx.config import limits_from, read_config

    opts: dict[str, Any] = {
        "physical": physical,
        "questionnaire": questionnaire,
        "agency": agency,
        "dsd_id": dsd_id,
        "output_sdmx": output_sdmx,
        "output_prov": output_prov,
        "output_msd": output_msd,
        "output_metadata": output_metadata,
        "lang": list(lang),
        "study_urn": study_urn,
        "validate": validate,
        "dimensions": list(dimensions),
        "time_dimension": time_dimension,
        "physical_instance": physical_instance,
        "ncube": ncube,
        "dataflow": dataflow,
        "dataflow_id": dataflow_id,
        "artefact_version": artefact_version,
        "prepared": prepared,
        "format": output_format,
        "sandbox": sandbox,
        "validate_input": validate_input,
        "key_from": key_from,
        "cache_dir": cache_dir,
        "canonical": canonical,
        "mapping": mapping,
        "reuse_codelists": _pairs(reuse, "--reuse"),
        "reuse_concepts": _pairs(reuse_concept, "--reuse-concept"),
        "reuse_from": list(reuse_from),
        "max_input_mb": max_input_mb,
        "max_objects": max_objects,
        "sandbox_memory_mb": sandbox_memory_mb,
        "sandbox_cpu_seconds": sandbox_cpu_seconds,
    }
    try:
        if config_file is not None:
            for key, value in read_config(config_file).items():
                source = ctx.get_parameter_source(_PARAM_NAMES.get(key, key))
                if source in (None, click.core.ParameterSource.DEFAULT):
                    opts[key] = value
        if not opts["physical"]:
            raise Ddi2SdmxError(
                "Give the DDI-L file with --physical, or set physical in --config."
            )
        with _warnings_to_stderr():
            result = convert(
                physical_path=opts["physical"],
                questionnaire_path=opts["questionnaire"],
                agency_id=opts["agency"],
                dsd_id=opts["dsd_id"],
                output_sdmx=opts["output_sdmx"],
                output_prov=opts["output_prov"],
                lang=opts["lang"],
                study_urn=opts["study_urn"],
                validate=opts["validate"],
                dimensions=opts["dimensions"] or None,
                time_dimension=opts["time_dimension"],
                physical_instance=opts["physical_instance"],
                ncube=opts["ncube"],
                dataflow=opts["dataflow"] or opts["dataflow_id"] is not None,
                dataflow_id=opts["dataflow_id"],
                artefact_version=opts["artefact_version"],
                prepared=_parse_time(opts["prepared"]),
                output_format=opts["format"],
                sandbox=opts["sandbox"],
                limits=limits_from(opts),
                validate_input=opts["validate_input"],
                key_from=opts["key_from"],
                cache_dir=opts["cache_dir"],
                canonical=opts["canonical"],
                mapping=opts["mapping"],
                reuse_codelists=opts["reuse_codelists"],
                reuse_concepts=opts["reuse_concepts"],
                reuse_from=opts["reuse_from"],
                output_msd=opts["output_msd"],
                output_metadata=opts["output_metadata"],
            )
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)

    output_sdmx = opts["output_sdmx"]
    validate = opts["validate"]

    if validate:
        click.echo("SDMX validation passed.", err=True)

    # Print SDMX to stdout if no output file was given
    if output_sdmx is None:
        sys.stdout.buffer.write(result.sdmx_bytes)

    # Always print stats to stderr
    click.echo("\n--- Conversion summary ---", err=True)
    click.echo(str(result.stats), err=True)


@main.command("inspect")
@click.argument("file", metavar="FILE")
@click.option(
    "--lang",
    default=None,
    metavar="CODE",
    help=_h(
        "Language for labels. Default: the first found.",
        "Langue des libellés. Défaut : la première trouvée.",
    ),
)
@click.option(
    "--physical-instance",
    default=None,
    metavar="ID|LABEL",
    help=_h(
        "Only look at this wave of a series file.",
        "N'examine que cette vague d'un fichier de série.",
    ),
)
@click.option("--ncube", default=None, metavar="ID|NAME|LABEL", help=_NCUBE_HELP)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help=_h("Print JSON instead of tables.", "Affiche du JSON au lieu de tableaux."),
)
@click.option(
    "--write-config",
    default=None,
    metavar="FILE",
    help=_h(
        "Write a starter TOML config listing the waves, aggregate tables "
        "and dimension candidates, for 'ddi2sdmx convert --config'.",
        "Écrit un fichier TOML de départ listant les vagues, les tableaux "
        "agrégés et les dimensions possibles, pour "
        "'ddi2sdmx convert --config'.",
    ),
)
@click.option(
    "--sandbox",
    is_flag=True,
    default=False,
    help=_h(
        "Read the file in a separate process capped in memory and CPU time, "
        "as convert --sandbox does (Linux, macOS).",
        "Lit le fichier dans un processus séparé, limité en mémoire et en "
        "temps de calcul, comme convert --sandbox.",
    ),
)
@_limit_options
def _inspect_cmd(
    file: str,
    lang: str | None,
    physical_instance: str | None,
    ncube: str | None,
    as_json: bool,
    write_config: str | None,
    sandbox: bool,
    **limits: int | None,
) -> None:
    """Show the waves, tables and SDMX components a DDI file would give.

    Use it to choose --dimension and --physical-instance, or --ncube,
    before converting.

    ---

    Affiche les vagues, les tableaux et les composantes SDMX d'un fichier
    DDI, pour choisir --dimension et --physical-instance, ou --ncube,
    avant la conversion.
    """
    from ddi2sdmx.config import limits_from
    from ddi2sdmx.inspection import inspect_file, starter_config

    try:
        info = inspect_file(
            file,
            lang=lang,
            physical_instance=physical_instance,
            ncube=ncube,
            sandbox=sandbox,
            limits=limits_from(limits),
        )
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)

    if write_config is not None:
        target = Path(write_config)
        if target.exists():
            click.echo(f"{target} already exists; not overwriting it.", err=True)
            sys.exit(1)
        target.write_text(starter_config(info, target), encoding="utf-8")
        click.echo(f"Starter config written to {target}", err=True)

    if as_json:
        click.echo(info.to_json())
        return

    click.echo(f"File      : {info.path.name} ({info.input_format} {info.ddi_version})")
    click.echo(f"Agency    : {info.agency or '-'}")
    click.echo(f"Variables : {info.n_variables}")
    if info.waves:
        click.echo(f"\nWaves ({len(info.waves)}) — use with --physical-instance")
        click.echo(f"  {'ID':<40} {'VARS':>5}  LABEL")
        for w in info.waves:
            click.echo(f"  {w.id:<40} {w.n_variables:>5}  {w.label}")
    _echo_tables(info)
    n_dims = sum(c.role == "dimension" for c in info.components)
    click.echo(
        f"\nComponents ({len(info.components)}, {n_dims} dimensions"
        + (f" of {info.table})" if info.table else " by default)")
        + ("" if info.table else " — use NAME with --dimension")
    )
    click.echo(
        f"  {'ROLE':<9} {'NAME':<28} {'TYPE':<8} {'CODES':>5} {'MERGED':>6}  LABEL"
    )
    for c in info.components:
        role = {"dimension": "dim", "time": "time", "measure": "measure"}.get(
            c.role, "attr"
        )
        codes = str(c.n_codes) if c.codelist_id else "-"
        click.echo(
            f"  {role:<9} {c.name:<28} {c.representation:<8} {codes:>5} "
            f"{c.n_sources:>6}  {c.label}"
        )


def _echo_tables(info: Inspection) -> None:
    """Print the aggregate tables of an inspection, if it found any."""
    if not info.tables:
        return
    click.echo(f"\nAggregate tables ({len(info.tables)}) — use with --ncube")
    click.echo(f"  {'ID':<24} {'DIMS':>4}  {'MEASURE':<16} LABEL")
    for t in info.tables:
        click.echo(
            f"  {t.id:<24} {len(t.dimensions):>4}  {t.measure or '-':<16} {t.label}"
        )


def _registry_options(func: Any) -> Any:  # noqa: ANN401 - click decorators
    """Options shared by 'plan' and 'apply'."""
    for option in reversed(
        [
            click.option(
                "--config",
                "config_file",
                required=True,
                metavar="FILE",
                help=_h(
                    "TOML config of the conversion (see 'convert --config').",
                    "Configuration TOML de la conversion (voir 'convert --config').",
                ),
            ),
            click.option(
                "--registry",
                "registry_url",
                required=True,
                metavar="URL",
                help=_h(
                    "SDMX REST base URL of the registry, e.g. "
                    "https://host/ws/public/sdmxapi/rest (FMR) or "
                    "https://host/rest (.Stat Suite).",
                    "URL de base SDMX REST du registre, p. ex. "
                    "https://hote/ws/public/sdmxapi/rest (FMR) ou "
                    "https://hote/rest (.Stat Suite).",
                ),
            ),
            click.option(
                "--registry-type",
                required=True,
                type=click.Choice(["fmr", "dotstat"]),
                help=_h(
                    "fmr: Fusion Metadata Registry; dotstat: .Stat Suite.",
                    "fmr : Fusion Metadata Registry ; dotstat : .Stat Suite.",
                ),
            ),
        ]
    ):
        func = option(func)
    return func


def _load_for_registry(config_file: str) -> dict[str, Any]:
    from ddi2sdmx.config import load_config

    return load_config(config_file)


def _pairs(values: tuple[str, ...], option: str) -> dict[str, str]:
    """``LOCAL=REF`` options as a dict."""
    pairs: dict[str, str] = {}
    for value in values:
        local, sep, ref = value.partition("=")
        if not sep or not local.strip() or not ref.strip():
            raise click.BadParameter(f"{value!r}: write LOCAL=REF.", param_hint=option)
        pairs[local.strip()] = ref.strip()
    return pairs


@main.command("suggest")
@click.option(
    "--config",
    "config_file",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help=_h("Conversion settings (TOML).", "Paramètres de conversion (TOML)."),
)
@click.option(
    "--reuse-from",
    multiple=True,
    type=click.Path(dir_okay=False),
    metavar="FILE",
    help=_h(
        "More SDMX-ML references (the SDMX COG set is built in).",
        "D'autres références SDMX-ML (le jeu COG SDMX est intégré).",
    ),
)
@click.option(
    "--ai",
    is_flag=True,
    default=False,
    help=_h(
        "Also ask Claude (sends names, labels and codes, never data, to the "
        "Anthropic API; needs ANTHROPIC_API_KEY and ddi2sdmx[ai]).",
        "Demande aussi à Claude (envoie noms, libellés et codes, jamais de "
        "données, à l'API d'Anthropic).",
    ),
)
def _suggest_cmd(config_file: str, reuse_from: tuple[str, ...], ai: bool) -> None:
    """Propose existing codelists and concepts to reuse.

    Converts with the config (writing nothing), compares the result with
    the SDMX COG set and any --reuse-from files, and prints the
    proposals with their evidence, then the lines to paste into the
    config file.

    ---

    Propose des listes de codes et concepts existants à réutiliser.
    """
    from ddi2sdmx import convert
    from ddi2sdmx.config import load_config
    from ddi2sdmx.reuse import load_references, suggest

    try:
        settings = load_config(config_file)
        settings.update(_NO_OUTPUTS, validate=False)
        with _warnings_to_stderr():
            result = convert(**settings)
        refs = load_references([*settings.get("reuse_from", ()), *reuse_from])
        msg = _structure(result)
        found = suggest(msg, refs)
        proposals = None
        if ai:
            from ddi2sdmx.ai import ask_claude

            proposals = ask_claude(msg, refs)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    if proposals is not None:
        _show_ai(proposals)
    if not found:
        click.echo("Nothing to reuse: no reference matches.")
        return
    for s in found:
        click.echo(f"{s.score:4.2f}  {s.kind:8}  {s.local} -> {s.ref}  ({s.why})")
    click.echo("\n# Paste into the config, keeping the ones you agree with:")
    for kind, table in (("codelist", "reuse_codelists"), ("concept", "reuse_concepts")):
        lines = [s.config_line() for s in found if s.kind == kind]
        if lines:
            click.echo(f"{table} = {{ {', '.join(lines)} }}")


def _show_ai(proposals: Any) -> None:  # noqa: ANN401 - ddi2sdmx.ai.AiProposals
    """Print Claude's checked proposals, the dropped ones, and its notes."""
    click.echo(f"# Proposals from {proposals.model}, checked; review before use:")
    config = proposals.config()
    click.echo(config or "# (none)")
    for line in proposals.rejected:
        click.echo(f"# dropped: {line}")
    if proposals.notes:
        click.echo(f"# notes: {proposals.notes}")
    click.echo("")


_METADATA_OPTION = click.option(
    "--metadata",
    is_flag=True,
    default=False,
    help=_h(
        "Also publish the study documentation as reference metadata: the "
        "metadata structure DDI_C_MSD, then the report.",
        "Publie aussi la documentation d'étude en métadonnées de référence : "
        "la structure de métadonnées DDI_C_MSD, puis le rapport.",
    ),
)


@main.command("plan")
@_registry_options
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help=_h("Print JSON instead of text.", "Affiche du JSON au lieu de texte."),
)
@_METADATA_OPTION
def _plan_cmd(
    config_file: str,
    registry_url: str,
    registry_type: str,
    as_json: bool,
    metadata: bool,
) -> None:
    """Show what publishing to a registry would change.

    Converts as 'convert --config' would, reads the registry's latest
    version of the same DSD, lists the differences and proposes the next
    version (major, minor or patch, by SDMX semantic versioning). With
    --metadata, also says what publishing the reference metadata would
    send. Sends nothing.

    ---

    Montre ce que la publication dans un registre changerait, et propose
    la version suivante. N'envoie rien.
    """
    import json

    from ddi2sdmx.registry import make_registry, plan

    try:
        with _warnings_to_stderr():
            registry = make_registry(registry_type, registry_url)
            result = plan(
                registry, metadata=metadata, **_load_for_registry(config_file)
            )
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    if as_json:
        click.echo(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        click.echo(str(result))


@main.command("apply")
@_registry_options
@click.option(
    "--submit-url",
    default=None,
    metavar="URL",
    help=_h(
        "Where to send structures, if not the registry's usual address.",
        "Où envoyer les structures, si ce n'est pas l'adresse habituelle.",
    ),
)
@click.option(
    "--action",
    type=click.Choice(["auto", "Append", "Merge", "Replace"]),
    default="auto",
    show_default=True,
    help=_h(
        "FMR import action. auto: Append for a new structure, Replace for a "
        "new version (earlier versions are kept). Content already published "
        "at the same version is never overwritten.",
        "Action d'import FMR. auto : Append pour une nouvelle structure, "
        "Replace pour une nouvelle version (les anciennes sont gardées).",
    ),
)
@click.option(
    "--create-agency",
    is_flag=True,
    default=False,
    help=_h(
        "FMR: add a missing agency to the registry's agency scheme.",
        "FMR : ajoute un organisme manquant au schéma d'organismes du registre.",
    ),
)
@click.option(
    "--yes",
    is_flag=True,
    default=False,
    help=_h(
        "Really send. Without it, apply only shows what it would send.",
        "Envoie vraiment. Sans cette option, apply montre seulement ce qui "
        "serait envoyé.",
    ),
)
@_METADATA_OPTION
@click.option(
    "--metadata-url",
    default=None,
    metavar="URL",
    help=_h(
        "FMR, with --metadata: where to send the report, if not "
        "https://host/ws/secure/sdmx/v2/metadata.",
        "FMR, avec --metadata : où envoyer le rapport, si ce n'est pas "
        "https://hote/ws/secure/sdmx/v2/metadata.",
    ),
)
@click.option(
    "--transfer-url",
    default=None,
    metavar="URL",
    help=_h(
        ".Stat Suite, with --metadata: base URL of the Transfer service, "
        "without its API version.",
        ".Stat Suite, avec --metadata : URL de base du service Transfer, "
        "sans sa version d'API.",
    ),
)
@click.option(
    "--dataspace",
    default=None,
    metavar="NAME",
    help=_h(
        ".Stat Suite, with --metadata: the Transfer service's name for the "
        "data space of this NSI, e.g. design.",
        ".Stat Suite, avec --metadata : le nom, pour le service Transfer, de "
        "l'espace de données de ce NSI, p. ex. design.",
    ),
)
@click.option(
    "--wait",
    type=click.FloatRange(min=0),
    default=0.0,
    metavar="SECONDS",
    help=_h(
        ".Stat Suite, with --metadata: follow the report's import for up to "
        "this long. 0 (default): stop once it is registered.",
        ".Stat Suite, avec --metadata : suit l'import du rapport pendant ce "
        "temps au plus. 0 (défaut) : s'arrête dès qu'il est enregistré.",
    ),
)
def _apply_cmd(
    config_file: str,
    registry_url: str,
    registry_type: str,
    submit_url: str | None,
    action: str,
    create_agency: bool,
    yes: bool,
    metadata: bool,
    metadata_url: str | None,
    transfer_url: str | None,
    dataspace: str | None,
    wait: float,
) -> None:
    """Publish a conversion to a registry with the proposed version.

    Credentials come from the environment: DDI2SDMX_REGISTRY_TOKEN, or
    DDI2SDMX_REGISTRY_USER and DDI2SDMX_REGISTRY_PASSWORD (FMR only).
    With --metadata, the reference metadata is published too: on FMR
    after the DSD; on the .Stat Suite through its Transfer service, which
    needs the token.

    ---

    Publie une conversion dans un registre avec la version proposée.
    Identifiants : variables d'environnement DDI2SDMX_REGISTRY_*.
    """
    from ddi2sdmx.registry import apply, make_registry

    extra = _registry_extra(
        registry_type,
        metadata,
        submit_url=submit_url,
        action=action,
        metadata_url=metadata_url,
        transfer_url=transfer_url,
        dataspace=dataspace,
        wait=wait,
    )
    try:
        with _warnings_to_stderr():
            registry = make_registry(registry_type, registry_url, **extra)
            outcome = apply(
                registry,
                yes=yes,
                create_agency=create_agency,
                metadata=metadata,
                wait=wait,
                **_load_for_registry(config_file),
            )
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)

    click.echo(str(outcome.plan))
    if not outcome.steps:
        if metadata:
            click.echo("\nNothing to send.", err=True)
        return
    if metadata:
        _print_steps(outcome, wait)
    else:
        _print_apply(outcome, registry.submit_url)


#: Options of 'apply' that only one registry type takes, and only with
#: --metadata where marked.
_TYPE_OPTIONS: dict[str, tuple[str, bool]] = {
    "action": ("fmr", False),
    "metadata_url": ("fmr", True),
    "transfer_url": ("dotstat", True),
    "dataspace": ("dotstat", True),
    "wait": ("dotstat", True),
}


def _registry_extra(
    registry_type: str,
    metadata: bool,
    **given: Any,  # noqa: ANN401
) -> dict[str, Any]:
    """The client arguments of ``registry_type``; refuse the other type's."""
    extra = {"submit_url": given.pop("submit_url")}
    defaults: dict[str, Any] = {"action": "auto", "wait": 0.0}
    for name, value in given.items():
        kind, needs_metadata = _TYPE_OPTIONS[name]
        if value in (None, defaults.get(name)):
            continue
        option = "--" + name.replace("_", "-")
        if kind != registry_type:
            raise click.UsageError(
                f"{option} is for --registry-type {kind}, not {registry_type}."
            )
        if needs_metadata and not metadata:
            raise click.UsageError(f"{option} goes with --metadata.")
        if name != "wait":
            extra[name] = value
    return extra


def _print_apply(outcome: Any, submit_url: str) -> None:  # noqa: ANN401
    """What apply did with the structures alone, as it always printed it."""
    agencies = ", ".join(outcome.agencies)
    if not outcome.submitted:
        click.echo(
            f"\nNothing sent. Run again with --yes to submit "
            f"{len(outcome.data)} bytes to {submit_url}.",
            err=True,
        )
        if agencies:
            click.echo(
                f"It would first add agency {agencies} to the registry's "
                "agency scheme (SDMX:AGENCIES).",
                err=True,
            )
        return
    if agencies:
        click.echo(
            f"Added agency {agencies} to the registry's agency scheme (SDMX:AGENCIES).",
            err=True,
        )
    answer = outcome.result
    for line in answer.messages if answer else []:
        click.echo(f"  {line}", err=True)
    if answer is None or not answer.ok:
        status = f"HTTP {answer.status_code}" if answer else "no answer"
        click.echo(f"The registry did not accept everything ({status}).", err=True)
        sys.exit(1)
    click.echo(
        f"Published {outcome.plan.dsd} {outcome.plan.proposed_version} "
        f"to {submit_url}.",
        err=True,
    )


def _print_steps(outcome: Any, wait: float) -> None:  # noqa: ANN401
    """What apply --metadata sent, step by step, or would send."""
    agencies = ", ".join(outcome.agencies)
    if not outcome.submitted:
        click.echo("\nNothing sent. Run again with --yes to send, in order:", err=True)
        for n, step in enumerate(outcome.steps, start=1):
            size = f"{len(step.data)} bytes to " if step.data else ""
            click.echo(f"  {n}. {step.name}: {size}{step.url}", err=True)
        if agencies:
            click.echo(
                f"It would first add agency {agencies} to the registry's "
                "agency scheme (SDMX:AGENCIES).",
                err=True,
            )
        return
    if agencies:
        click.echo(
            f"Added agency {agencies} to the registry's agency scheme (SDMX:AGENCIES).",
            err=True,
        )
    request = ""
    for step in outcome.steps:
        answer = step.result
        click.echo(f"{step.name}: {step.url}", err=True)
        for line in answer.messages:
            click.echo(f"  {line}", err=True)
        if not answer.ok:
            click.echo(
                f"The registry did not accept the {step.name} "
                f"(HTTP {answer.status_code}).",
                err=True,
            )
            sys.exit(1)
        request = answer.request_id or request
    names = [step.name for step in outcome.steps]
    done = {
        "structures": f"{outcome.plan.dsd} {outcome.plan.proposed_version}",
        "metadata structures": "the metadata structure",
        "report": f"the reference metadata ({outcome.plan.metadata.n_values} values)",
    }
    published = [what for name, what in done.items() if name in names]
    listed = ", ".join(published[:-1]) + " and " if len(published) > 1 else ""
    click.echo(f"Published {listed}{published[-1]}.", err=True)
    if request and not wait:
        click.echo(
            f"The Transfer service is importing the report as request {request}: "
            "follow it in the Data Lifecycle Manager, or use --wait.",
            err=True,
        )


@main.command("search")
@click.argument("query", nargs=-1)
@click.option(
    "--file",
    "files",
    multiple=True,
    type=click.Path(exists=True, dir_okay=False),
    help=_h("DDI file to index (repeat).", "Fichier DDI à indexer (répétable)."),
)
@click.option(
    "--db",
    type=click.Path(dir_okay=False),
    default=None,
    help=_h(
        "Index file to keep and reuse; in memory without it.",
        "Fichier d'index à garder et réutiliser ; en mémoire sinon.",
    ),
)
@click.option(
    "--kind",
    "kinds",
    multiple=True,
    type=click.Choice(["variable", "codelist", "code", "concept", "question"]),
    help=_h("Only results of this kind (repeat).", "Seulement ce genre (répétable)."),
)
@click.option(
    "--limit",
    default=10,
    show_default=True,
    type=click.IntRange(min=1),
    help=_h("How many results to show.", "Combien de résultats afficher."),
)
@click.option(
    "--vectors",
    is_flag=True,
    default=False,
    help=_h(
        "Also rank by character n-gram vectors (index and query).",
        "Classe aussi par vecteurs de n-grammes de caractères.",
    ),
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    default=False,
    help=_h(
        "Print the results as JSON: key, kind, name, label, score.",
        "Affiche les résultats en JSON : clé, genre, nom, libellé, score.",
    ),
)
@click.option(
    "--related",
    metavar="KEY",
    default=None,
    help=_h(
        "Show what KEY links to, and what links to it.",
        "Affiche ce à quoi KEY est lié, et ce qui est lié à KEY.",
    ),
)
@click.option(
    "--dot",
    is_flag=True,
    default=False,
    help=_h(
        "With --related: a Graphviz graph.", "Avec --related : un graphe Graphviz."
    ),
)
@click.option(
    "--chose",
    metavar="KEY",
    default=None,
    help=_h(
        "Record that KEY was the right result for QUERY.",
        "Note que KEY était le bon résultat pour QUERY.",
    ),
)
@click.option(
    "--train",
    is_flag=True,
    default=False,
    help=_h(
        "Fit the ranking to the recorded choices.",
        "Ajuste le classement aux choix notés.",
    ),
)
def _search_cmd(
    query: tuple[str, ...],
    files: tuple[str, ...],
    db: str | None,
    kinds: tuple[str, ...],
    limit: int,
    vectors: bool,
    as_json: bool,
    related: str | None,
    dot: bool,
    chose: str | None,
    train: bool,
) -> None:
    """Search DDI metadata: variables, codes, concepts, questions.

    Matches English and French, with or without accents, and forgives
    typos. Index files with --file (kept with --db). Results show a KEY
    for --related and --chose.

    ---

    Cherche dans les métadonnées DDI : variables, codes, concepts,
    questions, en anglais et en français, avec ou sans accents.
    """
    from ddi2sdmx.search.engine import Catalog, HashingEmbedder

    text = " ".join(query)
    if dot and related is None:
        raise click.UsageError("--dot draws the links of an item: add --related KEY.")
    _check_index(files, db)
    catalog = Catalog(db, embedder=HashingEmbedder() if vectors else None)
    try:
        _feed_catalog(catalog, files, text, chose, train)
        if related is not None:
            _show_related(catalog, related, dot)
            return
        if not text or chose is not None or train:
            return
        hits = catalog.search(text, limit=limit, kinds=kinds or None)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    finally:
        catalog.close()
    _show_hits(hits, as_json)


def _check_index(files: Sequence[str], db: str | None) -> None:
    """Stop when there is nothing to search: no file and no index to read."""
    if files:
        return
    if db is None:
        click.echo(
            "Nothing to search: give a DDI file with --file, or an index "
            "kept with --db.",
            err=True,
        )
        sys.exit(1)
    if not Path(db).is_file():
        click.echo(
            f"No index at {db}. Build it first with --file FILE --db {db}.",
            err=True,
        )
        sys.exit(1)


def _feed_catalog(
    catalog: Catalog, files: Sequence[str], text: str, chose: str | None, train: bool
) -> None:
    """Index ``files``, record a choice, and train, as asked."""
    from ddi2sdmx.search.engine import FEATURES

    for path in files:
        with _warnings_to_stderr():
            n = catalog.add_file(path)
        click.echo(f"Indexed {n} items from {Path(path).name}.", err=True)
    if chose is not None:
        catalog.record_choice(text, chose)
        click.echo(f"Recorded: {chose!r} for {text!r}.", err=True)
    if train:
        n = catalog.train()
        weights = ", ".join(
            f"{f}={w:.2f}" for f, w in zip(FEATURES, catalog.weights(), strict=True)
        )
        click.echo(f"Learned from {n} pairs: {weights}", err=True)


def _show_related(catalog: Catalog, related: str, dot: bool) -> None:
    """Print what ``related`` links to, as a list or as Graphviz DOT."""
    if dot:
        click.echo(catalog.to_dot(related))
        return
    for direction, kind, other in catalog.neighbours(related):
        if direction == "out":  # the item has this codelist, question, ...
            click.echo(f"-> {kind:11} {other}")
        else:  # the item is the codelist, question, ... of the other one
            click.echo(f"<- {kind + ' of':11} {other}")


def _show_hits(hits: list[Hit], as_json: bool) -> None:
    """Print search results, as a table or as JSON."""
    import json

    if as_json:
        rows = [
            {
                "key": h.key,
                "kind": h.kind,
                "name": h.name,
                "label": h.label,
                "score": h.score,
            }
            for h in hits
        ]
        click.echo(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    if not hits:
        click.echo("No match.")
    for h in hits:
        click.echo(f"{h.score:6.2f}  {h.kind:9} {h.name:20} {h.label}  [{h.key}]")


@main.command("batch")
@click.argument(
    "configs", nargs=-1, required=True, type=click.Path(exists=True, dir_okay=False)
)
@click.option(
    "--workers",
    type=click.IntRange(min=1),
    default=None,
    help=_h(
        "How many conversions run at once; by default, one per CPU.",
        "Combien de conversions tournent à la fois ; par défaut, une par CPU.",
    ),
)
@click.option(
    "--cache-dir",
    type=click.Path(file_okay=False),
    default=None,
    help=_h(
        "Reuse documents already read (see convert --cache-dir).",
        "Réutilise les documents déjà lus.",
    ),
)
@click.option(
    "--executor",
    type=click.Choice(["auto", "thread", "process"]),
    default="auto",
    show_default=True,
    help=_h(
        "auto: threads on a free-threaded Python, processes otherwise.",
        "auto : fils sur un Python sans GIL, processus sinon.",
    ),
)
def _batch_cmd(
    configs: tuple[str, ...], workers: int | None, cache_dir: str | None, executor: str
) -> None:
    """Run many conversions at once, one per config file.

    Results are printed in the order given; one failing config does not
    stop the others, but makes the exit code 1.

    ---

    Lance plusieurs conversions à la fois, une par fichier de configuration.
    """
    from ddi2sdmx.batch import convert_many, free_threaded
    from ddi2sdmx.config import load_config

    jobs = []
    try:
        for cfg in configs:
            settings = load_config(cfg)
            if cache_dir is not None:
                settings["cache_dir"] = Path(cache_dir)
            jobs.append((cfg, settings))
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    threads = executor == "thread" or (executor == "auto" and free_threaded())
    mode = "threads" if threads else "processes"
    if executor == "auto":
        mode = "auto: threads, no GIL" if threads else "auto: processes"
    noun = "conversion" if len(jobs) == 1 else "conversions"
    click.echo(f"{len(jobs)} {noun} ({mode}).", err=True)
    results = convert_many(jobs, workers=workers, executor=executor)
    for r in results:
        status = "ok  " if r.ok else "FAIL"
        first = r.summary.splitlines()[0] if r.summary else ""
        click.echo(f"{status}  {r.seconds:6.2f}s  {r.name}  {r.output or first}")
        if not r.ok:  # the first line is on the FAIL line already
            for line in r.summary.splitlines()[1:]:
                click.echo(f"      {line}", err=True)
    failed = sum(not r.ok for r in results)
    click.echo(f"{len(results) - failed} done, {failed} failed.", err=True)
    if failed:
        sys.exit(1)


@main.group("store")
def _store_group() -> None:
    """Keep published structures: content-addressed, bitemporal.

    ---

    Garde les structures publiées : adressées par contenu, bitemporelles.
    """


_DB_OPTION = click.option(
    "--db",
    required=True,
    type=click.Path(dir_okay=False),
    help=_h("The store file.", "Le fichier du magasin."),
)
#: For commands that only read: a misspelt name is an error, not a new store.
_DB_READ = click.option(
    "--db",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help=_h("The store file.", "Le fichier du magasin."),
)


@_store_group.command("record")
@_DB_OPTION
@click.option("--config", "config_file", required=True, type=click.Path(exists=True))
@click.option(
    "--subject", required=True, help=_h("e.g. CA_STATCAN:LFS", "p. ex. CA_STATCAN:LFS")
)
@click.option("--valid-from", required=True, metavar="TIME")
@click.option("--valid-to", default=None, metavar="TIME")
@click.option(
    "--recorded-at",
    default=None,
    metavar="TIME",
    help=_h(
        "When the fact is recorded; now by default. Use it to replay a "
        "history. For a subject, recording times must go forward.",
        "Quand le fait est enregistré ; maintenant par défaut. Sert à rejouer "
        "un historique. Pour un sujet, les heures doivent avancer.",
    ),
)
def _store_record(
    db: str,
    config_file: str,
    subject: str,
    valid_from: str,
    valid_to: str | None,
    recorded_at: str | None,
) -> None:
    """Convert with the config and record the release as valid from a time.

    ---

    Convertit et enregistre la version comme valide à partir d'une date.
    """
    from ddi2sdmx import convert
    from ddi2sdmx.config import load_config
    from ddi2sdmx.store import Store

    store = Store(db)
    try:
        settings = load_config(config_file)
        settings.update(_NO_OUTPUTS)
        with _warnings_to_stderr():
            result = convert(**settings)
        msg = _structure(result)
        root = store.record(subject, msg, valid_from, valid_to, recorded_at)
        click.echo(f"lineage {store.put_lineage(result.lineage())}", err=True)
    except (Ddi2SdmxError, ValueError) as exc:
        click.echo(getattr(exc, "message", str(exc)), err=True)
        sys.exit(1)
    finally:
        store.close()
    click.echo(root)


@_store_group.command("as-of")
@_DB_READ
@click.option("--subject", required=True)
@click.option("--valid-at", required=True, metavar="TIME")
@click.option("--known-at", default=None, metavar="TIME")
@click.option(
    "--output-sdmx",
    type=click.Path(dir_okay=False),
    default=None,
    help=_h(
        "Write that release as SDMX-ML 3.0.", "Écrit cette version en SDMX-ML 3.0."
    ),
)
@click.option(
    "--prepared",
    default=None,
    metavar="TIME",
    help=_h(
        "Time to write in the header of --output-sdmx. Default: "
        "SOURCE_DATE_EPOCH if set, else now.",
        "Heure écrite dans l'en-tête de --output-sdmx. Défaut : "
        "SOURCE_DATE_EPOCH si défini, sinon maintenant.",
    ),
)
def _store_as_of(
    db: str,
    subject: str,
    valid_at: str,
    known_at: str | None,
    output_sdmx: str | None,
    prepared: str | None,
) -> None:
    """The release valid at a time, as known at another (now by default).

    ---

    La version valide à une date, telle que connue à une autre.
    """
    from ddi2sdmx.backends import sdmx_ml30
    from ddi2sdmx.store import Store

    store = Store(db)
    try:
        root = store.as_of(subject, valid_at, known_at)
        if root is None:
            click.echo(f"No release of {subject} is valid then.", err=True)
            sys.exit(1)
        if output_sdmx:
            msg = store.load_message(root, prepared)
            Path(output_sdmx).write_bytes(sdmx_ml30.render(msg))
    except (Ddi2SdmxError, ValueError) as exc:
        click.echo(getattr(exc, "message", str(exc)), err=True)
        sys.exit(1)
    finally:
        store.close()
    click.echo(root)


@_store_group.command("history")
@_DB_READ
@click.option("--subject", required=True)
def _store_history(db: str, subject: str) -> None:
    """Every fact recorded about a subject.

    ---

    Chaque fait enregistré sur un sujet.
    """
    from ddi2sdmx.store import Store

    store = Store(db)
    try:
        for f in store.history(subject):
            until = f.valid_to or "..."
            gone = f"  superseded {f.superseded_at}" if f.superseded_at else ""
            click.echo(
                f"{f.root[:16]}  valid {f.valid_from} .. {until}"
                f"  recorded {f.recorded_at}{gone}"
            )
    finally:
        store.close()


@_store_group.command("diff")
@_DB_READ
@click.argument("old")
@click.argument("new")
def _store_diff(db: str, old: str, new: str) -> None:
    """Artefacts added, removed and changed between two releases.

    ---

    Artefacts ajoutés, retirés et modifiés entre deux versions.
    """
    from ddi2sdmx.store import Store

    store = Store(db)
    try:
        for change, names in store.diff(old, new).items():
            for name in names:
                click.echo(f"{change:8} {name}")
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    finally:
        store.close()


@_store_group.command("verify")
@_DB_READ
def _store_verify(db: str) -> None:
    """Re-hash every object; fail if any changed.

    ---

    Recalcule chaque empreinte ; échoue si un objet a changé.
    """
    from ddi2sdmx.store import Store

    store = Store(db)
    try:
        bad = store.verify()
    finally:
        store.close()
    if bad:
        for digest in bad:
            click.echo(f"changed: {digest}", err=True)
        sys.exit(1)
    click.echo("All objects match their hashes.")


@_store_group.command("lineage")
@_DB_READ
@click.argument("root")
@click.option(
    "--check",
    "files",
    multiple=True,
    type=click.Path(exists=True, dir_okay=False),
    help=_h(
        "An input file to compare with the one recorded (repeatable).",
        "Un fichier d'entrée à comparer avec celui enregistré (répétable).",
    ),
)
def _store_lineage(db: str, root: str, files: tuple[str, ...]) -> None:
    """Show the Merkle lineage of an output; check input files against it.

    ---

    Affiche la lignée de Merkle d'une sortie ; compare des fichiers d'entrée.
    """
    import json

    from ddi2sdmx.lineage import check_inputs
    from ddi2sdmx.store import Store

    store = Store(db)
    try:
        nodes = store.lineage(root)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    finally:
        store.close()
    for name, node in nodes:
        # The name first, so a long line is cut after it, not before it.
        fields = dict(sorted(node["content"].items(), key=lambda kv: kv[0] != "name"))
        content = json.dumps(fields, ensure_ascii=False)
        if len(content) > 90:
            content = content[:87] + "..."
        click.echo(f"{name[:16]}  {node['kind']:8}  {content}")
    if files:
        verdicts = check_inputs(nodes, [Path(f) for f in files])
        for file_name, verdict in verdicts.items():
            click.echo(f"{verdict:12}  {file_name}")
        if any(v != "matches" for v in verdicts.values()):
            sys.exit(1)


@main.group("prov")
def _prov_group() -> None:
    """Query the provenance of many conversions with SPARQL.

    ---

    Interroge en SPARQL la provenance de nombreuses conversions.
    """


_PROV_DB = click.option(
    "--db",
    required=True,
    type=click.Path(file_okay=False),
    help=_h("The database folder.", "Le dossier de la base."),
)


@_prov_group.command("load")
@_PROV_DB
@click.argument("files", nargs=-1, required=True, type=click.Path(dir_okay=False))
def _prov_load(db: str, files: tuple[str, ...]) -> None:
    """Add provenance files (Turtle or JSON-LD) to the database.

    ---

    Ajoute des fichiers de provenance (Turtle ou JSON-LD) à la base.
    """
    from ddi2sdmx.provenance.sparql import ProvStore

    try:
        with ProvStore(db) as store:
            for file in files:
                click.echo(store.load(file))
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)


@_prov_group.command("query")
@_PROV_DB
@click.argument("sparql")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help=_h("Print the results as JSON.", "Affiche les résultats en JSON."),
)
def _prov_query(db: str, sparql: str, as_json: bool) -> None:
    """Run a SPARQL SELECT or ASK query over every provenance graph.

    The prefixes prov: and ddi2sdmx: are predefined.

    ---

    Exécute une requête SPARQL SELECT ou ASK sur tous les graphes.
    """
    import json

    from ddi2sdmx.provenance.sparql import ProvStore

    try:
        with ProvStore(db) as store:
            result = store.query(sparql)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    if as_json:
        click.echo(json.dumps(result, ensure_ascii=False, indent=2))
    elif isinstance(result, bool):
        click.echo("yes" if result else "no")
    else:
        for row in result:
            click.echo("\t".join("" if v is None else v for v in row.values()))


@_prov_group.command("trace")
@_PROV_DB
@click.argument("urn")
def _prov_trace(db: str, urn: str) -> None:
    """What an SDMX item (by URN) came from: DDI item, file, line, bytes.

    The DSD and the concept scheme come from the input file as a whole;
    a Dataflow comes from its DSD.

    ---

    Ce dont vient un élément SDMX (par URN) : élément DDI, fichier, ligne,
    octets. La DSD et le schéma de concepts viennent du fichier entier ; un
    Dataflow vient de sa DSD.
    """
    from ddi2sdmx.provenance.sparql import ProvStore

    try:
        with ProvStore(db) as store:
            rows = store.trace(urn)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    if not rows:
        click.echo(f"No provenance for {urn}.", err=True)
        sys.exit(1)
    for row in rows:
        where = ""
        if row["kind"] != "File" and (row["file"] or row["line"]):
            where = f"{row['file'] or '?'}:{row['line'] or '?'}"
        if row["start"] is not None:
            where += f" bytes {row['start']}-{row['end']}"
        where = f"  {where}" if where else ""
        click.echo(f"{row['kind']} {row['id']}{where}  in {row['graph']}")


@main.command("sign")
@click.argument("files", nargs=-1, required=True, type=click.Path(dir_okay=False))
@click.option(
    "--staging",
    is_flag=True,
    help=_h(
        "Use Sigstore's staging instance, for tests.",
        "Utilise l'instance de préproduction de Sigstore, pour les tests.",
    ),
)
def _sign_cmd(files: tuple[str, ...], staging: bool) -> None:
    """Sign files with Sigstore; write FILE.sigstore.json next to each.

    The identity comes from DDI2SDMX_SIGSTORE_TOKEN or the CI environment
    (GitHub Actions with id-token: write).

    ---

    Signe des fichiers avec Sigstore ; écrit FICHIER.sigstore.json.
    """
    from ddi2sdmx.signing import sign_file

    # Check every file first: a signature is public as soon as it is made.
    missing = [file for file in files if not Path(file).is_file()]
    for file in missing:
        click.echo(f"File not found: {file}", err=True)
    if missing:
        sys.exit(1)
    try:
        for file in files:
            click.echo(sign_file(file, staging=staging))
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)


@main.command("verify-signature")
@click.argument("file", type=click.Path(dir_okay=False))
@click.option(
    "--identity",
    required=True,
    help=_h(
        "The identity expected to have signed (an email or a workflow URL).",
        "L'identité qui doit avoir signé (un courriel ou l'URL d'un flux).",
    ),
)
@click.option(
    "--issuer",
    required=True,
    help=_h(
        "The signer's sign-in service, "
        "e.g. https://token.actions.githubusercontent.com",
        "Le service de connexion du signataire, "
        "p. ex. https://token.actions.githubusercontent.com",
    ),
)
@click.option(
    "--bundle",
    default=None,
    type=click.Path(dir_okay=False),
    help=_h(
        "The Sigstore bundle; by default FILE.sigstore.json.",
        "Le paquet Sigstore ; par défaut FICHIER.sigstore.json.",
    ),
)
@click.option(
    "--staging",
    is_flag=True,
    help=_h(
        "Use Sigstore's staging instance, for tests.",
        "Utilise l'instance de préproduction de Sigstore, pour les tests.",
    ),
)
def _verify_signature_cmd(
    file: str, identity: str, issuer: str, bundle: str | None, staging: bool
) -> None:
    """Check that a file was signed by the expected identity.

    ---

    Vérifie qu'un fichier a été signé par l'identité attendue.
    """
    from ddi2sdmx.signing import verify_file

    try:
        verify_file(file, identity, issuer, bundle, staging)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    click.echo(f"{file}: signed by {identity}")


@main.command("mapping")
@click.argument("mapping_file", type=click.Path(dir_okay=False))
@click.option(
    "--physical",
    required=True,
    type=click.Path(dir_okay=False),
    metavar="FILE",
    help=_h(
        "The DDI file to try the rules on.", "Le fichier DDI où essayer les règles."
    ),
)
@click.option(
    "--physical-instance",
    default=None,
    metavar="WAVE",
    help=_h(
        "Only this wave (PhysicalInstance), by ID or label.",
        "Seulement cette vague (PhysicalInstance), par ID ou libellé.",
    ),
)
@click.option("--ncube", default=None, metavar="ID|NAME|LABEL", help=_NCUBE_HELP)
def _mapping_cmd(
    mapping_file: str,
    physical: str,
    physical_instance: str | None,
    ncube: str | None,
) -> None:
    """Check a mapping file and show what it makes of each variable.

    ---

    Vérifie un fichier de règles et montre ce qu'il fait de chaque variable.
    """
    from ddi2sdmx.mapping import compile_mapping, load_mapping

    try:
        rules = load_mapping(mapping_file)
        variables = _mapping_variables(physical, physical_instance, ncube)
        compiled = compile_mapping(rules, variables)
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    for line in compiled.explain(variables):
        click.echo(line)
    if ncube is not None and compiled.dimensions:
        click.echo(
            "With --ncube, the table gives the dimensions: convert leaves out "
            "the dimension rules and keeps the reuse rules.",
            err=True,
        )
    if compiled.unused:
        unused = ", ".join(map(str, compiled.unused))
        click.echo(f"Rules that match no variable: {unused}", err=True)
    for note in compiled.notes:
        click.echo(note, err=True)


def _mapping_variables(
    physical: str, physical_instance: str | None, ncube: str | None
) -> list[Variable]:
    """The variables 'mapping' tries the rules on: a wave's, or a table's."""
    from ddi2sdmx.frontends import read_document
    from ddi2sdmx.passes import select_ncube, select_wave

    if physical_instance is not None and ncube is not None:
        raise Ddi2SdmxError(
            "An nCube gives its own variables: leave out --physical-instance "
            "with --ncube."
        )
    name = Path(physical).name
    with _warnings_to_stderr():
        _, doc = read_document(Path(physical), None)
        if ncube is None:
            return select_wave(doc, physical_instance, name).variables
        table = select_ncube(doc, ncube, name)
    return [*table.dimensions, *([table.measure] if table.measure else [])]


@main.command("prove")
def _prove_cmd() -> None:
    """Prove with Z3 that the IDs and versions written fit the SDMX schema.

    ---

    Prouve avec Z3 que les IDs et versions écrits respectent le schéma SDMX.
    """
    from ddi2sdmx.proofs import prove_all

    try:
        results = prove_all()
    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)
    for r in results:
        verdict = (
            "proved" if r.proved else f"FAILS ({r.direction}: {r.counterexample!r})"
        )
        click.echo(f"{r.theorem.name:16} {r.theorem.xsd_type:20} {verdict}")
    if not all(r.proved for r in results):
        sys.exit(1)


#: The course's input files that ``demo --with-inputs`` writes: package, file.
_DEMO_INPUTS = (
    ("ddi2sdmx.examples.lfs", "LFS.xml"),
    ("ddi2sdmx.examples.lfs", "Ireland_LabourSurvey.xml"),
    ("ddi2sdmx.examples.series", "Survey_series.xml"),
)


@main.command("demo")
@click.option(
    "--with-inputs",
    is_flag=True,
    help=_h(
        "Also write the example DDI files (LFS.xml, Ireland_LabourSurvey.xml, "
        "Survey_series.xml), to convert them yourself.",
        "Écrit aussi les fichiers DDI d'exemple (LFS.xml, "
        "Ireland_LabourSurvey.xml, Survey_series.xml), pour les convertir "
        "vous-même.",
    ),
)
def _demo_cmd(with_inputs: bool) -> None:
    """Run the bundled Labour Force Survey example.

    Writes LFS_DSD.xml and LFS_provenance.ttl to the current
    directory. No flags needed. This command works immediately
    after 'pip install ddi2sdmx'.

    ---

    Exécute l'exemple du sondage sur la population active fourni.

    Écrit LFS_DSD.xml et LFS_provenance.ttl dans le répertoire courant.
    Aucun indicateur n'est nécessaire. Cette commande fonctionne
    immédiatement après 'pip install ddi2sdmx'.
    """
    from importlib.resources import files

    from ddi2sdmx import convert

    if with_inputs:
        for package, name in _DEMO_INPUTS:
            (Path.cwd() / name).write_bytes((files(package) / name).read_bytes())
            click.echo(f"Wrote {name}")

    try:
        lfs_pkg = files("ddi2sdmx.examples.lfs")
        lfs_xml = lfs_pkg / "LFS.xml"
        irl_xml = lfs_pkg / "Ireland_LabourSurvey.xml"

        # Write to temp files so convert() can read them from disk
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            lfs_path = tmp / "LFS.xml"
            irl_path = tmp / "Ireland_LabourSurvey.xml"
            lfs_path.write_bytes(lfs_xml.read_bytes())
            irl_path.write_bytes(irl_xml.read_bytes())

            result = convert(
                physical_path=lfs_path,
                questionnaire_path=irl_path,
                agency_id="IE_CSO",
                dsd_id="DSD_LFS_DEMO",
                output_sdmx=Path.cwd() / "LFS_DSD.xml",
                output_prov=Path.cwd() / "LFS_provenance.ttl",
                lang="en",
            )

    except Ddi2SdmxError as exc:
        click.echo(exc.message, err=True)
        sys.exit(1)

    click.echo("Demo complete!")
    click.echo("  SDMX DSD  : LFS_DSD.xml")
    click.echo("  Provenance: LFS_provenance.ttl")
    click.echo("")
    click.echo(str(result.stats))
