"""Write a study's documentation as SDMX reference metadata.

A DDI-Codebook file documents its study in ``docDscr`` (the documentation
itself) and ``stdyDscr`` (the study: its citation, scope, methods and
access conditions). Section 4.3 of the UNECE report on DDI and SDMX
interoperability (2026) carries this documentation into SDMX as reference
metadata. :func:`build_reference_metadata` does it with a metadata
structure of ddi2sdmx's own, written from the DDI-Codebook 2.5 schema, and
gives two SDMX-ML 3.0 messages:

- **the structure**: the concept scheme ``CS_DDI_C_MSD``, the metadata
  structure ``DDI_C_MSD`` and a metadataflow ``MDF_<id>`` whose target is
  the Dataflow, or the DSD when there is no Dataflow;
- **the report**: a ``GenericMetadata`` message holding one metadata set
  for that target, with the study's texts.

The metadata structure (:data:`FIELDS`) has two levels: five
presentational groups (the documentation's citation, and the study's
citation, scope, methods and access), which hold attributes and never a
value, and the attributes under them. Each attribute is optional
(``minOccurs="0"``), repeatable (``maxOccurs="unbounded"``) when DDI lets
its element repeat, and multilingual. Attribute IDs are the DDI element
names in capitals. The metadata structure and its concept scheme have a
version of their own, :data:`MSD_VERSION`; the metadataflow and the
metadata set take the DSD's.

In the report, each DDI element gives one occurrence of its attribute.
Elements of the same name that follow one another in different languages
(``abstract xml:lang="en"`` then ``abstract xml:lang="fr"``) are taken as
translations, and give one occurrence in both languages. Attributes with
no value are left out. DDI texts that the structure has no attribute for
are listed in :attr:`ReferenceMetadata.unmapped`, not silently lost.

A DDI-L study is written with the same structure: the crosswalk of
:mod:`ddi2sdmx.frontends.lifecycle_study` gives its texts DDI-Codebook
paths, and :func:`build_reference_metadata` takes them as ``texts``.

:func:`conformance_errors` checks a report against its structure, by the
rules of section 4.3.5 of the report: every attribute exists in the
structure, under its parent there, within its ``maxOccurs``, and no
presentational attribute carries a value.

---

Écrit la documentation d'une étude DDI-Codebook ou DDI-L en métadonnées
de référence SDMX : une structure de métadonnées propre à ddi2sdmx et un
rapport de métadonnées, tous deux en SDMX-ML 3.0.
"""

from __future__ import annotations

import warnings
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from lxml import etree

from ddi2sdmx.backends.structure import Localised, Ref, localise
from ddi2sdmx.constants import SDMX_NS, SDMX_SCHEMA_LOCATION
from ddi2sdmx.exceptions import Ddi2SdmxError

if TYPE_CHECKING:
    from ddi2sdmx.backends.structure import StructureMessage
    from ddi2sdmx.model import DdiDocument, StudyText, Texts

__all__ = [
    "FIELDS",
    "MSD_ID",
    "MSD_LANGUAGES",
    "MSD_NAMES",
    "MSD_VERSION",
    "SCHEME_ID",
    "SCHEME_NAMES",
    "STUDY_PATHS",
    "MetadataField",
    "ReferenceMetadata",
    "attribute_ids",
    "build_reference_metadata",
    "conformance_errors",
    "flow_names",
    "flow_ref",
    "msd_urn",
    "set_id",
    "target_urn",
]

#: ID of the metadata structure.
MSD_ID = "DDI_C_MSD"
#: ID of the concept scheme of its attributes.
SCHEME_ID = "CS_DDI_C_MSD"
#: The version of :data:`MSD_ID` and :data:`SCHEME_ID`. They do not follow
#: the DSD's version: they change only when :data:`FIELDS` does, so every
#: conversion refers to the same metadata structure. The metadataflow and
#: the metadata set take the DSD's version.
MSD_VERSION = "1.0.0"

#: The languages of :data:`MSD_ID` and :data:`SCHEME_ID`, whatever the
#: conversion's: their names are part of their fixed version, so a
#: conversion in French refers to the same structure as one in English.
MSD_LANGUAGES: tuple[str, ...] = ("en", "fr")

