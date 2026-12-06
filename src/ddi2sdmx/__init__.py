"""ddi2sdmx — Convert DDI-L metadata files to SDMX Data Structure Definitions.

ddi2sdmx reads a DDI-L (Data Documentation Initiative — Lifecycle)
metadata file and turns it into an SDMX (Statistical Data and
Metadata eXchange) Data Structure Definition (DSD). It can also
record where every piece of metadata came from.

Most users only need one function: :func:`convert`.

---

ddi2sdmx — Convertit les fichiers de métadonnées DDI-L en définitions
de structure de données SDMX.

ddi2sdmx lit un fichier de métadonnées DDI-L et le transforme en
définition de structure de données SDMX. Il peut aussi enregistrer
l'origine de chaque élément de métadonnées.

La plupart des utilisateurs n'ont besoin que d'une fonction : :func:`convert`.
"""

from __future__ import annotations

import warnings
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ddi2sdmx._version import __version__
from ddi2sdmx.exceptions import Ddi2SdmxError
from ddi2sdmx.limits import InputLimits
from ddi2sdmx.search.index import MetadataIndex

if TYPE_CHECKING:
    from datetime import datetime

    from rdflib import Graph

    from ddi2sdmx.backends.structure import StructureMessage
    from ddi2sdmx.canonical import ContentIds
    from ddi2sdmx.frontends import InputFormat
    from ddi2sdmx.lineage import Lineage
    from ddi2sdmx.mapping import Compiled
    from ddi2sdmx.metadata import ReferenceMetadata
    from ddi2sdmx.model import (
        CodeList,
        DdiDocument,
        NCube,
        PhysicalInstance,
        QuestionItem,
        StudyText,
        Texts,
        Variable,
    )
    from ddi2sdmx.passes import CubeSelection, Selection
    from ddi2sdmx.transform.sdmx_builder import StructurePlan

__all__ = [
    "ConversionResult",
    "ConversionStats",
    "Ddi2SdmxError",
    "InputLimits",
    "MetadataIndex",
    "__version__",
    "convert",
]


@dataclass
class ConversionStats:
    """Numbers that summarise a completed DDI-L to SDMX conversion.

    All fields are set by :func:`convert` and available on the
    returned :class:`ConversionResult`.

    Attributes:
        n_variables: Variables read: those of the chosen wave, if one
            was chosen.
        n_codelists: Codelists written in the message. Reused ones are
            referred to, not written, so they are not counted.
        n_dimensions: SDMX dimensions written, including
            ``TIME_PERIOD`` when requested.
        n_attributes: SDMX attributes written.
        n_questions_linked: Variables that got question text added.
        n_merged: Variables folded into an identical one (same name,
            representation and codes), e.g. one per survey quarter.
        ddi_version: The version of the input standard, e.g. ``"3.3"``
            for DDI-L or ``"2.5"`` for DDI-Codebook.
        quarters: Distinct quarters found in variable labels, written
            ``"YYYY-Qn"``, e.g. ``"2023-Q1"``.
        input_format: ``"DDI-L"`` or ``"DDI-Codebook"``.
        key: The dimensions found from the data with ``key_from``, or
            empty.
        from_cache: The input was not read again: its document came from
            ``cache_dir``.
        n_metadata: Values written in the reference metadata report, or
            ``None`` if none was asked for.

    ---

    Chiffres résumant une conversion DDI-L vers SDMX terminée.

    Attributes:
        n_variables: Variables lues : celles de la vague choisie, s'il y
            en a une.
        n_codelists: Listes de codes écrites dans le message (les listes
            réutilisées sont référencées, pas comptées).
        n_dimensions: Dimensions SDMX écrites, y compris
            ``TIME_PERIOD`` si demandée.
        n_attributes: Attributs SDMX écrits.
        n_questions_linked: Variables auxquelles un texte de question
            a été ajouté.
        n_merged: Variables fusionnées avec une variable identique
            (même nom, représentation et codes).
        ddi_version: La version de la norme d'entrée, ex. ``"3.3"``
            (DDI-L) ou ``"2.5"`` (DDI-Codebook).
        quarters: Trimestres distincts trouvés dans les libellés, au
            format ``"YYYY-Qn"``, ex. ``"2023-Q1"``.
        input_format: ``"DDI-L"`` ou ``"DDI-Codebook"``.
        key: Les dimensions trouvées dans les données avec ``key_from``.
        n_metadata: Valeurs écrites dans le rapport de métadonnées de
            référence, ou ``None`` si aucun n'a été demandé.
    """

    n_variables: int = 0
    n_codelists: int = 0
    n_dimensions: int = 0
    n_attributes: int = 0
    n_questions_linked: int = 0
    n_merged: int = 0
    ddi_version: str = ""
    quarters: list[str] = field(default_factory=list)
    input_format: str = "DDI-L"
    key: tuple[str, ...] = ()
    from_cache: bool = False
    n_metadata: int | None = None

    def __str__(self) -> str:
        """Return a human-readable summary of the conversion stats.

        ---

        Retourne un résumé lisible des statistiques de conversion.
        """
        lines = [
            f"Input          : {self.input_format} {self.ddi_version}",
            f"Variables      : {self.n_variables}",
            f"Codelists      : {self.n_codelists}",
            f"Dimensions     : {self.n_dimensions}",
            f"Attributes     : {self.n_attributes}",
            f"Questions linked: {self.n_questions_linked}",
        ]
        if self.n_merged:
            lines.append(f"Merged variables: {self.n_merged}")
        if self.quarters:
            lines.append(f"Quarters       : {', '.join(self.quarters)}")
        if self.key:
            lines.append(f"Key from data  : {', '.join(self.key)}")
        if self.from_cache:
            lines.append("Read           : from the cache (input unchanged)")
        if self.n_metadata is not None:
            lines.append(f"Metadata values: {self.n_metadata}")
        return "\n".join(lines)


