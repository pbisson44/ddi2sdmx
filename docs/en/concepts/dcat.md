---
description: >-
  How the study documentation and the SDMX structures that ddi2sdmx writes
  line up with a DCAT catalogue record, with a short Python recipe that
  builds one.
---

# DCAT and data catalogues

**DCAT**, the Data Catalog Vocabulary, is the W3C vocabulary that data
catalogues use to describe datasets: their title, keywords and coverage, who
publishes them under what licence, and the files or services that give
access to them. Version 3 became a W3C Recommendation in August 2024.

**DCAT-AP**, the application profile for data portals in Europe, says which
DCAT properties a record must or should carry; version 3.0.0 came out in
June 2024. **StatDCAT-AP** extends DCAT-AP for statistical datasets.

## Does ddi2sdmx write DCAT?

No. ddi2sdmx reads DDI and writes SDMX: it neither reads nor writes DCAT, and
the [UNECE report](unece-report.md) it follows does not cover DCAT.

But two of its outputs hold most of what a catalogue record about a
statistical dataset needs:

- the **reference metadata** ([guide](../guide/reference-metadata.md)): the
  study's title, abstract, keywords, coverage, producer and access
  conditions;
- the **SDMX structures**: the data structure definition (DSD) that the data
  follow, and the dataflow that names the dataset.

This page shows how they line up with DCAT, so that a catalogue record can be
built from the same DDI file instead of being typed again.

## The crosswalk