#: The names of the metadata structure, in English and French.
MSD_NAMES: dict[str, str] = {
    "en": "DDI-Codebook study documentation",
    "fr": "Documentation d'étude DDI-Codebook",
}

#: The names of its concept scheme, in English and French.
SCHEME_NAMES: dict[str, str] = {
    "en": "Concepts of DDI-Codebook study documentation",
    "fr": "Concepts de la documentation d'étude DDI-Codebook",
}

_MES = SDMX_NS["mes"]
_STR = SDMX_NS["str"]
_COM = SDMX_NS["com"]
_XSI = SDMX_NS["xsi"]
_MD = "http://www.sdmx.org/resources/sdmxml/schemas/v3_0/metadata/generic"
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_STRUCTURE_NS = {"mes": _MES, "str": _STR, "com": _COM, "xsi": _XSI}
_REPORT_NS = {"mes": _MES, "md": _MD, "com": _COM, "xsi": _XSI}


@dataclass(frozen=True, slots=True)
class MetadataField:
    """One attribute of the metadata structure, and the DDI element it takes.

    Attributes:
        id: The attribute's ID, also its concept's.
        path: The DDI element's path from ``codeBook``, by local names.
        names: The concept's name, in English and French.
        repeatable: Whether DDI lets the element repeat
            (``maxOccurs="unbounded"``).
        children: The attributes it holds. An attribute with children is
            presentational: it groups them and takes no value.

    ---

    Un attribut de la structure de métadonnées et l'élément DDI qu'il prend.
    """

    id: str
    path: str
    names: Texts
    repeatable: bool = False
    children: tuple[MetadataField, ...] = ()

    @property
    def presentational(self) -> bool:
        """Whether it only groups other attributes."""
        return bool(self.children)

    @property
    def descriptions(self) -> dict[str, str]:
        """Its concept's description, which names the DDI element it takes."""
        return {
            "en": f"DDI-Codebook: {self.path}",
            "fr": f"DDI-Codebook : {self.path}",
        }

    def walk(self) -> Iterator[MetadataField]:
        """This attribute, then every attribute under it, in order."""
        yield self
        for child in self.children:
            yield from child.walk()


def _text(fid: str, path: str, en: str, fr: str, many: bool = False) -> MetadataField:
    return MetadataField(fid, path, {"en": en, "fr": fr}, repeatable=many)


def _group(
    fid: str, path: str, en: str, fr: str, *kids: MetadataField
) -> MetadataField:
    return MetadataField(fid, path, {"en": en, "fr": fr}, children=kids)


def _nest(item: MetadataField, prefix: str = "") -> MetadataField:
    """``item`` with its full path from ``codeBook``, and its children's."""
    path = f"{prefix}/{item.path}" if prefix else item.path
    kids = tuple(_nest(child, path) for child in item.children)
    return MetadataField(item.id, path, item.names, item.repeatable, kids)