@dataclass
class ConversionResult:
    """The result of a :func:`convert` call.

    Attributes:
        sdmx_bytes: The SDMX structure message, UTF-8, in the chosen
            ``output_format`` (SDMX-ML 3.0 by default). Always present.
        prov_graph: The PROV-O RDF graph, or ``None`` if provenance
            was not requested.
        stats: A :class:`ConversionStats` summary of the conversion.
        structure: The message's content, independent of the format
            (:class:`~ddi2sdmx.backends.structure.StructureMessage`).
        inputs: Every file the conversion read: the DDI file, the
            questionnaire, the mapping rules, the ``reuse_from`` files
            and the ``key_from`` data, those given.
        settings: The conversion settings, with file names instead of
            paths, as the provenance records them.
        metadata: The reference metadata
            (:class:`~ddi2sdmx.metadata.ReferenceMetadata`), or ``None``
            if neither ``output_msd`` nor ``output_metadata`` was given.

    ---

    Le résultat d'un appel à :func:`convert`.

    Attributes:
        sdmx_bytes: Le message de structure SDMX, en UTF-8, dans le
            format ``output_format`` choisi (SDMX-ML 3.0 par défaut).
        prov_graph: Le graphe RDF PROV-O, ou ``None`` si la
            provenance n'a pas été demandée.
        stats: Un résumé :class:`ConversionStats` de la conversion.
        structure: Le contenu du message, indépendant du format.
        inputs: Chaque fichier lu par la conversion.
        settings: Les paramètres de la conversion, tels que la provenance
            les enregistre.
        metadata: Les métadonnées de référence, ou ``None`` si ni
            ``output_msd`` ni ``output_metadata`` n'a été donné.
    """

    sdmx_bytes: bytes
    prov_graph: Graph | None
    stats: ConversionStats
    structure: StructureMessage | None = None
    inputs: tuple[Path, ...] = ()
    settings: dict[str, Any] = field(default_factory=dict)
    metadata: ReferenceMetadata | None = None

    def lineage(self) -> Lineage:
        """The lineage of :attr:`sdmx_bytes`, from its inputs and settings.

        Its root is the ``ddi2sdmx:lineageRoot`` of the provenance file,
        and the root ``ddi2sdmx store record`` prints.

        Raises:
            Ddi2SdmxError: If the result carries no structure.

        ---

        La lignée de :attr:`sdmx_bytes` ; sa racine est celle du fichier
        de provenance et celle qu'affiche ``store record``.
        """
        if self.structure is None:
            raise Ddi2SdmxError("This result carries no structure to trace.")
        from ddi2sdmx.lineage import build_lineage

        return build_lineage(
            self.inputs,
            self.settings,
            self.structure,
            self.sdmx_bytes,
            str(self.settings.get("format", "sdmx-ml-3.0")),
        )

    def content_ids(self) -> ContentIds:
        """BLAKE3 content IDs of the message and its artefacts.

        See :func:`ddi2sdmx.canonical.content_ids`.

        Raises:
            Ddi2SdmxError: If the result carries no structure.
        """
        from ddi2sdmx.canonical import content_ids

        if self.structure is None:
            raise Ddi2SdmxError("This result carries no structure to identify.")
        return content_ids(self.structure)


