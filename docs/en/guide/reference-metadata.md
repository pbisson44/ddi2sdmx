---
description: >-
  Write the study documentation of a DDI-Codebook or DDI-L file as SDMX
  reference metadata: a metadata structure and a metadata report, in
  SDMX-ML 3.0.
---

# Write reference metadata

A DDI file documents its study as well as its variables: the title and
authors, what the study covers, how the data were collected, and who may use
them. In SDMX this documentation is **reference metadata**.
`--output-msd` and `--output-metadata` write it next to the DSD, as
section 4.3 of the [UNECE report](../concepts/unece-report.md) describes.
They read DDI-Codebook and, through a crosswalk to the same structure, DDI-L
([DDI-Lifecycle studies](#ddi-lifecycle-studies)).

## Write it

<!-- docs-test: given travel.xml tests/data/ddi_codebook25_study.xml -->

```bash
ddi2sdmx convert --physical travel.xml --lang en --lang fr --dataflow \
    --output-sdmx travel_dsd.xml \
    --output-msd travel_msd.xml \
    --output-metadata travel_metadata.xml --validate
```

<!-- docs-test: output -->

```text
Warning: The metadata structure has no attribute for 2 kinds of study text, left out of the metadata report: stdyDscr/citation/prodStmt/software, stdyDscr/method/notes.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-Codebook 2.5
...
Metadata values: 51
```

<!-- docs-test: warns The metadata structure has no attribute for 2 kinds of study text -->

```python
from ddi2sdmx import convert

result = convert(
    "travel.xml", lang=["en", "fr"], dataflow=True,
    output_sdmx="travel_dsd.xml",
    output_msd="travel_msd.xml",
    output_metadata="travel_metadata.xml",
    validate=True,
)
print(result.metadata.n_values, result.metadata.unmapped)
```

Expected output:

```text
51 ('stdyDscr/citation/prodStmt/software', 'stdyDscr/method/notes')
```

Each option writes one file, and either can be asked for alone. In Python,
`metadata=True` builds `result.metadata` without writing either file. In a
[config file](config.md) they are `output_msd` and `output_metadata`.

| File | What it holds |
| --- | --- |
| `--output-msd` | A structure message: the concept scheme `CS_DDI_C_MSD`, the metadata structure `DDI_C_MSD`, and a metadataflow `MDF_<ID>` that links the structure to its target. |
| `--output-metadata` | A `GenericMetadata` message: one metadata set, `MDS_<ID>`, named after the study, with the study's documentation. |

`<ID>` is the Dataflow's ID, or the DSD's when there is no Dataflow. The
target of the metadata is the same: the Dataflow, else the DSD. The agency
and the time in the header are those of the DSD. The metadataflow and the
metadata set take the DSD's version; the metadata structure and its concept
scheme keep their own, `1.0.0` (`MSD_VERSION`), which changes only when the
structure does, so every conversion refers to the same structure.

Both files are SDMX-ML 3.0, whatever `--format` says: the metadata messages
of SDMX-ML 2.1 and SDMX-JSON are not written. To publish them,
`plan --metadata` and `apply --metadata` send them to FMR or the .Stat Suite
in the form each takes: see
[Publish to a registry](registries.md#publish-the-reference-metadata-too).

## The metadata structure

The structure is ddi2sdmx's own, written from the DDI-Codebook 2.5 schema:

- **Two levels.** Five groups hold the attributes: `DOC_CITATION`, the
  citation of the documentation (`docDscr`), and four for the study
  (`stdyDscr`): `CITATION`, `STDY_INFO` (scope), `METHOD` and `DATA_ACCS`
  (access). The .Stat Suite shows one level under a group, so the structure
  has no deeper nesting; each attribute's DDI path is in its concept.
- **Groups only group.** They are presentational: they hold attributes and
  never a value.
- **IDs are the DDI element names** in capitals, with an underscore between
  words: `AuthEnty` gives `AUTH_ENTY`. Those of the documentation start
  with `DOC_`.
- **Every attribute is optional** (`minOccurs="0"`), and repeats
  (`maxOccurs="unbounded"`) when DDI lets its element repeat: all but the two
  titles.
- **Values are text, in any language** (`isMultiLingual`).
- **Each attribute has a concept** in `CS_DDI_C_MSD`, named in English and
  French, whose description gives the DDI element it takes. The names of
  the structure and its concepts are in both languages whatever `--lang`:
  they are part of version 1.0.0.

??? info "The 64 attributes"

    The DDI element is its path from `codeBook`. Groups are in bold.

    <div class="id-table" markdown>

    | Attribute | DDI element | Name | Repeats |
    | --- | --- | --- | --- |
    | **`DOC_CITATION`** | `docDscr/citation` | Citation of the documentation | — |
    | &nbsp;&nbsp;`DOC_TITL` | `docDscr/citation/titlStmt/titl` | Title of the documentation | no (once) |
    | &nbsp;&nbsp;`DOC_IDNO` | `docDscr/citation/titlStmt/IDNo` | Identifier of the documentation | yes |
    | &nbsp;&nbsp;`DOC_AUTH_ENTY` | `docDscr/citation/rspStmt/AuthEnty` | Author of the documentation | yes |
    | &nbsp;&nbsp;`DOC_PRODUCER` | `docDscr/citation/prodStmt/producer` | Producer of the documentation | yes |
    | &nbsp;&nbsp;`DOC_PROD_DATE` | `docDscr/citation/prodStmt/prodDate` | Date the documentation was produced | yes |
    | &nbsp;&nbsp;`DOC_VERSION` | `docDscr/citation/verStmt/version` | Version of the documentation | yes |
    | **`CITATION`** | `stdyDscr/citation` | Citation of the study | — |
    | &nbsp;&nbsp;`TITL` | `stdyDscr/citation/titlStmt/titl` | Title | no (once) |
    | &nbsp;&nbsp;`SUB_TITL` | `stdyDscr/citation/titlStmt/subTitl` | Subtitle | yes |
    | &nbsp;&nbsp;`ALT_TITL` | `stdyDscr/citation/titlStmt/altTitl` | Alternative title | yes |
    | &nbsp;&nbsp;`PAR_TITL` | `stdyDscr/citation/titlStmt/parTitl` | Parallel title | yes |
    | &nbsp;&nbsp;`IDNO` | `stdyDscr/citation/titlStmt/IDNo` | Identifier | yes |
    | &nbsp;&nbsp;`AUTH_ENTY` | `stdyDscr/citation/rspStmt/AuthEnty` | Author | yes |
    | &nbsp;&nbsp;`OTH_ID` | `stdyDscr/citation/rspStmt/othId` | Other contributor | yes |
    | &nbsp;&nbsp;`PRODUCER` | `stdyDscr/citation/prodStmt/producer` | Producer | yes |
    | &nbsp;&nbsp;`COPYRIGHT` | `stdyDscr/citation/prodStmt/copyright` | Copyright | yes |
    | &nbsp;&nbsp;`PROD_DATE` | `stdyDscr/citation/prodStmt/prodDate` | Date of production | yes |
    | &nbsp;&nbsp;`PROD_PLAC` | `stdyDscr/citation/prodStmt/prodPlac` | Place of production | yes |
    | &nbsp;&nbsp;`FUND_AG` | `stdyDscr/citation/prodStmt/fundAg` | Funding agency | yes |
    | &nbsp;&nbsp;`GRANT_NO` | `stdyDscr/citation/prodStmt/grantNo` | Grant number | yes |
    | &nbsp;&nbsp;`DISTRBTR` | `stdyDscr/citation/distStmt/distrbtr` | Distributor | yes |
    | &nbsp;&nbsp;`CONTACT` | `stdyDscr/citation/distStmt/contact` | Contact | yes |
    | &nbsp;&nbsp;`DIST_DATE` | `stdyDscr/citation/distStmt/distDate` | Date of distribution | yes |
    | &nbsp;&nbsp;`SER_NAME` | `stdyDscr/citation/serStmt/serName` | Series | yes |
    | &nbsp;&nbsp;`SER_INFO` | `stdyDscr/citation/serStmt/serInfo` | About the series | yes |
    | &nbsp;&nbsp;`VERSION` | `stdyDscr/citation/verStmt/version` | Version | yes |
    | &nbsp;&nbsp;`BIBL_CIT` | `stdyDscr/citation/biblCit` | Bibliographic citation | yes |
    | **`STDY_INFO`** | `stdyDscr/stdyInfo` | Scope of the study | — |
    | &nbsp;&nbsp;`KEYWORD` | `stdyDscr/stdyInfo/subject/keyword` | Keyword | yes |
    | &nbsp;&nbsp;`TOPC_CLAS` | `stdyDscr/stdyInfo/subject/topcClas` | Topic | yes |
    | &nbsp;&nbsp;`ABSTRACT` | `stdyDscr/stdyInfo/abstract` | Abstract | yes |
    | &nbsp;&nbsp;`TIME_PRD` | `stdyDscr/stdyInfo/sumDscr/timePrd` | Time period covered | yes |
    | &nbsp;&nbsp;`COLL_DATE` | `stdyDscr/stdyInfo/sumDscr/collDate` | Dates of collection | yes |
    | &nbsp;&nbsp;`NATION` | `stdyDscr/stdyInfo/sumDscr/nation` | Country | yes |
    | &nbsp;&nbsp;`GEOG_COVER` | `stdyDscr/stdyInfo/sumDscr/geogCover` | Geographic coverage | yes |
    | &nbsp;&nbsp;`GEOG_UNIT` | `stdyDscr/stdyInfo/sumDscr/geogUnit` | Geographic unit | yes |
    | &nbsp;&nbsp;`ANLY_UNIT` | `stdyDscr/stdyInfo/sumDscr/anlyUnit` | Unit of analysis | yes |
    | &nbsp;&nbsp;`UNIVERSE` | `stdyDscr/stdyInfo/sumDscr/universe` | Universe | yes |
    | &nbsp;&nbsp;`DATA_KIND` | `stdyDscr/stdyInfo/sumDscr/dataKind` | Kind of data | yes |
    | **`METHOD`** | `stdyDscr/method` | Methodology | — |
    | &nbsp;&nbsp;`TIME_METH` | `stdyDscr/method/dataColl/timeMeth` | Time dimension of the design | yes |
    | &nbsp;&nbsp;`DATA_COLLECTOR` | `stdyDscr/method/dataColl/dataCollector` | Data collector | yes |
    | &nbsp;&nbsp;`FREQUENC` | `stdyDscr/method/dataColl/frequenc` | Frequency of collection | yes |
    | &nbsp;&nbsp;`SAMP_PROC` | `stdyDscr/method/dataColl/sampProc` | Sampling procedure | yes |
    | &nbsp;&nbsp;`DEVIAT` | `stdyDscr/method/dataColl/deviat` | Deviations from the sample design | yes |
    | &nbsp;&nbsp;`COLL_MODE` | `stdyDscr/method/dataColl/collMode` | Mode of collection | yes |
    | &nbsp;&nbsp;`RES_INSTRU` | `stdyDscr/method/dataColl/resInstru` | Research instrument | yes |
    | &nbsp;&nbsp;`COLL_SITU` | `stdyDscr/method/dataColl/collSitu` | Conditions of collection | yes |
    | &nbsp;&nbsp;`ACT_MIN` | `stdyDscr/method/dataColl/actMin` | Actions to minimise losses | yes |
    | &nbsp;&nbsp;`WEIGHT` | `stdyDscr/method/dataColl/weight` | Weighting | yes |
    | &nbsp;&nbsp;`CLEAN_OPS` | `stdyDscr/method/dataColl/cleanOps` | Cleaning operations | yes |
    | &nbsp;&nbsp;`RESP_RATE` | `stdyDscr/method/anlyInfo/respRate` | Response rate | yes |
    | &nbsp;&nbsp;`EST_SMP_ERR` | `stdyDscr/method/anlyInfo/EstSmpErr` | Estimates of sampling error | yes |
    | &nbsp;&nbsp;`DATA_APPR` | `stdyDscr/method/anlyInfo/dataAppr` | Other appraisal of the data | yes |
    | **`DATA_ACCS`** | `stdyDscr/dataAccs` | Access to the data | — |
    | &nbsp;&nbsp;`ACCS_PLAC` | `stdyDscr/dataAccs/setAvail/accsPlac` | Where the data are held | yes |
    | &nbsp;&nbsp;`AVL_STATUS` | `stdyDscr/dataAccs/setAvail/avlStatus` | Availability | yes |
    | &nbsp;&nbsp;`CONF_DEC` | `stdyDscr/dataAccs/useStmt/confDec` | Confidentiality | yes |
    | &nbsp;&nbsp;`SPEC_PERM` | `stdyDscr/dataAccs/useStmt/specPerm` | Special permissions | yes |
    | &nbsp;&nbsp;`RESTRCTN` | `stdyDscr/dataAccs/useStmt/restrctn` | Restrictions | yes |
    | &nbsp;&nbsp;`CIT_REQ` | `stdyDscr/dataAccs/useStmt/citReq` | How to cite the data | yes |
    | &nbsp;&nbsp;`CONDITIONS` | `stdyDscr/dataAccs/useStmt/conditions` | Conditions of use | yes |
    | &nbsp;&nbsp;`DISCLAIMER` | `stdyDscr/dataAccs/useStmt/disclaimer` | Disclaimer | yes |

    </div>

## How the report is filled

- **One occurrence per DDI element.** Two `AuthEnty` elements give two
  occurrences of `AUTH_ENTY`.
- **Translations make one occurrence.** An element in another language,
  right after one of the same name, is its translation:

    <!-- docs-test: excerpt travel.xml -->

    ```xml
    <keyword>travel</keyword>
    <keyword xml:lang="fr">voyage</keyword>
    ```

    gives one `KEYWORD` with an English and a French text.
- **Dates count as text.** A date element with no text gives its `@date`,
  after its `@event` if it has one: `<timePrd event="start"
  date="2025-01-01"/>` gives `start: 2025-01-01`.
- **Empty is left out.** An empty element writes nothing, and a group with
  nothing under it is not written.
- **Languages follow `--lang`**, as for the DSD. A text with no translation in
  a language you asked for is written in its own language, and never labelled
  with another.

## What is left out

DDI texts that the structure has no attribute for are not lost silently. The
warning names their DDI paths, and `result.metadata.unmapped` lists them, in
file order. Among them:

- elements the structure does not cover, such as `prodStmt/software`,
  `method/notes` or `othrStdyMat`;
- a second `titl`, which DDI does not allow: it is listed as
  `stdyDscr/citation/titlStmt/titl (after the first)`.

The variables (`dataDscr`) and the files (`fileDscr`) are not in the report:
they are what the DSD describes.

## DDI-Lifecycle studies

A DDI-L file documents its study in a `StudyUnit`, or a `Group` of them, and
in the objects these use: a `DataCollection` with its `Methodology` and
`ProcessingEvent`s, and an `Archive`. ddi2sdmx maps their texts onto the same
structure, `DDI_C_MSD`, so one structure in a registry serves files of both
kinds. The options are the same:

<!-- docs-test: given travel33.xml tests/data/study33_instance.xml -->

```bash
ddi2sdmx convert --physical travel33.xml --lang en --lang fr --dataflow \
    --output-sdmx travel_dsd.xml \
    --output-msd travel_msd.xml \
    --output-metadata travel_metadata.xml --validate
```

<!-- docs-test: output -->

```text
Warning: The metadata structure has no attribute for 5 kinds of study text, left out of the metadata report: StudyUnit/Citation/InternationalIdentifier/ManagingAgency, StudyUnit/Purpose, DataCollection/Label, DataCollection/CollectionEvent/DataCollectionFrequency, Methodology/TimeMethod/TypeOfTimeMethod.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
...
Metadata values: 55
```

DDI-L 3.1, 3.2 and 3.3 are read, in a `DDIInstance` or a `FragmentInstance`.

### Which study

A DDI-L file can document several studies: a series has a `StudyUnit` per
wave, often tied by a `Group`. The report documents one, chosen in this
order:

1. **The wave's study.** When a wave is known, because you chose it with
   `--physical-instance` or the file has only one `PhysicalInstance`: the
   `StudyUnit` that holds that `PhysicalInstance` or points to it
   (`PhysicalInstanceReference`). If several do, the first, with a warning.
2. **Otherwise, the file's only `Group`.** This is the case when the waves
   of a series are converted together, without `--physical-instance`.
3. **Otherwise, the target of `TopLevelReference`**, in a
   `FragmentInstance`.
4. **Otherwise, the file's only `StudyUnit`.**
5. **Otherwise, none.** The report is empty, and a warning names the studies
   and asks for a wave with `--physical-instance`.

`result.metadata.source` names the study, e.g.
`StudyUnit ca.example:su-travel`.

Other objects fill in what the study lacks:

- **The Group and its studies.** For a `StudyUnit`, the `Group`s that hold
  it or point to it; for a `Group`, its `StudyUnit`s. They give the
  attributes the study has no text for: a wave's `StudyUnit` often has its
  own title and dates and leaves the abstract and universe to the `Group`.
- **The objects the study uses.** Its `DataCollection` and `Archive`, the
  `DataCollection`'s `Methodology`, and its `ProcessingEvent`s, directly or
  through a `ProcessingEventScheme`. Each is found inside the study or by
  reference. `TypeOfObject` is not checked, because some tools write a wrong
  one; a reference to another study or to a `PhysicalInstance` is never
  followed.
- **The `DDIInstance`'s citation** gives the `DOC_` attributes.

A text that is already in the report, the same in every language, is not
repeated.

### The crosswalk

Paths are below the object. Where DDI-L 3.2 and 3.3 wrap a text
(`Creator/CreatorName`, `InternationalIdentifier/IdentifierContent`,
`SamplingProcedure/Description`), the wrapped text is taken. A type code,
such as `TypeOfTimeMethod`, is not mapped: only the description is.

| Object | DDI-L text | Attribute |
| --- | --- | --- |
| StudyUnit or Group | `Citation/Title` | `TITL` |
| | `Citation/SubTitle` | `SUB_TITL` |
| | `Citation/AlternateTitle` | `ALT_TITL` |
| | `Citation/InternationalIdentifier` | `IDNO` |
| | `Citation/Creator` | `AUTH_ENTY` |
| | `Citation/Contributor` | `OTH_ID` |
| | `Citation/Publisher` | `PRODUCER` |
| | `Citation/Copyright` | `COPYRIGHT` |
| | `Citation/PublicationDate` | `PROD_DATE` |
| | `FundingInformation/AgencyOrganizationReference` | `FUND_AG` |
| | `FundingInformation/GrantNumber` | `GRANT_NO` |
| | `SeriesStatement/SeriesName` | `SER_NAME` |
| | `SeriesStatement/SeriesDescription` | `SER_INFO` |
| | `Coverage/TopicalCoverage/Keyword` | `KEYWORD` |
| | `Coverage/TopicalCoverage/Subject` | `TOPC_CLAS` |
| | `Abstract` | `ABSTRACT` |
| | `Coverage/TemporalCoverage/ReferenceDate` | `TIME_PRD` |
| | `Coverage/SpatialCoverage/CountryCode` (3.2: `Country_2`, `Country_3`...) | `NATION` |
| | `Coverage/SpatialCoverage/Description` | `GEOG_COVER` |
| | `AnalysisUnit`, `AnalysisUnitsCovered` | `ANLY_UNIT` |
| | `UniverseReference` | `UNIVERSE` |
| | `KindOfData` | `DATA_KIND` |
| DDIInstance | `Citation/Title` | `DOC_TITL` |
| | `Citation/InternationalIdentifier` | `DOC_IDNO` |
| | `Citation/Creator` | `DOC_AUTH_ENTY` |
| | `Citation/Publisher` | `DOC_PRODUCER` |
| | `Citation/PublicationDate` | `DOC_PROD_DATE` |
| DataCollection | `CollectionEvent/DataCollectionDate` | `COLL_DATE` |
| | `CollectionEvent/DataCollectorOrganizationReference` | `DATA_COLLECTOR` |
| | `CollectionEvent/DataCollectionFrequency/IntendedFrequency` | `FREQUENC` |
| | `CollectionEvent/ModeOfCollection` | `COLL_MODE` |
| | `CollectionEvent/CollectionSituation` | `COLL_SITU` |
| | `CollectionEvent/ActionToMinimizeLosses` | `ACT_MIN` |
| Methodology | `TimeMethod` | `TIME_METH` |
| | `SamplingProcedure` | `SAMP_PROC` |
| | `DeviationFromSampleDesign` | `DEVIAT` |
| | `WeightingMethodology` (3.3) | `WEIGHT` |
| ProcessingEvent | `Weighting` | `WEIGHT` |
| | `CleaningOperation` | `CLEAN_OPS` |
| | `DataAppraisalInformation/ResponseRate` | `RESP_RATE` |
| | `DataAppraisalInformation/SamplingError` | `EST_SMP_ERR` |
| | `DataAppraisalInformation/OtherAppraisalProcess` | `DATA_APPR` |
| Archive | `LocationInArchive` | `ACCS_PLAC` |
| | `AvailabilityStatus` | `AVL_STATUS` |
| | `ConfidentialityStatement` | `CONF_DEC` |
| | `AccessPermission` | `SPEC_PERM` |
| | `Restrictions` | `RESTRCTN` |
| | `CitationRequirement` | `CIT_REQ` |
| | `AccessConditions` | `CONDITIONS` |
| | `Disclaimer` | `DISCLAIMER` |
| | `ContactOrganizationReference` | `CONTACT` |
| | `ArchiveSpecific/ArchiveOrganizationReference` | `DISTRBTR` |

The Archive's texts are found in its `ArchiveSpecific`: directly, in its
`DefaultAccess`, or in an `Item` or `Collection` and its `Access`.

A reference gives the name of what it points to: an `Organization`'s
`OrganizationName`; a `Universe`'s description, else its label, else its
name. A reference to something not in the file, or not named, is listed as
unmapped, with `(unresolved)` after its path.

### What is left out of a DDI-L study

A text with no row in the crosswalk keeps a path of its own, the object's
kind and the path below it: `StudyUnit/Purpose`,
`Methodology/TimeMethod/TypeOfTimeMethod`. The warning and
`result.metadata.unmapped` list them, for the chosen study and the objects
it uses; the texts the Group or its studies would add are not listed.

- `OtherMaterial`, `Note`, `QualityStatement` and `Embargo` are listed once
  each, by name, not text by text.
- Other references, to a concept or a question for instance, are not listed.
- The variables, codes and `PhysicalInstance` are what the DSD describes.

### What it costs

Reading the study is a second pass over the file, made only when reference
metadata is asked for: `--output-msd`, `--output-metadata`, or
`metadata=True` in Python. It streams the file and keeps only the study's
objects: on the 66 MB demo series, it adds about 1.7 seconds and about 1 MB
of memory. With `--sandbox`, it runs in the sandbox, under the same
limits as the first pass. The [batch](batch.md) cache (`cache_dir`) keeps
what the first pass read, not the study: a cached file is read again for its
study.

## Checks

Before it writes, ddi2sdmx checks the report against its structure, by the
rules of section 4.3.5 of the UNECE report:

1. every attribute of the report is in the structure;
2. it sits under the same parent as in the structure;
3. it occurs no more often than its `maxOccurs`;
4. no presentational attribute carries a value.

It also checks that attribute IDs are unique in the structure. With
`--validate`, both messages are checked against the official SDMX-ML 3.0
schema too. The same check is
`ddi2sdmx.metadata.conformance_errors(structure, report)` in Python
([API](../reference/api/metadata.md)).

## Limits

- **One DDI-L study per report.** A file with several studies and no
  `Group` gives an empty report until you choose a wave.
- **People are not named.** A DDI-L reference to an `Individual`, as a
  creator for instance, is listed as unresolved.
- **The `sdmx1` library cannot read the metadataflow yet.** Version 2.28 does
  not know `MetadataStructure`, the class name that SDMX 3.0 uses in URNs and
  the official schema requires. `--validate` uses the official schema.
- **Start and end dates are not paired.** `<timePrd event="start">` and
  `<timePrd event="end">` give two occurrences of `TIME_PRD`. Section 4.3.7 of
  the UNECE report recommends making such pairs explicit.
- **Not the World Bank structure.** The tool the UNECE report describes,
  ddi-c-2-sdmx-msd, maps to `WB:IND_MSD(1.0)` and its 317 attributes. This
  structure is smaller and covers the elements listed above; see
  [the UNECE report page](../concepts/unece-report.md#reference-metadata).
- **No catalogue record.** ddi2sdmx writes SDMX, not DCAT.
  [DCAT and data catalogues](../concepts/dcat.md) maps the report onto DCAT
  properties and builds a catalogue record from it in a few lines of Python.