#: The metadata structure: five presentational groups, the citation of the
#: documentation (``docDscr``) and four parts of the study (``stdyDscr``),
#: with the attributes under them. Two levels, as the .Stat Suite shows
#: them; the paths are DDI-Codebook's. Repeatability follows the
#: DDI-Codebook 2.5 schema.
FIELDS: tuple[MetadataField, ...] = tuple(
    _nest(group, root)
    for root, groups in (
        (
            "docDscr",
            (
                _group(
                    "DOC_CITATION",
                    "citation",
                    "Citation of the documentation",
                    "Citation de la documentation",
                    _text(
                        "DOC_TITL",
                        "titlStmt/titl",
                        "Title of the documentation",
                        "Titre de la documentation",
                    ),
                    _text(
                        "DOC_IDNO",
                        "titlStmt/IDNo",
                        "Identifier of the documentation",
                        "Identifiant de la documentation",
                        True,
                    ),
                    _text(
                        "DOC_AUTH_ENTY",
                        "rspStmt/AuthEnty",
                        "Author of the documentation",
                        "Auteur de la documentation",
                        True,
                    ),
                    _text(
                        "DOC_PRODUCER",
                        "prodStmt/producer",
                        "Producer of the documentation",
                        "Producteur de la documentation",
                        True,
                    ),
                    _text(
                        "DOC_PROD_DATE",
                        "prodStmt/prodDate",
                        "Date the documentation was produced",
                        "Date de production de la documentation",
                        True,
                    ),
                    _text(
                        "DOC_VERSION",
                        "verStmt/version",
                        "Version of the documentation",
                        "Version de la documentation",
                        True,
                    ),
                ),
            ),
        ),
        (
            "stdyDscr",
            (
                _group(
                    "CITATION",
                    "citation",
                    "Citation of the study",
                    "Citation de l'étude",
                    _text("TITL", "titlStmt/titl", "Title", "Titre"),
                    _text(
                        "SUB_TITL", "titlStmt/subTitl", "Subtitle", "Sous-titre", True
                    ),
                    _text(
                        "ALT_TITL",
                        "titlStmt/altTitl",
                        "Alternative title",
                        "Autre titre",
                        True,
                    ),
                    _text(
                        "PAR_TITL",
                        "titlStmt/parTitl",
                        "Parallel title",
                        "Titre parallèle",
                        True,
                    ),
                    _text("IDNO", "titlStmt/IDNo", "Identifier", "Identifiant", True),
                    _text("AUTH_ENTY", "rspStmt/AuthEnty", "Author", "Auteur", True),
                    _text(
                        "OTH_ID",
                        "rspStmt/othId",
                        "Other contributor",
                        "Autre contributeur",
                        True,
                    ),
                    _text(
                        "PRODUCER", "prodStmt/producer", "Producer", "Producteur", True
                    ),
                    _text(
                        "COPYRIGHT",
                        "prodStmt/copyright",
                        "Copyright",
                        "Droit d'auteur",
                        True,
                    ),
                    _text(
                        "PROD_DATE",
                        "prodStmt/prodDate",
                        "Date of production",
                        "Date de production",
                        True,
                    ),
                    _text(
                        "PROD_PLAC",
                        "prodStmt/prodPlac",
                        "Place of production",
                        "Lieu de production",
                        True,
                    ),
                    _text(
                        "FUND_AG",
                        "prodStmt/fundAg",
                        "Funding agency",
                        "Organisme de financement",
                        True,
                    ),
                    _text(
                        "GRANT_NO",
                        "prodStmt/grantNo",
                        "Grant number",
                        "Numéro de subvention",
                        True,
                    ),
                    _text(
                        "DISTRBTR",
                        "distStmt/distrbtr",
                        "Distributor",
                        "Distributeur",
                        True,
                    ),
                    _text(
                        "CONTACT",
                        "distStmt/contact",
                        "Contact",
                        "Personne-ressource",
                        True,
                    ),
                    _text(
                        "DIST_DATE",
                        "distStmt/distDate",
                        "Date of distribution",
                        "Date de diffusion",
                        True,
                    ),
                    _text("SER_NAME", "serStmt/serName", "Series", "Série", True),
                    _text(
                        "SER_INFO",
                        "serStmt/serInfo",
                        "About the series",
                        "Description de la série",
                        True,
                    ),
                    _text("VERSION", "verStmt/version", "Version", "Version", True),
                    _text(
                        "BIBL_CIT",
                        "biblCit",
                        "Bibliographic citation",
                        "Citation bibliographique",
                        True,
                    ),
                ),
                _group(
                    "STDY_INFO",
                    "stdyInfo",
                    "Scope of the study",
                    "Portée de l'étude",
                    _text("KEYWORD", "subject/keyword", "Keyword", "Mot-clé", True),
                    _text("TOPC_CLAS", "subject/topcClas", "Topic", "Sujet", True),
                    _text("ABSTRACT", "abstract", "Abstract", "Résumé", True),
                    _text(
                        "TIME_PRD",
                        "sumDscr/timePrd",
                        "Time period covered",
                        "Période couverte",
                        True,
                    ),
                    _text(
                        "COLL_DATE",
                        "sumDscr/collDate",
                        "Dates of collection",
                        "Dates de collecte",
                        True,
                    ),
                    _text("NATION", "sumDscr/nation", "Country", "Pays", True),
                    _text(
                        "GEOG_COVER",
                        "sumDscr/geogCover",
                        "Geographic coverage",
                        "Couverture géographique",
                        True,
                    ),
                    _text(
                        "GEOG_UNIT",
                        "sumDscr/geogUnit",
                        "Geographic unit",
                        "Unité géographique",
                        True,
                    ),
                    _text(
                        "ANLY_UNIT",
                        "sumDscr/anlyUnit",
                        "Unit of analysis",
                        "Unité d'analyse",
                        True,
                    ),
                    _text("UNIVERSE", "sumDscr/universe", "Universe", "Univers", True),
                    _text(
                        "DATA_KIND",
                        "sumDscr/dataKind",
                        "Kind of data",
                        "Type de données",
                        True,
                    ),
                ),
                _group(
                    "METHOD",
                    "method",
                    "Methodology",
                    "Méthodologie",
                    _text(
                        "TIME_METH",
                        "dataColl/timeMeth",
                        "Time dimension of the design",
                        "Dimension temporelle du plan",
                        True,
                    ),
                    _text(
                        "DATA_COLLECTOR",
                        "dataColl/dataCollector",
                        "Data collector",
                        "Collecteur des données",
                        True,
                    ),
                    _text(
                        "FREQUENC",
                        "dataColl/frequenc",
                        "Frequency of collection",
                        "Fréquence de collecte",
                        True,
                    ),
                    _text(
                        "SAMP_PROC",
                        "dataColl/sampProc",
                        "Sampling procedure",
                        "Méthode d'échantillonnage",
                        True,
                    ),
                    _text(
                        "DEVIAT",
                        "dataColl/deviat",
                        "Deviations from the sample design",
                        "Écarts au plan d'échantillonnage",
                        True,
                    ),
                    _text(
                        "COLL_MODE",
                        "dataColl/collMode",
                        "Mode of collection",
                        "Mode de collecte",
                        True,
                    ),
                    _text(
                        "RES_INSTRU",
                        "dataColl/resInstru",
                        "Research instrument",
                        "Instrument de recherche",
                        True,
                    ),
                    _text(
                        "COLL_SITU",
                        "dataColl/collSitu",
                        "Conditions of collection",
                        "Conditions de la collecte",
                        True,
                    ),
                    _text(
                        "ACT_MIN",
                        "dataColl/actMin",
                        "Actions to minimise losses",
                        "Mesures contre les pertes",
                        True,
                    ),
                    _text(
                        "WEIGHT", "dataColl/weight", "Weighting", "Pondération", True
                    ),
                    _text(
                        "CLEAN_OPS",
                        "dataColl/cleanOps",
                        "Cleaning operations",
                        "Opérations de nettoyage",
                        True,
                    ),
                    _text(
                        "RESP_RATE",
                        "anlyInfo/respRate",
                        "Response rate",
                        "Taux de réponse",
                        True,
                    ),
                    _text(
                        "EST_SMP_ERR",
                        "anlyInfo/EstSmpErr",
                        "Estimates of sampling error",
                        "Estimation de l'erreur d'échantillonnage",
                        True,
                    ),
                    _text(
                        "DATA_APPR",
                        "anlyInfo/dataAppr",
                        "Other appraisal of the data",
                        "Autre évaluation des données",
                        True,
                    ),
                ),
                _group(
                    "DATA_ACCS",
                    "dataAccs",
                    "Access to the data",
                    "Accès aux données",
                    _text(
                        "ACCS_PLAC",
                        "setAvail/accsPlac",
                        "Where the data are held",
                        "Lieu de conservation des données",
                        True,
                    ),
                    _text(
                        "AVL_STATUS",
                        "setAvail/avlStatus",
                        "Availability",
                        "Disponibilité",
                        True,
                    ),
                    _text(
                        "CONF_DEC",
                        "useStmt/confDec",
                        "Confidentiality",
                        "Confidentialité",
                        True,
                    ),
                    _text(
                        "SPEC_PERM",
                        "useStmt/specPerm",
                        "Special permissions",
                        "Autorisations spéciales",
                        True,
                    ),
                    _text(
                        "RESTRCTN",
                        "useStmt/restrctn",
                        "Restrictions",
                        "Restrictions",
                        True,
                    ),
                    _text(
                        "CIT_REQ",
                        "useStmt/citReq",
                        "How to cite the data",
                        "Comment citer les données",
                        True,
                    ),
                    _text(
                        "CONDITIONS",
                        "useStmt/conditions",
                        "Conditions of use",
                        "Conditions d'utilisation",
                        True,
                    ),
                    _text(
                        "DISCLAIMER",
                        "useStmt/disclaimer",
                        "Disclaimer",
                        "Avis de non-responsabilité",
                        True,
                    ),
                ),
            ),
        ),
    )
    for group in groups
)