def convert(
    physical_path: Path | str,
    questionnaire_path: Path | str | None = None,
    agency_id: str = "AGENCY",
    dsd_id: str | None = None,
    output_sdmx: Path | str | None = None,
    output_prov: Path | str | None = None,
    lang: str | Sequence[str] = "en",
    study_urn: str | None = None,
    validate: bool = False,
    dimensions: list[str] | None = None,
    time_dimension: bool = False,
    physical_instance: str | None = None,
    dataflow: bool = False,
    dataflow_id: str | None = None,
    artefact_version: str = "1.0.0",
    prepared: datetime | None = None,
    output_format: str = "sdmx-ml-3.0",
    sandbox: bool = False,
    limits: InputLimits | None = None,
    validate_input: bool = False,
    key_from: Path | str | None = None,
    reuse_codelists: Mapping[str, str] | None = None,
    reuse_concepts: Mapping[str, str] | None = None,
    reuse_from: Sequence[Path | str] = (),
    cache_dir: Path | str | None = None,
    canonical: bool = False,
    mapping: Path | str | None = None,
    ncube: str | None = None,
    output_msd: Path | str | None = None,
    output_metadata: Path | str | None = None,
    metadata: bool = False,
) -> ConversionResult:
    """Turn a DDI-L file into an SDMX Data Structure Definition.

    Reads the DDI-L PhysicalInstance file you give it, figures out
    which variables and codelists it contains, and writes an SDMX 3.0
    DSD (Data Structure Definition). You can also get a PROV-O
    provenance file that records where every piece of metadata came
    from.

    Args:
        physical_path: Path to the DDI-L XML file (FragmentInstance or
            DDIInstance, DDI-L 3.1, 3.2 or 3.3).
        questionnaire_path: Optional second file with QuestionItems.
            Adds question text to the SDMX concept descriptions.
        agency_id: Short code for the organisation that owns the data.
            Example: ``"IE_CSO"``, ``"CA_STATCAN"``. Left at
            ``"AGENCY"``, the agency the DDI file names is used, and
            ``"AGENCY"`` only when it names none.
        dsd_id: ID for the output DSD. Defaults to the wave's first
            title in the file (whatever ``lang`` is) when
            ``physical_instance`` is given, else the input file name in
            capitals, without its extension.
        output_sdmx: Where to write the SDMX XML file. Pass ``None``
            to skip writing a file and get bytes back only.
        output_prov: Where to write the PROV-O Turtle file. Pass
            ``None`` (default) to skip provenance entirely.
        lang: Language for labels, or several, e.g. ``["en", "fr"]``.
            The first is the primary language; the others are written
            wherever the DDI-L file has a translation. Defaults to
            ``"en"``.
        study_urn: Optional persistent identifier for the source
            study. Embedded as an annotation in the DSD.
        validate: If ``True``, check the output against the official
            SDMX-ML 3.0 schema and SDMX ID and reference rules. If
            ``sdmx1`` is installed (``pip install 'ddi2sdmx[validate]'``)
            it must also load the output.
        dimensions: DDI-L variable names to use as dimensions. Other
            variables become attributes. ``None`` or an empty list
            (default) makes every coded variable a dimension.
        time_dimension: Add a ``TIME_PERIOD`` time dimension. A temporal
            variable (DDI-L ``isTemporal``, DDI-Codebook ``temporal="Y"``)
            becomes one without it, unless ``dimensions`` names it.
        physical_instance: ID or label of one PhysicalInstance (survey
            wave) in a series file. Only that wave's variables are
            used. ``None`` (default) uses every variable in the file.
        ncube: ID, name or label of one aggregate table (DDI-Codebook
            ``nCube``). The DSD is that table's: its dimensions in rank
            order, ``OBS_VALUE`` named after its measure, and the
            measure's unit, aggregation method and scale as attributes
            (``UNIT_MEASURE``, ``AGGR_METH``, ``UNIT_MULT``). Not with
            ``physical_instance``, ``dimensions`` or ``key_from``.
        dataflow: Also write a Dataflow pointing at the DSD.
        dataflow_id: ID for the Dataflow. Defaults to ``"DF_{dsd_id}"``.
            Giving one implies ``dataflow``.
        artefact_version: Version of every SDMX artefact written.
        prepared: Time written in the SDMX header and the provenance.
            Defaults to ``SOURCE_DATE_EPOCH`` when set, else now (UTC).
            With the same input and the same time, the output is
            identical byte for byte.
        output_format: ``"sdmx-ml-3.0"`` (default), ``"sdmx-ml-2.1"``
            or ``"sdmx-json-2.0"``. ``validate`` checks against that
            format's official schema.
        sandbox: Parse the input files in a separate process capped in
            memory and CPU time, for files from untrusted sources (see
            :mod:`ddi2sdmx.sandbox`). POSIX only.
        limits: Input limits (size, objects, sandbox memory and CPU);
            defaults to :class:`~ddi2sdmx.limits.InputLimits`.
        validate_input: First check the input, and the questionnaire if
            any, against the official DDI schema of its version
            (:mod:`ddi2sdmx.input_validation`); an invalid file is an
            error.
        key_from: A CSV of the data (columns named like the variables).
            Unless ``dimensions`` is given, the smallest set of coded
            variables whose values identify every row becomes the
            dimensions (:mod:`ddi2sdmx.keys`). When the dimensions are
            given (or a mapping rule makes them), it is not used, and a
            warning says so.
        reuse_codelists: Local codelist ID to an existing codelist, e.g.
            ``{"CL_FREQ": "SDMX:CL_FREQ(1.0)"}``; it is referred to
            instead of written (:mod:`ddi2sdmx.reuse`).
        reuse_concepts: Component ID to an existing concept, e.g.
            ``{"FREQ": "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"}``.
        reuse_from: SDMX-ML files with more codelists and concepts to
            reuse, besides the bundled SDMX COG set.
        cache_dir: Keep each document read here, under the hash of its
            bytes and reading settings, and reuse it when the input has
            not changed (:mod:`ddi2sdmx.batch`).
        canonical: Write the output in canonical form: Canonical XML 2.0
            (no XML declaration, no whitespace between elements) or
            compact JSON with sorted keys (:mod:`ddi2sdmx.canonical`).
        mapping: A mapping file (:mod:`ddi2sdmx.mapping`): rules that
            choose the dimensions and the concepts and codelists to reuse.
            ``dimensions``, ``reuse_codelists`` and ``reuse_concepts`` given
            here win over it.
        output_msd: Where to write the metadata structure of the study
            documentation: an SDMX-ML 3.0 message with its concept
            scheme, metadata structure and Metadataflow
            (:mod:`ddi2sdmx.metadata`). The documentation is the
            ``docDscr`` and ``stdyDscr`` of a DDI-Codebook file, or the
            StudyUnit (or Group) of a DDI-L file and the objects it uses,
            read in a second pass of the file.
        output_metadata: Where to write that documentation as an SDMX-ML
            3.0 ``GenericMetadata`` report, whose target is the Dataflow,
            or the DSD if there is no Dataflow. Both are SDMX-ML 3.0
            whatever ``output_format`` is, and ``validate`` checks them
            against its schema too.
        metadata: Build the reference metadata even with no output file
            for it: ``ConversionResult.metadata`` then holds it.

    Returns:
        A :class:`ConversionResult` with ``sdmx_bytes``,
        ``prov_graph``, and ``stats``.

    Raises:
        Ddi2SdmxError: If the file is missing, not valid XML, uses an
            unsupported DDI-L version, names an unknown dimension or
            wave, or fails validation.

    Examples:
        >>> from ddi2sdmx import convert
        >>> result = convert("LFS.xml", agency_id="IE_CSO", output_sdmx="out.xml")
        >>> result.stats.n_variables, result.stats.n_dimensions
        (5, 4)

    ---

    Transforme un fichier DDI-L en définition de structure de données
    SDMX.

    Lit le fichier DDI-L PhysicalInstance que vous lui donnez, détermine
    les variables et listes de codes qu'il contient, et écrit une DSD
    SDMX 3.0. Vous pouvez aussi obtenir un fichier de provenance PROV-O
    qui enregistre l'origine de chaque élément de métadonnées.

    Args:
        physical_path: Chemin vers le fichier XML DDI-L (FragmentInstance
            ou DDIInstance, DDI-L 3.1, 3.2 ou 3.3).
        questionnaire_path: Second fichier optionnel avec des
            QuestionItems.
        agency_id: Code court pour l'organisation propriétaire des
            données.
        dsd_id: ID pour la DSD de sortie.
        output_sdmx: Chemin d'écriture du fichier XML SDMX.
        output_prov: Chemin d'écriture du fichier Turtle PROV-O.
        lang: Langue des libellés, ou plusieurs, ex. ``["en", "fr"]``. La
            première est la langue principale.
        study_urn: Identifiant persistant optionnel pour l'étude source.
        validate: Si ``True``, vérifie la sortie avec le schéma
            officiel SDMX-ML 3.0 et les règles SDMX d'IDs et de
            références (et avec ``sdmx1`` s'il est installé).
        dimensions: Noms des variables DDI-L à utiliser comme
            dimensions. ``None`` : chaque variable codée devient une
            dimension.
        time_dimension: Ajoute une dimension temporelle ``TIME_PERIOD``.
            Une variable temporelle en devient une sans lui, sauf si
            ``dimensions`` la nomme.
        physical_instance: ID ou libellé d'un PhysicalInstance (vague
            d'enquête) d'un fichier de série. Seules ses variables sont
            utilisées.
        ncube: ID, nom ou libellé d'un tableau agrégé (``nCube``
            DDI-Codebook). La DSD est celle de ce tableau : ses dimensions
            par rang, ``OBS_VALUE`` nommée d'après sa mesure, et l'unité,
            la méthode d'agrégation et l'échelle de la mesure comme
            attributs. Pas avec ``physical_instance``, ``dimensions`` ni
            ``key_from``.
        dataflow: Écrit aussi un Dataflow qui pointe vers la DSD.
        dataflow_id: ID du Dataflow. Par défaut ``"DF_{dsd_id}"``. En
            donner un implique ``dataflow``.
        artefact_version: Version de tous les artefacts SDMX écrits.
        prepared: Heure écrite dans l'en-tête SDMX et la provenance
            (``SOURCE_DATE_EPOCH`` si défini, sinon maintenant, en UTC).
            Même entrée et même heure : sortie identique octet pour octet.
        output_format: ``"sdmx-ml-3.0"`` (défaut), ``"sdmx-ml-2.1"`` ou
            ``"sdmx-json-2.0"``.
        sandbox: Analyse les fichiers d'entrée dans un processus séparé,
            limité en mémoire et en temps de calcul (POSIX seulement).
        limits: Limites d'entrée (taille, objets, mémoire et temps).
        validate_input: Vérifie d'abord l'entrée, et le questionnaire s'il
            y en a un, avec le schéma DDI officiel de leur version.
        key_from: Un CSV des données ; le plus petit ensemble de variables
            codées qui identifie chaque ligne devient les dimensions. Si
            les dimensions sont données, il n'est pas utilisé et un
            avertissement le dit.
        reuse_codelists: Listes de codes existantes à référencer au lieu
            d'écrire les siennes.
        reuse_concepts: Concepts existants à référencer.
        reuse_from: Fichiers SDMX-ML d'autres références réutilisables.
        cache_dir: Garde ici chaque document lu, sous l'empreinte de son
            contenu, et le réutilise si l'entrée n'a pas changé.
        canonical: Écrit la sortie sous forme canonique (XML canonique
            2.0, ou JSON compact à clés triées).
        mapping: Un fichier de règles qui choisit les dimensions et les
            concepts et listes de codes à réutiliser.
        output_msd: Chemin de la structure de métadonnées de la
            documentation d'étude, en SDMX-ML 3.0 : le ``docDscr`` et le
            ``stdyDscr`` d'un fichier DDI-Codebook, ou la StudyUnit (ou le
            Group) d'un fichier DDI-L et les objets qu'elle utilise.
        output_metadata: Chemin du rapport ``GenericMetadata`` SDMX-ML 3.0
            de cette documentation, qui vise le Dataflow, ou la DSD s'il
            n'y a pas de Dataflow.
        metadata: Construit les métadonnées de référence même sans fichier
            de sortie : ``ConversionResult.metadata`` les contient alors.

    Returns:
        Un :class:`ConversionResult` avec ``sdmx_bytes``,
        ``prov_graph`` et ``stats``.

    Raises:
        Ddi2SdmxError: Si le fichier est manquant, n'est pas du XML
            valide, utilise une version DDI-L non prise en charge, nomme
            une dimension ou une vague inconnue, ou échoue à la validation.
    """
    from ddi2sdmx.backends import get_backend, validate_output
    from ddi2sdmx.backends.structure import resolve_structure
    from ddi2sdmx.passes import enrich_variables, find_quarters
    from ddi2sdmx.reproducible import prepared_time

    langs = [lang] if isinstance(lang, str) else list(lang)
    langs = langs or ["en"]
    primary = langs[0]
    dataflow = dataflow or dataflow_id is not None  # as on the command line
    get_backend(output_format)  # fail on a bad format before any work

    phys = Path(physical_path)
    if not phys.exists():
        raise Ddi2SdmxError(f"File not found: {phys}")
    reference_outputs = (output_msd, output_metadata)
    _check_outputs(
        (output_sdmx, output_prov, *reference_outputs),
        (phys, questionnaire_path, mapping, key_from, *reuse_from),
    )

    # 1. Read: detect the standard, then read everything in one pass.
    in_force = limits or InputLimits()
    input_format, doc, from_cache = _read_input(
        phys, primary, in_force, sandbox, validate_input, cache_dir
    )

    # 2. Keep one wave, or all of them, or the variables of one table.
    selection, cube = _select(
        doc,
        phys.name,
        physical_instance,
        ncube,
        (dimensions, key_from),
    )
    pi, variables = selection.wave, selection.variables
    if dsd_id is None:
        dsd_id = _default_dsd_id(selection, cube, phys)

    # 3. Add concept and question text. Questions can also come from a
    # separate DDI-L questionnaire, which wins for the same question.
    questions = dict(doc.questions)
    asked: dict[str, QuestionItem] = {}
    if questionnaire_path is not None:
        asked = _read_questionnaire(
            Path(questionnaire_path),
            variables,
            primary,
            in_force,
            sandbox,
            validate_input,
        )
        questions.update(asked)
    questions_linked = enrich_variables(variables, doc.concepts, questions)

    # 4. Plan the structure. An empty list means "not chosen", like None.
    compiled, dimensions, key, plan = _plan(
        variables, doc.codelists, cube, mapping, dimensions, key_from, time_dimension
    )

    stats = ConversionStats(
        n_variables=len(variables),
        n_codelists=len(plan.codelists),
        n_dimensions=plan.n_dimensions,
        n_attributes=plan.n_attributes,
        n_questions_linked=questions_linked,
        n_merged=plan.n_merged,
        ddi_version=input_format.version,
        input_format=input_format.label,
        quarters=find_quarters(variables),
        key=key,
        from_cache=from_cache,
    )

    # Resolve agency: caller-supplied value takes precedence; fall back to
    # the agency declared in the PhysicalInstance when the default was kept.
    resolved_agency = agency_id if agency_id != "AGENCY" else (pi.agency or agency_id)

    # One time for the SDMX header and the provenance.
    when = prepared_time(prepared)

    dsd_name, dsd_names = _dsd_name(selection, cube, len(doc.physical_instances))

    # 5. Settle the message content once, then write it in the format asked.
    structure = resolve_structure(
        plan,
        agency_id=resolved_agency,
        dsd_id=dsd_id,
        dsd_name=dsd_name,
        dsd_names=dsd_names,
        lang=langs,
        study_urn=study_urn,
        dataflow=dataflow,
        dataflow_id=dataflow_id,
        artefact_version=artefact_version,
        prepared=when,
    )
    requested_codelists = dict(reuse_codelists or {})
    requested_concepts = dict(reuse_concepts or {})
    reuse_concepts, reuse_codelists = _reuse_targets(
        plan, compiled, requested_concepts, requested_codelists
    )
    if reuse_codelists or reuse_concepts:
        from ddi2sdmx.reuse import apply_reuse, load_references

        structure = apply_reuse(
            structure, load_references(reuse_from), reuse_codelists, reuse_concepts
        )
        stats.n_codelists = len(structure.codelists)
    sdmx_bytes = _render(structure, output_format, validate, canonical)

    # Write SDMX file if requested. It is written even if validation
    # fails below, so the problems can be inspected.
    if output_sdmx is not None:
        _write(Path(output_sdmx), sdmx_bytes)
    reference = _reference_metadata(
        doc,
        structure,
        langs,
        (metadata, *reference_outputs),
        _StudySource(phys, input_format, _wave_key(selection, doc), in_force, sandbox),
        stats,
    )

    if validate:
        validate_output(sdmx_bytes, output_format, structure.external())
        _validate_reference(reference)

    # 6. What the run read and how it ran, for the lineage and provenance.
    source_paths = [phys]
    if questionnaire_path is not None:
        source_paths.append(Path(questionnaire_path))
    settings: dict[str, Any] = {
        "physical": phys.name,
        "questionnaire": (
            Path(questionnaire_path).name if questionnaire_path else None
        ),
        "agency": resolved_agency,
        "dsd_id": dsd_id,
        "lang": langs,
        "dimensions": dimensions or None,
        "time_dimension": time_dimension,
        "physical_instance": physical_instance,
        "dataflow": dataflow,
        "dataflow_id": dataflow_id,
        "artefact_version": artefact_version,
        "study_urn": study_urn,
        "format": output_format,
        "canonical": canonical,
    }
    if ncube is not None:  # only when set, so other roots stay the same
        settings["ncube"] = ncube
    inputs = source_paths + _side_inputs(
        settings,
        mapping,
        reuse_from,
        key_from,
        requested_codelists,
        requested_concepts,
    )

    result = ConversionResult(
        sdmx_bytes=sdmx_bytes,
        prov_graph=None,
        stats=stats,
        structure=structure,
        inputs=tuple(inputs),
        settings=settings,
        metadata=reference,
    )
    if output_prov is not None:
        result.prov_graph = _write_provenance(
            Path(output_prov),
            source_paths,
            result,
            variables=variables,
            codelists=[cl.source for cl in plan.codelists if cl.ddi_kind == "CodeList"],
            agency_id=resolved_agency,
            generated=when,
            plan=plan,
            questionnaire_ids=asked.keys(),
        )
    return result


