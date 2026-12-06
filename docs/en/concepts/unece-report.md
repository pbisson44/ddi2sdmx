---
description: >-
  The UNECE report Towards practical interoperability of SDMx and DDI for data
  integration (November 2026), by an HLG-MOS task team: who wrote it, what it
  recommends, what ddi2sdmx follows, and how ddi2sdmx and the tool the report
  describes write reference metadata.
---

# The UNECE report on SDMX and DDI

In November 2026, a task team of the High-Level Group for the Modernisation
of Official Statistics (HLG-MOS) published a report on making SDMX and DDI
work together. `ddi2sdmx` follows it: this page says who wrote it, what the
report recommends, which part of it `ddi2sdmx` covers, and where to go for
the rest.

!!! abstract "The report"
    **Towards practical interoperability of SDMx and DDI for data
    integration.** United Nations Economic Commission for Europe (UNECE), on
    behalf of the international statistical community. November 2026,
    46 pages.

    [:lucide-file-down: Download the report (PDF, 1.2 MB)](../assets/unece/unece-sdmx-ddi-interoperability-2026.pdf){ .md-button }

    The report is published under the
    [Creative Commons Attribution 4.0 licence](https://creativecommons.org/licenses/by/4.0/).
    This site hosts an unchanged copy and reproduces two of its figures,
    unchanged. The UNECE's work on statistical standards is listed on its
    [standards page](https://unece.org/statistics/ContextualizeStandards).

---

## HLG-MOS and its task team

The report is the work of the **High-Level Group for the Modernisation of
Official Statistics (HLG-MOS)**: a task team of its Supporting Standards
Group wrote it, and the UNECE published it on behalf of the international
statistical community. The team has worked on using DDI and SDMX together
for several years:

1. **2024.** A first report on applying the two standards within the
   sub-processes of the Generic Statistical Business Process Model (GSBPM),
   published on the UNECE's
   [standards page](https://unece.org/statistics/ContextualizeStandards).
2. **Then.** The 2024 ModernStats World Workshop, and the Dagstuhl and
   COSMOS meetings, asked for more specific use cases and for guidance that
   practitioners and developers can implement.
3. **November 2026.** This report: a worked example; three one-way use
   cases, one from SDMX to DDI-CDI and two from DDI-Codebook to SDMX; a
   general workflow that integrates data sets described in DDI-CDI; how
   SSSOM, RML, SKOS and XKOS express the mappings; and practical
   recommendations.

The team brought together people from the OECD, Eurostat, the International
Monetary Fund, the Bank for International Settlements, the United Nations
Statistics Division, the Pacific Community, CODATA and the DDI Alliance, and
Making Sense, experts from Canada, France, Mexico, the Netherlands and the
United Kingdom, and independent experts. The UNECE was its secretariat. The
report's acknowledgements name each member, and each use case credits its
own contributors.

The next steps the team names are to publish the mappings as
machine-actionable resources, make the conversion tools reusable, extend the
work to other standards, and develop profiles for official statistics within
an interoperability framework such as CDIF. `ddi2sdmx` is a reusable,
open-source tool for the DDI-to-SDMX direction of two of the use cases, from
DDI-Codebook and from DDI-Lifecycle: [what it follows](#what-ddi2sdmx-follows)
and [the reference metadata it writes](#reference-metadata) are below. It is
not part of the report, and neither HLG-MOS nor the UNECE endorses it.

---

## What the report recommends

- **Map one use case at a time.** A full mapping of one model onto the other
  is not the aim. The report maps what a given task needs, and classifies
  each correspondence as exact, partial, conditional or transformational.
- **Write down what does not map.** A gap stated is better than a mapping
  that loses meaning without saying so.
- **Several kinds of mapping.** Integrating data needs structural, unit,
  value and aggregation mappings. No single standard covers them all; RML,
  SSSOM, XKOS and DDI-CDI together do.
- **People still decide some things.** Much of the mapping can be automated,
  but changes between classification versions and aggregation choices need
  subject-matter judgement.
- **Changes to the standards.** The report asks for SDMX concepts and
  variables that can be defined apart from dimensions, more component roles
  in DDI-CDI, shared conventions for special values, and the registration of
  DDI-derived artefacts in SDMX registries.

---

## Three use cases, three directions

| Section | Direction | What is converted | Tool |
| --- | --- | --- | --- |
| 4.1 | SDMX to DDI-CDI | A DSD and its data, into a DDI-CDI description and a CSV file | Described in the report |
| 4.2 | DDI to SDMX, **structural metadata** | Variables, codes and concepts, into codelists, a concept scheme and a DSD | **ddi2sdmx** |
| 4.3 | DDI to SDMX, **reference metadata** | A study's documentation (title, coverage, methods...), into a metadata structure and a metadata report | ddi-c-2-sdmx-msd; **ddi2sdmx**, with a structure of its own |

The two DDI-to-SDMX use cases read the same study and write different
things. Structural metadata describe the shape of the published table;
reference metadata describe how the study was done:

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TB
  study["A DDI study<br>DDI-Codebook or DDI-L"]
  study -->|"variables, codes, concepts"| d2s["ddi2sdmx<br>section 4.2"]
  study -->|"study documentation<br>DDI-Codebook or DDI-L"| d2sref["ddi2sdmx<br>section 4.3<br>--output-msd, --output-metadata"]
  study -->|"study documentation<br>DDI-Codebook only"| msd["ddi-c-2-sdmx-msd<br>section 4.3"]
  d2s --> structure["Structural metadata<br>codelists, concept scheme, DSD<br>SDMX-ML 3.0 or 2.1, SDMX-JSON 2.0"]
  d2sref --> own["Reference metadata<br>metadata structure DDI_C_MSD<br>and a metadata report, SDMX-ML 3.0"]
  msd --> reference["Reference metadata<br>metadata structure WB:IND_MSD(1.0)<br>and a metadata report, SDMX-ML 3.0"]
  own -.->|"target"| structure
  classDef tool fill:#ccfbf1,stroke:#0f766e,color:#0f172a
  classDef other fill:#e0e7ff,stroke:#4f46e5,color:#0f172a
  class d2s,d2sref tool
  class msd other
```

---

## What ddi2sdmx follows

`ddi2sdmx` is a one-way converter for the use case of section 4.2, from
DDI-Codebook 2.5 and 2.6 and DDI-L 3.1 to 3.3. From either, it also writes
the reference metadata of section 4.3: see
[Reference metadata](#reference-metadata) below. As in that section, an
aggregate table (`nCube`) gives a DSD: its dimensions in rank order, and its
measure as `OBS_VALUE` (`--ncube`, see
[One aggregate table](../guide/convert.md#one-aggregate-table-ncube)). Each of its rules is classed with the
report's four correspondence classes, which ddi2sdmx assigns itself (table 5
does not): the code value becomes the code ID (exact),
a coded variable becomes a dimension or a coded attribute (conditional), a
temporal variable becomes `TIME_PERIOD` (transformational), and so on. The
full table, and the list of what is not mapped and why, is in
[Alignment with the UNECE report](mapping.md#alignment-with-the-unece-report).

What `ddi2sdmx` does not do yet, measured against the report:

- **The observations of a table (`locMap`, table 5).** `ddi2sdmx` writes
  the structure of an nCube, not where its cells are or their values.
- **A DDI-Codebook 2.6 schema.** None is bundled yet, so 2.6 files are read
  but cannot be checked with `--validate-input`.
- **Reference metadata on a live registry (section 4.3).** `plan --metadata`
  and `apply --metadata` publish it to FMR and the .Stat Suite, but neither
  has been tried on a live registry yet; see
  [Publish to a registry](../guide/registries.md#publish-the-reference-metadata-too).
- **The other direction (section 4.1)**, and SKOS or XKOS output
  (section 6.2).

---

## Reference metadata

Section 4.3 converts a study's documentation, the `docDscr` and `stdyDscr` of
a DDI-Codebook file, into SDMX reference metadata: a metadata structure, and a
metadata report that follows it. Two tools do it, with different structures.

### What ddi2sdmx writes

`--output-msd` and `--output-metadata` write the two messages in the same run
as the DSD ([Write reference metadata](../guide/reference-metadata.md)). The
metadata structure, `DDI_C_MSD`, is ddi2sdmx's own. It was written from the
report and the DDI-Codebook 2.5 schema, and does not reuse `WB:IND_MSD` or the
mapping of ddi-c-2-sdmx-msd. A DDI-L study is mapped onto the same structure,
so one registry structure serves both
([DDI-Lifecycle studies](../guide/reference-metadata.md#ddi-lifecycle-studies)).

It takes up the lessons of sections 4.3.5 and 4.3.7:

- **The report is checked against the structure** by the rules of section
  4.3.5, and both messages against the SDMX-ML 3.0 schema.
- **Unmapped content is listed**, not lost: `prodStmt/software`, the report's
  own example, is named in a warning.
- **Groups have names.** Each presentational group has a concept named in
  English and French, and a description giving its DDI element.
- **Translations are grouped.** An element followed by its translation gives
  one occurrence with both languages.
- **The target is real.** The metadata is attached to the Dataflow, or the
  DSD, written from the same file in the same run. The report's next steps
  ask for this link between sections 4.2 and 4.3.

| | ddi2sdmx | ddi-c-2-sdmx-msd |
| --- | --- | --- |
| Input | DDI-Codebook 2.5 and 2.6, and the StudyUnit or Group of a DDI-L 3.1 to 3.3 file | DDI-Codebook 2.5 or 1.2.2, as NADA exports it |
| Metadata structure | `DDI_C_MSD`, its own: 64 attributes, 5 of them groups | `WB:IND_MSD(1.0)`, from the World Bank: 317 attributes, 66 of them groups |
| What it covers | The documentation and the study: citation, scope, methods, access | The same, and each data file and variable |
| Target | The Dataflow or DSD of the same run | A placeholder Dataflow URN per study |
| Languages | Every language of the file that `--lang` asks for | Not described in the report |
| Other outputs | The DSD, provenance | An HTML explorer and a run report |

The variables and files are left out on purpose: they are what the DSD
describes. The report calls the question of how much variable-level
documentation belongs in reference metadata open (section 4.3.8).

### ddi-c-2-sdmx-msd

Section 4.3 and Annex A of the report describe **ddi-c-2-sdmx-msd**, a tool
by Edgardo Greising. It reads a DDI-Codebook 2.5 or 1.2.2 study, as exported
from a NADA catalogue, and writes:

- the metadata structure, `<ID>_MSD.xml`: an SDMX-ML 3.0 structure message
  based on the World Bank's `WB:IND_MSD(1.0)`, with its 317 metadata
  attributes;
- the metadata report, `<ID>_metadata_report.xml`: an SDMX-ML 3.0 generic
  metadata message with the study's documentation;
- an HTML explorer, and a report of the run.

It validates both messages against the SDMX-ML 3.0.0 schemas, and the
report against the metadata structure, before it writes them.

<figure markdown="span">
  [![The pipeline of ddi-c-2-sdmx-msd. A DDI-C study, a NADA export in DDI 2.5 or 1.2.2, goes through five steps: 1 Parse (normalise namespaces), 2 Resolve (attribute tree and DDI paths), 3 Extract (one occurrence per DDI node), 4 Serialise (two distinct SDMX-ML messages) and 5 Validate (XSD and MSD conformance). Bundled references feed steps 2 and 5: a mapping reference, a hierarchical MSD and the SDMX-ML 3.0.0 schemas. The outputs are ID_MSD.xml, ID_metadata_report.xml, and an HTML explorer with a run report.](../assets/unece/figure-4-ddi-c-to-msd.jpg){ loading=lazy width="720" }](../assets/unece/figure-4-ddi-c-to-msd.jpg)
  <figcaption>Figure 4 of the report: the DDI-Codebook to SDMX reference
  metadata conversion pipeline. © UNECE, CC BY 4.0.</figcaption>
</figure>

The report says the tool's full specification and source code are
**available from the author on request**. `ddi2sdmx` does not include it,
and this site does not redistribute it.

**Which to use.** Both read the same parts of a DDI-Codebook file. Use
ddi-c-2-sdmx-msd when your registry uses `WB:IND_MSD`, or when the reference
metadata must describe each variable. Use ddi2sdmx when the metadata should
come with the DSD it documents, in one run.

---

## The other direction: SDMX to DDI-CDI

Section 4.1 follows a researcher who gets data from an SDMX web service and
works with DDI-CDI. The structure is fetched first and turned into a DDI-CDI
description; the data follow, as SDMX-CSV, and the description is updated
for the file. `ddi2sdmx` does not go this way.

<figure markdown="span">
  [![The conversion workflow from an SDMX web service to DDI-CDI. The SDMX-ML data structure definition is transformed into a DDI-CDI dimensional data structure in JSON-LD. A query generator uses it to request the data, which come back as SDMX-ML data and are transformed into a text-based format, SDMX-CSV. A metadata translator then produces the DDI-CDI dimensional data description, updated for the text file, in JSON-LD. The CSV file and its DDI-CDI description are the two outputs.](../assets/unece/figure-2-sdmx-to-ddi-cdi.jpg){ loading=lazy width="720" }](../assets/unece/figure-2-sdmx-to-ddi-cdi.jpg)
  <figcaption>Figure 2 of the report: from an SDMX web service to DDI-CDI.
  The two outputs are highlighted in yellow. © UNECE, CC BY 4.0.</figcaption>
</figure>

---

## Credits

The report, and Figures 2 and 4 reproduced on this page, are the work of the
United Nations Economic Commission for Europe (UNECE), on behalf of the
international statistical community, under the
[CC BY 4.0 licence](https://creativecommons.org/licenses/by/4.0/). The
summaries and diagrams elsewhere on this page are `ddi2sdmx`'s own and are
not endorsed by the UNECE.