#: The paths of the DDI elements that give a value, one attribute each.
STUDY_PATHS: frozenset[str] = frozenset(
    f.path for root in FIELDS for f in root.walk() if not f.presentational
)


@dataclass(slots=True)
class ReferenceMetadata:
    """The reference metadata written for one conversion.

    Attributes:
        structure: The SDMX-ML 3.0 structure message: concept scheme,
            metadata structure and metadataflow.
        report: The SDMX-ML 3.0 ``GenericMetadata`` message.
        n_values: Attribute occurrences with a value in the report.
        unmapped: The DDI paths whose text the structure has no attribute
            for, in file order; a path is marked ``(after the first)``
            when only its later occurrences were left out.
        source: What the report documents: ``"codeBook"``, or the DDI-L
            object, e.g. ``"StudyUnit IE_CSO:su-2025"``; ``""`` if
            unknown.
        values: The texts reported, by DDI-Codebook path: one dictionary
            of texts by language per occurrence. Other formats of the
            report are written from them.
        langs: The languages asked for, the first being the main one.
        names: The metadata set's name by language: the study's title.

    ---

    Les métadonnées de référence écrites pour une conversion.
    """

    structure: bytes
    report: bytes
    n_values: int = 0
    unmapped: tuple[str, ...] = field(default_factory=tuple)
    source: str = ""
    values: dict[str, list[Texts]] = field(default_factory=dict)
    langs: tuple[str, ...] = ()
    names: Localised = ()