def _reuse_targets(
    plan: StructurePlan,
    compiled: Compiled | None,
    requested_concepts: dict[str, str],
    requested_codelists: dict[str, str],
) -> tuple[dict[str, str], dict[str, str]]:
    """The concepts and codelists to reuse, by component and codelist ID.

    What the caller asked for wins over the mapping rules, which win over
    the COG concepts and codelist of an aggregate table's attributes.
    """
    mapped_concepts, mapped_codelists = (
        compiled.reuse(plan.components) if compiled is not None else ({}, {})
    )
    concepts = {**plan.reuse_concepts, **mapped_concepts, **requested_concepts}
    codelists = {**plan.reuse_codelists, **mapped_codelists, **requested_codelists}
    return concepts, codelists


def _read_input(
    phys: Path,
    primary: str,
    in_force: InputLimits,
    sandbox: bool,
    validate_input: bool,
    cache_dir: Path | str | None,
) -> tuple[InputFormat, DdiDocument, bool]:
    """Read ``phys`` (checked first if asked): format, document, from cache."""
    from ddi2sdmx import sandbox as sandboxed
    from ddi2sdmx.frontends import read_document
    from ddi2sdmx.limits import applied

    if validate_input:
        _validate_input(phys, in_force, sandbox)
    try:
        if cache_dir is not None:
            from ddi2sdmx.batch import cached_read

            return cached_read(phys, primary, in_force, Path(cache_dir), sandbox)
        if sandbox:
            input_format, doc = sandboxed.read_document(phys, primary, in_force)
        else:
            with applied(in_force):
                input_format, doc = read_document(phys, primary)
    except Ddi2SdmxError:
        raise
    except Exception as exc:
        raise Ddi2SdmxError(
            f"Could not parse {phys} — is it a valid XML file?"
        ) from exc
    return input_format, doc, False