The values come from the metadata report. In Python,
`ConversionResult.metadata.values` maps each DDI-Codebook path to its values,
one `{language: text}` dictionary per occurrence. A DDI-L study goes through
[its crosswalk](../guide/reference-metadata.md#the-crosswalk) to the same
paths.

### Text that is a DCAT value as it stands

| Metadata attribute | DDI-Codebook element | DCAT property | Note |
|---|---|---|---|
| `CITATION.TITL` | `titl` | `dct:title` | One literal per language |
| `STDY_INFO.ABSTRACT` | `abstract` | `dct:description` | One literal per language |
| `STDY_INFO.KEYWORD` | `keyword` | `dcat:keyword` | One literal per keyword and language |
| `CITATION.IDNO` | `IDNo` | `dct:identifier` | A literal with no language |
| `CITATION.VERSION` | `verStmt/version` | `dcat:version` | New in DCAT 3 |

### Text that a catalogue wants as a resource

DCAT expects these as resources: an IRI from one of the catalogue's
vocabularies, or a node with properties of its own. DDI holds free text, so
the text has to be matched to the catalogue's resources, with a lookup table
for instance.

| Metadata attribute | DDI-Codebook element | DCAT property | What DCAT expects |
|---|---|---|---|
| `STDY_INFO.TOPC_CLAS` | `topcClas` | `dcat:theme` | A `skos:Concept` from the catalogue's theme scheme |
| `STDY_INFO.TIME_PRD` | `timePrd` | `dct:temporal` | A `dct:PeriodOfTime` with `dcat:startDate` and `dcat:endDate`. The report holds two values, such as `start: 2025-01-01` and `end: 2025-12-31` |
| `STDY_INFO.NATION`, `STDY_INFO.GEOG_COVER` | `nation`, `geogCover` | `dct:spatial` | A `dct:Location`, from a list of countries or regions for instance |
| `CITATION.DISTRBTR`, `CITATION.PRODUCER` | `distrbtr`, `producer` | `dct:publisher` | An agent (`foaf:Agent`) |
| `CITATION.AUTH_ENTY` | `AuthEnty` | `dct:creator` | An agent |
| `CITATION.CONTACT` | `contact` | `dcat:contactPoint` | A vCard (`vcard:Kind`) |
| `DATA_ACCS.RESTRCTN`, `DATA_ACCS.CONDITIONS` | `restrctn`, `conditions` | `dct:accessRights`, and `dct:license` when a licence is named | A `dct:RightsStatement`; a `dct:LicenseDocument` |
| `CITATION.DIST_DATE`, `CITATION.PROD_DATE` | `distDate`, `prodDate` | `dct:issued` | A date. The report holds the element's text, which is not always an ISO date |
| `STDY_INFO.DATA_KIND` | `dataKind` | `dct:type` | A concept from a vocabulary of dataset types |

### The SDMX side

| SDMX | DCAT |
|---|---|
| The dataflow (`--dataflow`) | The `dcat:Dataset` that the record describes: one record per dataflow |
| The data that follow the DSD, in SDMX-ML or SDMX-CSV | A `dcat:Distribution` whose `dct:conformsTo` is the DSD's URN |
| The SDMX REST service that serves them: a [registry](../guide/registries.md) such as FMR, or the web service of a .Stat Suite | A `dcat:DataService` with `dcat:endpointURL` and `dcat:servesDataset`; the distribution points to it with `dcat:accessService` |
| The DSD's dimensions and attributes | The StatDCAT-AP properties for the dimensions and attributes of a statistical dataset |

StatDCAT-AP also has properties for the number of series and the unit of
measure. Check their namespace and range in the version your catalogue
follows: they changed between version 1.0.1 and the 3.0.0 draft.

### No DCAT home

The universe, the unit of analysis and the methods (`STDY_INFO.UNIVERSE`,
`STDY_INFO.ANLY_UNIT` and the `METHOD.*` attributes: sampling, mode of
collection, weighting, response rate) have no DCAT property. They stay in the
SDMX metadata report, and the catalogue record can point to where the report
is published, with `foaf:page` for instance.

## A recipe

[rdflib](https://rdflib.readthedocs.io/), which ddi2sdmx already depends on,
builds the record. This recipe reads `travel.xml`, the DDI-Codebook study of
the [reference metadata guide](../guide/reference-metadata.md), and writes the
values that need no lookup:

<!-- docs-test: given travel.xml tests/data/ddi_codebook25_study.xml -->
<!-- docs-test: warns has no attribute for 2 kinds of study text -->

```python
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCAT, DCTERMS, RDF

from ddi2sdmx import convert

result = convert(
    "travel.xml", lang=["en", "fr"], dataflow=True, agency_id="IE_CSO", metadata=True
)
values = result.metadata.values  # DDI-Codebook path -> [{language: text}]

# Study texts that are DCAT values as they stand.
TEXTS = {
    "stdyDscr/citation/titlStmt/titl": DCTERMS.title,
    "stdyDscr/stdyInfo/abstract": DCTERMS.description,
    "stdyDscr/stdyInfo/subject/keyword": DCAT.keyword,
}
# Codes: the same in every language.
CODES = {"stdyDscr/citation/titlStmt/IDNo": DCTERMS.identifier}

graph = Graph()
graph.bind("dcat", DCAT)
graph.bind("dct", DCTERMS)
dataset = URIRef("https://example.org/dataset/travel")
graph.add((dataset, RDF.type, DCAT.Dataset))
for path, prop in TEXTS.items():
    for texts in values.get(path, []):
        for lang, text in texts.items():
            graph.add((dataset, prop, Literal(text, lang=lang)))
for path, prop in CODES.items():
    for texts in values.get(path, []):
        for text in texts.values():
            graph.add((dataset, prop, Literal(text)))

# The SDMX data follow the DSD that ddi2sdmx wrote.
sdmx = URIRef("https://example.org/dataset/travel/sdmx")
graph.add((dataset, DCAT.distribution, sdmx))
graph.add((sdmx, RDF.type, DCAT.Distribution))
graph.add((sdmx, DCTERMS.conformsTo, URIRef(result.structure.dsd_urn())))

print(graph.serialize(format="turtle"))
```

It prints:

<!-- docs-test: output -->

```turtle
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dct: <http://purl.org/dc/terms/> .

<https://example.org/dataset/travel> a dcat:Dataset ;
    dct:description "The survey counts the trips that residents take, and what they spend."@en,
        "L'enquête compte les voyages des résidents et leurs dépenses."@fr ;
    dct:identifier "TSR-2025" ;
    dct:title "Travel Survey of Residents"@en ;
    dcat:distribution <https://example.org/dataset/travel/sdmx> ;
    dcat:keyword "tourism"@en,
        "travel"@en,
        "tourisme"@fr,
        "voyage"@fr .

<https://example.org/dataset/travel/sdmx> a dcat:Distribution ;
    dct:conformsTo <urn:sdmx:org.sdmx.infomodel.datastructure.DataStructure=IE_CSO:TRAVEL(1.0.0)> .
```

- The IRIs under `https://example.org/` stand for those the catalogue mints.
- Each literal carries the language of its text. An element with no
  `xml:lang` takes the file's (`xml:lang="en"` on `codeBook` here).
- `metadata=True` builds the report without writing a file. Python also
  shows the warning about the study texts that have no attribute, as in the
  guide.

## What the record still needs

DDI does not hold everything a catalogue asks for. DCAT-AP, for instance,
requires a dataset to have `dct:title` and `dct:description`, and a
distribution to have `dcat:accessURL`. It recommends a publisher, a contact
point, themes and a licence, as resources. The access URL, the licence, the
themes and the publisher's IRI are the catalogue's choices: add them where the
record is built. Check the profile your catalogue follows: DCAT-AP, a
national profile, or StatDCAT-AP.

## Why ddi2sdmx leaves this to you

- Most of a catalogue record is the catalogue's own choices: its IRIs, its
  themes, its publisher and licence. DDI holds none of them.
- Each catalogue follows a profile, and profiles differ on what is required.
- Catalogues often harvest records from a portal or an SDMX registry rather
  than take files.

So ddi2sdmx gives the values and this page the mapping; the record is built
where those choices are made.

## Sources

- [Data Catalog Vocabulary (DCAT), version 3](https://www.w3.org/TR/vocab-dcat-3/),
  W3C Recommendation, 22 August 2024.
- [DCAT-AP 3.0.0](https://semiceu.github.io/DCAT-AP/releases/3.0.0/),
  June 2024.
- [StatDCAT-AP 1.0.1](https://interoperable-europe.ec.europa.eu/sites/default/files/distribution/access_url/2019-05/0812e528-c428-4832-b674-d5b9c68d1b42/StatDCAT-AP_1.0.1.pdf)
  (PDF, May 2019) and the
  [StatDCAT-AP 3.0.0 draft](https://semiceu.github.io/StatDCAT-AP/drafts/3.0.0).