def msd_urn(agency: str) -> str:
    """The URN of ddi2sdmx's metadata structure, as ``agency`` holds it.

    Examples:
        >>> from ddi2sdmx.metadata import msd_urn
        >>> msd_urn("IE_CSO").split("=")[1]
        'IE_CSO:DDI_C_MSD(1.0.0)'
    """
    return Ref(agency, MSD_ID, MSD_VERSION).urn("MetadataStructure")


def target_urn(msg: StructureMessage) -> str:
    """What the metadata is about: the Dataflow, else the DSD."""
    if msg.dataflow_id:
        return Ref(msg.agency, msg.dataflow_id, msg.version).urn("Dataflow")
    return msg.dsd_urn()


def flow_ref(msg: StructureMessage) -> Ref:
    """The metadataflow of ``msg``: ``MDF_<id>``, at the DSD's version.

    ``<id>`` is the Dataflow's ID, else the DSD's.

    Examples:
        >>> from types import SimpleNamespace
        >>> msg = SimpleNamespace(
        ...     agency="IE_CSO", dataflow_id="LFS", dsd_id="DSD_LFS", version="1.0.0"
        ... )
        >>> flow_ref(msg).urn("Metadataflow").split("=")[1]
        'IE_CSO:MDF_LFS(1.0.0)'
    """
    return Ref(msg.agency, f"MDF_{msg.dataflow_id or msg.dsd_id}", msg.version)


def flow_names(msg: StructureMessage) -> dict[str, str]:
    """The metadataflow's names, in English and French."""
    target = msg.dataflow_id or msg.dsd_id
    return {
        "en": f"Study documentation for {target}",
        "fr": f"Documentation d'étude pour {target}",
    }


def set_id(msg: StructureMessage) -> str:
    """The ID of the metadata set: ``MDS_<id>``, as :func:`flow_ref`."""
    return f"MDS_{msg.dataflow_id or msg.dsd_id}"


def attribute_ids() -> dict[str, str]:
    """The dotted ID of each attribute with a value, by DDI-Codebook path.

    A dotted ID names an attribute with its parents, as the .Stat Suite
    writes it: ``CITATION.TITL``.

    Examples:
        >>> attribute_ids()["stdyDscr/citation/titlStmt/titl"]
        'CITATION.TITL'
    """
    found: dict[str, str] = {}

    def visit(item: MetadataField, prefix: str) -> None:
        dotted = f"{prefix}{item.id}"
        if not item.presentational:
            found[item.path] = dotted
        for child in item.children:
            visit(child, f"{dotted}.")

    for root in FIELDS:
        visit(root, "")
    return found