def _validate_input(path: Path, in_force: InputLimits, sandbox: bool) -> None:
    """Check ``path`` against its official DDI schema, in the sandbox if asked."""
    from ddi2sdmx import sandbox as sandboxed
    from ddi2sdmx.input_validation import validate_input as check_input
    from ddi2sdmx.limits import applied

    with applied(in_force):
        found = sandboxed.input_errors(path, in_force) if sandbox else None
        check_input(path, found)


def _read_questionnaire(
    q_path: Path,
    variables: list[Variable],
    primary: str,
    in_force: InputLimits,
    sandbox: bool,
    validate_input: bool,
) -> dict[str, QuestionItem]:
    """The questions of a separate DDI-L questionnaire the variables use."""
    from lxml import etree

    from ddi2sdmx import sandbox as sandboxed
    from ddi2sdmx.limits import applied, check_size
    from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
    from ddi2sdmx.parser.question import parse_questionnaire

    if not q_path.exists():
        raise Ddi2SdmxError(f"File not found: {q_path}")
    if validate_input:
        _validate_input(q_path, in_force, sandbox)
    needed = {v.question_ref for v in variables if v.question_ref}
    try:
        if sandbox:
            return sandboxed.read_questionnaire(q_path, needed, primary, in_force)
        with applied(in_force):
            check_size(q_path)
            q_ns = build_ns(detect_ddi_version(q_path))
            return parse_questionnaire(q_path, q_ns, needed, primary)
    except etree.XMLSyntaxError as exc:
        raise Ddi2SdmxError(
            f"Could not parse {q_path} — is it a valid XML file?"
        ) from exc


def _select(
    doc: DdiDocument,
    source: str,
    physical_instance: str | None,
    ncube: str | None,
    chosen_keys: tuple[list[str] | None, Path | str | None],
) -> tuple[Selection, CubeSelection | None]:
    """The wave or the aggregate table to convert, and its variables.

    For a table, the variables are its dimensions in rank order, then its
    measure. ``chosen_keys`` holds the ``dimensions`` and ``key_from``
    given, which a table does not take.
    """
    from ddi2sdmx.model import PhysicalInstance
    from ddi2sdmx.passes import Selection, note_ncubes, select_ncube, select_wave

    if ncube is None:
        selection = select_wave(doc, physical_instance, source)
        note_ncubes(doc, source)
        return selection, None
    dimensions, key_from = chosen_keys
    if physical_instance is not None or dimensions or key_from is not None:
        raise Ddi2SdmxError(
            "An nCube gives its own dimensions and variables: leave out "
            "--physical-instance, --dimension and --key-from with --ncube "
            "(physical_instance, dimensions and key_from with ncube)."
        )
    cube = select_ncube(doc, ncube, source)
    variables = [*cube.dimensions, *([cube.measure] if cube.measure else [])]
    wave = (
        doc.physical_instances[0]
        if doc.physical_instances
        else PhysicalInstance(id=cube.cube.id, label=cube.cube.label)
    )
    return Selection(wave, variables, chosen=True), cube