def build_reference_metadata(
    doc: DdiDocument,
    msg: StructureMessage,
    langs: Sequence[str],
    texts: Sequence[StudyText] | None = None,
    source: str = "",
) -> ReferenceMetadata:
    """Write the study documentation of ``doc`` as reference metadata.

    Args:
        doc: The document read; its ``study`` texts (DDI-Codebook) are
            reported unless ``texts`` is given.
        msg: The structure message of the conversion. Its agency,
            preparation time and header ID are reused, its version is the
            metadataflow's and the metadata set's, and its Dataflow, else
            its DSD, is the target of the metadata.
        langs: Languages to write, the first being the main one.
        texts: The texts to report instead, with DDI-Codebook paths, e.g.
            from :func:`ddi2sdmx.frontends.lifecycle_study.read_lifecycle_study`.
        source: What the texts document, kept in the result.

    Returns:
        The two messages, the count of values and the unmapped paths.

    Raises:
        Ddi2SdmxError: If the report does not conform to the structure,
            which would be a bug in ddi2sdmx.

    ---

    Écrit la documentation d'étude de ``doc`` en métadonnées de référence.
    """
    values, unmapped = _occurrences(doc.study if texts is None else texts)
    flow = flow_ref(msg)
    structure = _structure_message(msg, flow.id, target_urn(msg), langs)
    title = values.get("stdyDscr/citation/titlStmt/titl", [{}])[0]
    names = localise(langs, title, msg.dsd_id)
    report, n_values = _report_message(msg, flow, values, langs, names)
    problems = conformance_errors(structure, report)
    if problems:  # pragma: no cover - the two are written to fit
        raise Ddi2SdmxError(
            "The metadata report does not fit its structure:\n  "
            + "\n  ".join(problems)
        )
    if unmapped:
        shown = ", ".join(unmapped[:8])
        more = f" and {len(unmapped) - 8} more" if len(unmapped) > 8 else ""
        warnings.warn(
            f"The metadata structure has no attribute for {len(unmapped)} kinds of "
            f"study text, left out of the metadata report: {shown}{more}.",
            UserWarning,
            stacklevel=2,
        )
    return ReferenceMetadata(
        structure,
        report,
        n_values,
        tuple(unmapped),
        source,
        {path: found for path, found in values.items() if found},
        tuple(langs),
        names,
    )


def conformance_errors(structure: bytes, report: bytes) -> list[str]:
    """Check a metadata report against its metadata structure.

    The rules are those of section 4.3.5 of the UNECE report: each
    attribute of the report exists in the structure and sits under the
    same parent there, occurs no more often than its ``maxOccurs``, and
    carries no value if it is presentational. Attribute IDs must also be
    unique in the structure.

    Args:
        structure: An SDMX-ML 3.0 structure message with one metadata
            structure.
        report: An SDMX-ML 3.0 ``GenericMetadata`` message.

    Returns:
        One sentence per problem; empty when the report conforms.

    ---

    Vérifie un rapport de métadonnées avec sa structure de métadonnées.
    """
    from ddi2sdmx.transform.validate import parse_message

    problems: list[str] = []
    rules: dict[str, tuple[str | None, str, bool]] = {}
    for elem in parse_message(structure).iter(f"{{{_STR}}}MetadataAttribute"):
        attr_id = elem.get("id", "")
        parent = elem.getparent()
        parent_id = None
        if parent is not None and parent.tag == elem.tag:
            parent_id = parent.get("id")
        if attr_id in rules:
            problems.append(f"The structure defines {attr_id} more than once.")
        rules[attr_id] = (
            parent_id,
            elem.get("maxOccurs", "1"),
            elem.get("isPresentational") == "true",
        )
    for metadata_set in parse_message(report).iter(f"{{{_MES}}}MetadataSet"):
        _check_level(metadata_set, None, rules, problems)
    return problems