def _default_dsd_id(
    selection: Selection, cube: CubeSelection | None, phys: Path
) -> str:
    """The DSD ID when none is given: the table's, the wave's, or the file's."""
    from ddi2sdmx.transform.id_utils import ncname_id

    if cube is not None:
        return ncname_id(cube.cube.name or cube.cube.id)
    from ddi2sdmx.parser.text import first_text

    pi = selection.wave
    if not selection.chosen:
        return phys.stem.upper()
    # IDs must not change with --lang: use the first title in the file.
    return ncname_id(first_text(pi.labels) or pi.label or pi.id)


def _dsd_name(
    selection: Selection, cube: CubeSelection | None, n_waves: int
) -> tuple[str | None, Texts | None]:
    """The name of the DSD: its table's or its wave's, else none.

    Several merged waves have no one name, so the DSD is named after its ID.
    """
    if cube is not None:
        named: NCube | PhysicalInstance | None = cube.cube
    else:
        one_wave = selection.chosen or n_waves == 1
        named = selection.wave if one_wave and selection.wave.label else None
    if named is None:
        return None, None
    return (named.label if named.label != named.id else None), named.labels


def _plan(
    variables: list[Variable],
    codelists: list[CodeList],
    cube: CubeSelection | None,
    mapping: Path | str | None,
    dimensions: list[str] | None,
    key_from: Path | str | None,
    time_dimension: bool,
) -> tuple[Compiled | None, list[str] | None, tuple[str, ...], StructurePlan]:
    """Choose the dimensions and plan the structure.

    An aggregate table fixes its dimensions: a mapping file then only
    chooses what to reuse.
    """
    from ddi2sdmx.transform.sdmx_builder import plan_structure

    if cube is None:
        compiled, dimensions, key = _choose_dimensions(
            variables, mapping, dimensions, key_from
        )
        plan = plan_structure(variables, codelists, dimensions or None, time_dimension)
        return compiled, dimensions, key, plan
    from ddi2sdmx.transform.cube import plan_cube

    compiled, ruled, _ = _choose_dimensions(variables, mapping, None, None)
    if ruled:
        warnings.warn(
            f"nCube {cube.cube.id} gives the dimensions; the mapping's "
            "dimension rules are left out.",
            stacklevel=3,
        )
    plan = plan_cube(cube.cube, cube.dimensions, cube.measure, codelists)
    plan.time_dimension = plan.time_dimension or time_dimension
    return compiled, None, (), plan


def _choose_dimensions(
    variables: list[Variable],
    mapping: Path | str | None,
    dimensions: list[str] | None,
    key_from: Path | str | None,
) -> tuple[Compiled | None, list[str] | None, tuple[str, ...]]:
    """Apply a mapping file and ``--key-from``; dimensions given win."""
    compiled = None
    if mapping is not None:
        from ddi2sdmx.mapping import compile_mapping, load_mapping

        compiled = compile_mapping(load_mapping(mapping), variables)
        if compiled.unused:
            numbers = ", ".join(map(str, compiled.unused))
            warnings.warn(
                f"Mapping rules that match no variable: {numbers}.", stacklevel=3
            )
        for note in compiled.notes:
            warnings.warn(note, stacklevel=3)
        if not dimensions and compiled.dimensions:
            dimensions = compiled.dimensions
    key: tuple[str, ...] = ()
    if key_from is not None and dimensions:
        warnings.warn(
            f"--key-from {key_from} is not used: the dimensions are given "
            "(--dimension, dimensions or a mapping rule).",
            stacklevel=3,
        )
    elif key_from is not None:
        key = _key_from_data(Path(key_from), variables)
        dimensions = list(key)
    return compiled, dimensions, key


def _render(
    structure: StructureMessage, output_format: str, validate: bool, canonical: bool
) -> bytes:
    """``structure`` in ``output_format``; rules checked first when validating."""
    from ddi2sdmx.backends import get_backend

    if validate:
        from ddi2sdmx.rules import rule_errors

        rule_errors(structure)
    sdmx_bytes = get_backend(output_format).render(structure)
    if canonical:
        from ddi2sdmx.canonical import canonical as canonical_form

        sdmx_bytes = canonical_form(sdmx_bytes, output_format)
    return sdmx_bytes


def _check_outputs(
    outputs: Sequence[Path | str | None], inputs: Sequence[Path | str | None]
) -> None:
    """Refuse, before any work, an output that cannot or must not be written.

    Raises:
        Ddi2SdmxError: If an output's folder does not exist, an output
            is one of the inputs (writing it would replace the input), or
            two outputs are the same file.
    """
    read = [Path(p).resolve() for p in inputs if p is not None]
    written: set[Path] = set()
    for out in outputs:
        if out is None:
            continue
        target = Path(out)
        if target.resolve() in written:
            raise Ddi2SdmxError(
                f"Refused to write {target} twice: give each output its own file name."
            )
        written.add(target.resolve())
        folder = target.resolve().parent
        if not folder.is_dir():
            raise Ddi2SdmxError(
                f"Cannot write {target}: the folder {folder} does not exist."
            )
        if target.resolve() in read:
            raise Ddi2SdmxError(
                f"Refused to write {target}: it is also an input, and writing "
                "it would replace that file. Choose another output name."
            )


@dataclass(frozen=True, slots=True)
class _StudySource:
    """Where the study documentation is read from, and how."""

    path: Path
    input_format: InputFormat
    wave: tuple[str, str] | None
    limits: InputLimits
    sandbox: bool