def _check_level(
    holder: etree._Element,
    parent_id: str | None,
    rules: dict[str, tuple[str | None, str, bool]],
    problems: list[str],
) -> None:
    """Check the attributes directly in ``holder``, then theirs."""
    attrs = [c for c in holder if c.tag == f"{{{_MD}}}Attribute"]
    counts = Counter(a.get("id", "") for a in attrs)
    where = parent_id or "the metadata set"
    for attr_id, n in counts.items():
        if attr_id not in rules:
            problems.append(f"{attr_id} is not in the metadata structure.")
            continue
        rule_parent, max_occurs, _ = rules[attr_id]
        if rule_parent != parent_id:
            problems.append(
                f"{attr_id} is under {where}, but the structure puts it under "
                f"{rule_parent or 'the metadata set'}."
            )
        if max_occurs != "unbounded" and n > int(max_occurs):
            problems.append(
                f"{attr_id} occurs {n} times under {where}; its maxOccurs is "
                f"{max_occurs}."
            )
    for attr in attrs:
        attr_id = attr.get("id", "")
        presentational = rules.get(attr_id, (None, "1", False))[2]
        if presentational and any(c.tag != f"{{{_MD}}}Attribute" for c in attr):
            problems.append(f"{attr_id} is presentational but carries a value.")
        _check_level(attr, attr_id, rules, problems)


def _occurrences(
    texts: Sequence[StudyText],
) -> tuple[dict[str, list[Texts]], list[str]]:
    """Group the study texts into occurrences, by path; list the rest.

    A text starts a new occurrence of its path unless the last occurrence
    lacks its language, in which case it is a translation of it. Only the
    first occurrence of an element DDI does not let repeat is kept.
    """
    repeatable = {f.path for root in FIELDS for f in root.walk() if f.repeatable}
    values: dict[str, list[Texts]] = {}
    unmapped: dict[str, None] = {}
    for text in texts:
        if text.path not in STUDY_PATHS:
            unmapped[text.path] = None
            continue
        found = values.setdefault(text.path, [])
        if not found or text.lang in found[-1]:
            found.append({})
        found[-1][text.lang] = text.text
    for path, found in values.items():
        if len(found) > 1 and path not in repeatable:
            del found[1:]
            unmapped[f"{path} (after the first)"] = None
    return values, list(unmapped)


def _structure_message(
    msg: StructureMessage, flow_id: str, target: str, langs: Sequence[str]
) -> bytes:
    """The concept scheme, metadata structure and metadataflow."""
    root = etree.Element(f"{{{_MES}}}Structure", nsmap=_STRUCTURE_NS)
    root.set(f"{{{_XSI}}}schemaLocation", SDMX_SCHEMA_LOCATION)
    _header(root, msg, f"{msg.message_id}_MSD")
    structures = _sub(root, _MES, "Structures")

    scheme = _maintainable(
        _sub(structures, _STR, "ConceptSchemes"),
        "ConceptScheme",
        SCHEME_ID,
        msg,
        version=MSD_VERSION,
    )
    _texts(scheme, "Name", localise(MSD_LANGUAGES, SCHEME_NAMES, ""))
    for root_field in FIELDS:
        for item in root_field.walk():
            concept = _sub(scheme, _STR, "Concept")
            concept.set("id", item.id)
            _texts(concept, "Name", localise(MSD_LANGUAGES, item.names, item.id))
            descriptions = localise(MSD_LANGUAGES, item.descriptions, "")
            _texts(concept, "Description", descriptions)

    flow = _maintainable(
        _sub(structures, _STR, "Metadataflows"), "Metadataflow", flow_id, msg
    )
    _texts(flow, "Name", localise(langs, flow_names(msg), ""))
    _sub(flow, _STR, "Structure").text = msd_urn(msg.agency)
    _sub(flow, _STR, "Target").text = target

    msd = _maintainable(
        _sub(structures, _STR, "MetadataStructures"),
        "MetadataStructure",
        MSD_ID,
        msg,
        version=MSD_VERSION,
    )
    _texts(msd, "Name", localise(MSD_LANGUAGES, MSD_NAMES, ""))
    components = _sub(msd, _STR, "MetadataStructureComponents")
    attr_list = _sub(components, _STR, "MetadataAttributeList")
    attr_list.set("id", "MetadataAttributeDescriptor")
    for root_field in FIELDS:
        _msd_attribute(attr_list, root_field, msg)
    return _bytes(root)


def _msd_attribute(
    parent: etree._Element, item: MetadataField, msg: StructureMessage
) -> None:
    elem = _sub(parent, _STR, "MetadataAttribute")
    elem.set("id", item.id)
    elem.set("minOccurs", "0")
    elem.set("maxOccurs", "unbounded" if item.repeatable else "1")
    if item.presentational:
        elem.set("isPresentational", "true")
    concept = Ref(msg.agency, SCHEME_ID, MSD_VERSION, item.id).urn("Concept")
    _sub(elem, _STR, "ConceptIdentity").text = concept
    if not item.presentational:
        text_format = _sub(_sub(elem, _STR, "LocalRepresentation"), _STR, "TextFormat")
        text_format.set("textType", "String")
        text_format.set("isMultiLingual", "true")
    for child in item.children:
        _msd_attribute(elem, child, msg)


def _report_message(
    msg: StructureMessage,
    flow: Ref,
    values: dict[str, list[Texts]],
    langs: Sequence[str],
    names: Localised,
) -> tuple[bytes, int]:
    """The ``GenericMetadata`` message, and the number of values in it."""
    root = etree.Element(f"{{{_MES}}}GenericMetadata", nsmap=_REPORT_NS)
    root.set(f"{{{_XSI}}}schemaLocation", SDMX_SCHEMA_LOCATION)
    header = _header(root, msg, f"{msg.message_id}_MD")
    used = _sub(header, _MES, "Structure")
    used.set("structureID", flow.id)
    _sub(used, _COM, "StructureUsage").text = flow.urn("Metadataflow")

    metadata_set = _maintainable(root, "MetadataSet", set_id(msg), msg, _MES)
    _texts(metadata_set, "Name", names)
    holder = etree.Element(f"{{{_MD}}}Holder")
    n_values = sum(_report_attribute(holder, item, values, langs) for item in FIELDS)
    if n_values:
        _sub(metadata_set, _MD, "Metadataflow").text = flow.urn("Metadataflow")
        _sub(metadata_set, _MD, "Target").text = target_urn(msg)
        metadata_set.extend(list(holder))
    return _bytes(root), n_values


def _report_attribute(
    parent: etree._Element,
    item: MetadataField,
    values: dict[str, list[Texts]],
    langs: Sequence[str],
) -> int:
    """Report ``item`` under ``parent``; return the values written.

    A presentational attribute is written only when something under it is.
    """
    if item.presentational:
        group = etree.Element(f"{{{_MD}}}Attribute")
        group.set("id", item.id)
        n_values = sum(
            _report_attribute(group, c, values, langs) for c in item.children
        )
        if n_values:
            parent.append(group)
        return n_values
    found = values.get(item.path, [])
    for texts in found:
        attr = _sub(parent, _MD, "Attribute")
        attr.set("id", item.id)
        _texts(attr, "Text", localise(langs, texts, ""))
    return len(found)


def _header(
    root: etree._Element, msg: StructureMessage, message_id: str
) -> etree._Element:
    header = _sub(root, _MES, "Header")
    _sub(header, _MES, "ID").text = message_id
    _sub(header, _MES, "Test").text = "false"
    _sub(header, _MES, "Prepared").text = msg.prepared.isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")
    _sub(header, _MES, "Sender").set("id", msg.sender)
    return header


def _maintainable(
    parent: etree._Element,
    tag: str,
    artefact_id: str,
    msg: StructureMessage,
    ns: str = _STR,
    version: str | None = None,
) -> etree._Element:
    """A maintainable artefact of ``msg``'s agency, at its version by default."""
    elem = _sub(parent, ns, tag)
    elem.set("id", artefact_id)
    elem.set("agencyID", msg.agency)
    elem.set("version", version or msg.version)
    return elem


def _texts(parent: etree._Element, tag: str, texts: Sequence[tuple[str, str]]) -> None:
    for lang, text in texts:
        elem = _sub(parent, _COM, tag)
        elem.set(_XML_LANG, lang)
        elem.text = text


def _sub(parent: etree._Element, ns: str, tag: str) -> etree._Element:
    return etree.SubElement(parent, f"{{{ns}}}{tag}")


def _bytes(root: etree._Element) -> bytes:
    result: bytes = etree.tostring(
        root, pretty_print=True, xml_declaration=True, encoding="UTF-8"
    )
    return result