def _wave_key(selection: Selection, doc: DdiDocument) -> tuple[str, str] | None:
    """The ``(agency, id)`` of the wave converted, if there is one wave."""
    if selection.chosen or len(doc.physical_instances) == 1:
        return selection.wave.agency, selection.wave.id
    return None


def _reference_metadata(
    doc: DdiDocument,
    structure: StructureMessage,
    langs: Sequence[str],
    wanted: tuple[bool, Path | str | None, Path | str | None],
    src: _StudySource,
    stats: ConversionStats,
) -> ReferenceMetadata | None:
    """Build the reference metadata if asked, and write the files given."""
    asked, *outputs = wanted
    if not asked and all(out is None for out in outputs):
        return None
    from ddi2sdmx.metadata import build_reference_metadata

    texts, source = _study_texts(doc, src)
    reference = build_reference_metadata(doc, structure, langs, texts, source)
    stats.n_metadata = reference.n_values
    for out, data in zip(outputs, (reference.structure, reference.report), strict=True):
        if out is not None:
            _write(Path(out), data)
    return reference


def _study_texts(doc: DdiDocument, src: _StudySource) -> tuple[list[StudyText], str]:
    """The study documentation and what it documents.

    DDI-Codebook gives it with the rest of the file; DDI-L in a second
    pass of the file, whose notes become warnings.
    """
    if src.input_format.frontend == "ddi-codebook":
        return doc.study, "codeBook"
    from ddi2sdmx import sandbox as sandboxed
    from ddi2sdmx.frontends.lifecycle_study import read_lifecycle_study
    from ddi2sdmx.limits import applied, check_size

    version = src.input_format.version
    if src.sandbox:
        found = sandboxed.read_study(src.path, version, src.wave, src.limits)
    else:
        with applied(src.limits):
            check_size(src.path)
            found = read_lifecycle_study(src.path, version, src.wave)
    for note in found.notes:
        warnings.warn(note, UserWarning, stacklevel=4)
    return found.texts, found.source


def _validate_reference(metadata: ReferenceMetadata | None) -> None:
    """Check the reference metadata messages against the SDMX-ML 3.0 schema."""
    if metadata is None:
        return
    from ddi2sdmx.transform.validate import parse_message, report, schema_errors

    for what, data in (
        ("metadata structure", metadata.structure),
        ("metadata report", metadata.report),
    ):
        report(
            schema_errors(parse_message(data)),
            f"SDMX validation of the {what} failed",
        )


def _write(path: Path, data: bytes) -> None:
    """Write an output file; a disk or permission problem is a clear error."""
    try:
        path.write_bytes(data)
    except OSError as exc:
        raise Ddi2SdmxError(f"Could not write {path}: {exc.strerror or exc}") from exc


def _side_inputs(
    settings: dict[str, Any],
    mapping: Path | str | None,
    reuse_from: Sequence[Path | str],
    key_from: Path | str | None,
    reuse_codelists: Mapping[str, str],
    reuse_concepts: Mapping[str, str],
) -> list[Path]:
    """The rules, reuse and data files read, added to ``settings`` too.

    Each is recorded only when used, so a run without them keeps the
    lineage root it always had.
    """
    inputs: list[Path] = []
    if mapping is not None:
        inputs.append(Path(mapping))
        settings["mapping"] = Path(mapping).name
    if reuse_from:
        reused = [Path(p) for p in reuse_from]
        inputs.extend(reused)
        settings["reuse_from"] = [p.name for p in reused]
    if key_from is not None:
        inputs.append(Path(key_from))
        settings["key_from"] = Path(key_from).name
    if reuse_codelists:
        settings["reuse_codelists"] = dict(sorted(reuse_codelists.items()))
    if reuse_concepts:
        settings["reuse_concepts"] = dict(sorted(reuse_concepts.items()))
    return inputs


def _write_provenance(
    path: Path,
    source_paths: list[Path],
    result: ConversionResult,
    *,
    variables: list[Variable],
    codelists: list[CodeList],
    agency_id: str,
    generated: datetime,
    plan: StructurePlan,
    questionnaire_ids: Collection[str],
) -> Graph:
    """Build the PROV-O graph with its lineage root and write it to ``path``."""
    from ddi2sdmx.provenance.prov_builder import (
        build_provenance,
        record_lineage,
        serialize,
    )

    graph = build_provenance(
        variables=variables,
        codelists=codelists,
        agency_id=agency_id,
        source_paths=source_paths,
        generated=generated,
        plan=plan,
        structure=result.structure,
        settings=result.settings,
        questionnaire_ids=questionnaire_ids,
    )
    record_lineage(graph, result.lineage())
    _write(path, serialize(graph, path).encode("utf-8"))
    return graph


def _key_from_data(path: Path, variables: list[Variable]) -> tuple[str, ...]:
    """The smallest set of coded variables that identifies each data row."""
    from ddi2sdmx.keys import choose_key, minimal_keys, read_columns

    names = [v.name for v in variables]
    columns, rows = read_columns(path, wanted=names)
    if not columns:
        raise Ddi2SdmxError(
            f"No column of {path.name} is named like a variable of this DDI file."
        )
    search = minimal_keys(columns, rows)
    coded = [v.name for v in variables if v.codelist_ref and v.name in columns]
    key = choose_key(search, coded)
    if key is None:
        raise Ddi2SdmxError(
            f"No set of up to 4 coded variables identifies every row of "
            f"{path.name}; choose the dimensions yourself (--dimension)."
        )
    return tuple(sorted(key, key=names.index))  # in the DDI file's order
