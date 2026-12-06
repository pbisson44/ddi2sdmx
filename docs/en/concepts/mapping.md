# DDI-L to SDMX Mapping

This document explains how `ddi2sdmx` turns DDI-L objects into SDMX artefacts.
It covers every step of the conversion so you can predict what the output will look like.

For the Labour Force Survey of the [course](../curriculum/index.md), with
`--dimension SEX --dimension REGION`, the result is this: each DDI-L
variable gives one SDMX component, codelist IDs are rebuilt from their
names (step 4), and the measure is added (step 8).

```mermaid
--8<-- "docs/figures/en/lfs-mapping.mmd"
```

---

## Step 1 — Detect the standard and version

`ddi2sdmx` reads the start of the file and looks for the DDI-L reusable namespace
(`ddi:reusable:3_1`, `3_2` or `3_3`) or a DDI-Codebook namespace
(`ddi:codebook:2_5` or `ddi:codebook:2_6`) to decide which reader to use. A DDI-Codebook file is read
as described in [DDI-Codebook input](#ddi-codebook-input) and then follows the
same steps from Step 4 on. Other DDI-Codebook versions, DDI-L 3.0 and SDMX-ML
files are recognised and rejected with a message naming the format.

The file is then read once, as a stream. Objects are found wherever they sit, so
both layouts work:

- **FragmentInstance** (Colectica and other registries): each object in its own
  `<Fragment>`.
- **DDIInstance**: objects nested in schemes, e.g.
  `StudyUnit/LogicalProduct/VariableScheme/Variable`.

A file that declares XML entities is refused; network access and huge trees are
disabled, and malformed XML is an error rather than being skipped.

---

## Step 2 — Parse variables

Each `Variable` is read and stored as a Python `Variable` object with these fields:

| Python field | Source in DDI-L XML |
|---|---|
| `id` | `<r:ID>` child element |
| `name` | `<l:VariableName><r:String>` |
| `label` | `<r:Label><r:Content>` in the `lang` language |
| `concept_ref` | `<r:ConceptReference><r:ID>` |
| `codelist_ref` | `<r:CodeListReference><r:ID>` |
| `question_ref` | `<r:QuestionReference><r:ID>` |
| `representation_type` | Determined by child element (see table below) |
| `question_text` | Populated from the linked `QuestionItem` text, found in the same file or in the `questionnaire_path` file |
| `concept_description` | Populated from the linked `Concept` fragment's `<r:Description>` after parsing |
| `temporal` | The `isTemporal="true"` attribute |

**Representation type detection:**

| DDI-L child element | `representation_type` value |
|---|---|
| `<r:CodeRepresentation>` | `"Code"` |
| `<r:NumericRepresentation>` | `"Numeric"` |
| `<r:DateTimeRepresentation>` | `"DateTime"` |
| (none of the above) | `"Text"` |

---

## Step 3 — Parse codelists

Each `CodeList` (DDI-L 3.2, 3.3) or `CodeScheme` (DDI-L 3.1) is read and stored
as a `CodeList` object. Variables point at it with `r:CodeListReference` or, in
3.1, `r:CodeSchemeReference`.

| Python field | Source in DDI-L XML |
|---|---|
| `id` | `<r:ID>` child element |
| `label` | `<r:Label><r:Content>` (fallback: Citation title, CodeListName) |
| `codes` | All `<l:Code>` or `<r:Code>` children. Nested codes are kept, with their parent |

Each `Code` object has:

| Python field | Source in DDI-L XML |
|---|---|
| `value` | `codeValue` attribute, or `value` attribute, or `<r:Value>` (`<l:Value>` in 3.1) |
| `label` | Human-readable label from the dereferenced `Category` fragment (`<r:Label><r:Content>`); falls back to the raw `<r:CategoryReference><r:ID>` text, then `value` |
| `sdmx_name` | `CategoryName` from the `Category` fragment (e.g. `C30`). Kept, but not the SDMX code ID: see step 7 |

---

## Step 4 — Build SDMX IDs

DDI-L names are free-form strings. SDMX has two kinds of ID, with different rules:

| Kind | Used for | Rule |
|---|---|---|
| NCName ID | Concepts, dimensions, attributes, codelists, the DSD | Letters, digits, `_` and `-`; must start with a letter |
| Code ID | Codes inside a codelist | Letters, digits and `_ @ $ -`; may start with a digit |

`sdmx_id()` makes NCName IDs for concepts and components:

1. Replace every character that is not `A-Z`, `a-z`, `0-9`, `_` or `-` with `_`.
2. Collapse repeated underscores and strip them from both ends.
3. If the result does not start with a letter, add the prefix `X_`.
4. Convert to uppercase.

`code_id()` makes code IDs. It keeps valid characters exactly as they are,
including case and leading digits, so the IDs match the values in the data.
Only characters outside `[A-Za-z0-9_@$-]` become `_`.

Examples:

| Input | `sdmx_id()` | `code_id()` |
|---|---|---|
| `"Born in UK"` | `"BORN_IN_UK"` | `"Born_in_UK"` |
| `"age-group"` | `"AGE-GROUP"` | `"age-group"` |
| `"123start"` | `"X_123START"` | `"123start"` |
| `"1"` | `"X_1"` | `"1"` |

Codelist IDs are `CL_` plus the cleaned codelist name, e.g. `CL_EMPLOYMENT_STATUS`.

**Unique IDs.** When two different things clean to the same ID, the second gets
`_2`, the third `_3`, and so on. IDs are unique within each scope: the concepts,
the codelists, the codes inside one codelist, and the DSD components.
`OBS_VALUE` and `TIME_PERIOD` are reserved.

**Merging.** Codelists with the same name and the same codes are written once.
Variables with the same name, representation and codelist become one component.
This is common in series files, where the same question is asked every quarter.

---

## Step 5 — Assign variables to dimensions or attributes

By default every coded variable becomes a dimension and every other variable
becomes an attribute:

| `representation_type` | SDMX component | Representation |
|---|---|---|
| `"Code"` (with a known codelist) | `Dimension` | `Enumeration` of the codelist |
| `"Code"` (codelist not found) | `Attribute` | `TextFormat textType="String"` |
| `"Numeric"` | `Attribute` | `TextFormat textType="Decimal"` |
| `"DateTime"` | `Attribute` | `TextFormat textType="DateTime"` |
| `"Text"` | `Attribute` | `TextFormat textType="String"` |

Dimensions are numbered from position 1 in the order the variables appear.

A survey file often has many coded variables, and a DSD with hundreds of dimensions
is not usable. If more than 15 dimensions are chosen automatically, `ddi2sdmx`
warns you. Choose the dimensions yourself:

```bash
ddi2sdmx convert --physical LFS.xml --dimension SEX --dimension REGION
```

```python
from ddi2sdmx import convert

result = convert("LFS.xml", dimensions=["SEX", "REGION"])
```

Names match the DDI-L variable name or the SDMX ID, ignoring case. Every other
variable becomes an attribute; coded attributes keep their codelist. An unknown
name is an error.

A temporal variable (`isTemporal="true"` in DDI-L, `temporal="Y"` in
DDI-Codebook) becomes the `TIME_PERIOD` time dimension, unless you name it with
`--dimension`. Only the first temporal variable can; its codelist is left out,
since SDMX time periods are not codes. Without one, add `--time-dimension` (or
`time_dimension=True`) to add a `TIME_PERIOD` time dimension.

---

## Step 6 — Build ConceptScheme

One `ConceptScheme` is created per DSD, with ID `CS_{dsd_id}`.
Each component (dimension or attribute) gets one `Concept` entry, plus
`OBS_VALUE` and, if there is one, `TIME_PERIOD`: named after the temporal
variable, or "Time period" when `--time-dimension` added it.

| Concept field | Source |
|---|---|
| `id` | The component ID from step 4 |
| `Name` | `variable.label` (or `variable.name` if label is empty) |
| `Description` | The linked question text, from the same file or the questionnaire; otherwise `variable.concept_description` from the linked Concept fragment; omitted if neither is set |

**Languages.** `lang` can be one language or several (`--lang en --lang fr`).
Every name and description is written once for each requested language the DDI-L
file has text for, in the order requested. `en` matches `en-IE`, `en-CA` and so
on. An item with no text in any requested language keeps the text it has, tagged
with its real language, so English is never labelled as French. IDs never depend
on the language: they come from variable and category names and from the first
label in the file.

---

## Step 7 — Build Codelists

Each codelist used by a component becomes one SDMX `Codelist`. Codelists no
variable uses are left out.

| SDMX field | Source |
|---|---|
| `id` | `CL_` + cleaned `codelist.label`, made unique (step 4) |
| `agencyID` | Resolved agency (see step 8) |
| `version` | `"1.0.0"` (default) |
| `Name` | `codelist.label` |

Each code inside:

| SDMX field | Source |
|---|---|
| `id` | `code_id(code.value)`: the value the data holds, never the Category's name |
| `Name` | `code.label` (resolved from the `Category`), in each language |
| `Parent` | The parent code's ID, for codes nested in a hierarchical codelist |

---

## Step 8 — Build DataStructure

The DataStructure (`DSD`) is the final artefact.
Its `<com:Name>` comes from the `PhysicalInstance`'s `r:Citation/r:Title` (e.g. `"Q3 2022 LFS"`).
The `agencyID` comes from the `PhysicalInstance`'s `agency` attribute or `r:Agency` element,
unless the caller explicitly passes a different `agency_id`.
It contains:

**DimensionList**: one `<str:Dimension>` per dimension, then the optional `<str:TimeDimension>`.
Each dimension references a Concept and either a Codelist or a text format.

**AttributeList**: one `<str:Attribute>` per attribute, with `usage="optional"`.
Each attribute references a Concept, has a representation, and is attached to the
observation (`<str:AttributeRelationship><str:Observation/>`), because survey
variables describe each unit.

**MeasureList**: one `<str:Measure>` with `id="OBS_VALUE"`.

The message header has a unique `ID` and the real preparation time.

**One wave of a series.** With `--physical-instance`, only the variables listed by
that PhysicalInstance's DataRelationships are used, and the wave's title names
the DSD and gives its default ID (from the first title in the file, whatever the
language).

**Dataflow (optional).** With `--dataflow`, a `<str:Dataflow>` (ID `DF_{dsd_id}`
unless `--dataflow-id` is given) is added. It has the DSD's names and a
`<str:Structure>` URN pointing at the DSD. All artefacts share the version from
`--artefact-version` (default `1.0.0`).

---

## Step 9 — Write the chosen format

Everything above is decided once, in a format-neutral message. `--format`
chooses how it is written: SDMX-ML 3.0 (default), SDMX-ML 2.1 or SDMX-JSON 2.0.
The content is the same in all three; only the layout differs. In SDMX-ML 2.1,
references are `Ref` elements, the measure is the `PrimaryMeasure` `OBS_VALUE`,
and attributes are `Conditional` and attached to it. In SDMX-JSON, each name is a
`name` (primary language) plus `names` (every language, tags in lower case).

---

## Step 10 — Validate (optional)

With `--validate` or `validate=True`, three checks run, and any problem raises
`Ddi2SdmxError`:

1. **Information-model rules** (`ddi2sdmx.rules`), on the content before it is
   written, so every output format gets them. Each rule has a stable ID that
   appears in messages:

   | Rule | Requires |
   | --- | --- |
   | `IM-ID` | Agency, artefact, component, concept and code IDs follow the SDMX ID types |
   | `IM-VERSION` | Versions are semantic (`1.0.0`) or legacy (`1.0`) |
   | `IM-DSD-DIMENSION` | A data structure has at least one dimension |
   | `IM-UNIQUE` | Components, concepts, codelists and codes are unique |
   | `IM-REF-CONCEPT` | Every component's concept is in the concept scheme |
   | `IM-REF-CODELIST` | Every coded component's codelist is in the message, non-empty for dimensions; uncoded ones have an SDMX text type |
   | `IM-HIERARCHY` | Parent codes exist in the same codelist, with no cycle |
   | `IM-NAME` | Every artefact and item has a non-empty name, one per language |
   | `IM-LANGUAGE` | Language tags are BCP 47 |

2. **The official schema of the format**, bundled with `ddi2sdmx` (SDMX-ML
   3.0.0 or 2.1 XSD, or the SDMX-JSON 2.0.0 JSON Schema), then duplicate IDs and
   concept, codelist and Dataflow references that do not resolve, read back from
   the written message.

3. **`sdmx1`**, if installed: SDMX-ML output must also load with
   `sdmx.read_sdmx()`.

**Checked against FMR.** `tests/test_live_fmr.py`, run against a real Fusion
Metadata Registry, submits every fixture validated this way (FMR must accept
it), and messages broken so that `IM-REF-CODELIST` or `IM-REF-CONCEPT` catch
them (FMR must refuse them too).

**The input, too.** With `--validate-input` (`validate_input=True`), the DDI
file must first pass the DDI Alliance's schema for its version, bundled with
`ddi2sdmx`: DDI-L 3.1, 3.2 and 3.3 from the `ddi-l_3` repository (tags `DDI_3.1`,
`DDI_3.2`, `DDI_3.3`) and DDI-Codebook 2.5.1 from `ddi-c_2`, under CC BY 4.0
(`schemas/DDI-LICENSE.txt`). The bundled examples pass. No DDI-Codebook 2.6
schema is bundled yet, so this option refuses a 2.6 file rather than check it
against the 2.5 schema. Without the option,
`ddi2sdmx` reads what it needs even from files that break the schema
elsewhere, such as a DDI file that gives an SDMX agency ID (`IE_CSO`) where
DDI wants a reversed domain name (`ie.cso`).

---

## DDI-Codebook input

A DDI-Codebook 2.5 or 2.6 `codeBook` maps to the same model as DDI-L:

| DDI-Codebook 2.5, 2.6 | Becomes |
| --- | --- |
| `dataDscr/var` (`@ID`, `@name`, `labl`) | a variable (`@name` is the name used with `--dimension`) |
| `var/catgry` (`catValu`, `labl`) | its codelist, one code per category; missing-value categories are kept |
| `var/qstn/qstnLit` | its question text, used as the concept description |
| `var/varFormat` | `numeric` → Decimal, `character` → String, `@category="date"` → DateTime |
| `var/@temporal="Y"` | the `TIME_PERIOD` time dimension (step 5) |
| `fileDscr` (with `var/@files`) | a wave, usable with `--physical-instance` |
| `stdyDscr/citation/titlStmt` (`titl`, `parTitl`, `IDNo/@agency`) | study title and agency |
| `dataDscr/nCube` (`@ID`, `@name`, `labl`) | an aggregate table, usable with `--ncube`: the ID and name of its DSD |
| `nCube/dmns` (`@varRef`, `@rank`) | the dimensions of that DSD, in rank order |
| `nCube/measure/@varRef` | the name and description of `OBS_VALUE` |
| `measure/@measUnit`, `@aggrMeth`, `@scale` | the attributes `UNIT_MEASURE`, `AGGR_METH` and `UNIT_MULT` |

Texts keep their `xml:lang`; untagged text takes the language of the nearest
ancestor that has one (usually `codeBook`). A file without `fileDscr` is one
wave holding every variable. With `--ncube`, the DSD holds the table's
variables only; see [One aggregate table](../guide/convert.md#one-aggregate-table-ncube).

---

## Alignment with the UNECE report

The [UNECE report](unece-report.md) *Towards practical interoperability of
SDMx and DDI for data integration* (November 2026) recommends mapping one use case at a time,
classifying each correspondence as exact, partial, conditional or
transformational, and writing down what does not map (its section 2.5).
ddi2sdmx serves the use case of its section 4.2: DDI to an SDMX data structure,
one way, with no round trip. The table below follows its table 5 (DDI-Codebook)
and the same rules for DDI-L. The classes are ddi2sdmx's own: the report
names the four classes as a method, but table 5 does not assign them.

| DDI | SDMX | Correspondence | Notes |
| --- | --- | --- | --- |
| Code value (`r:Value`, `catValu`) | Code ID | Exact | The key value the data holds |
| Category label (`labl`) | Code name | Exact | DDI keeps codes and categories apart; an SDMX code holds both (section 4.1) |
| Code nesting | Code parent | Exact | |
| Variable name and label (`var/labl`) | Component ID and its concept's name | Partial | One concept per component: SDMX has no variable, so a DDI Concept lends only its description (section 7 asks for SDMX concepts defined apart from dimensions) |
| Coded variable | Dimension, or coded attribute | Conditional | Every coded variable is a dimension unless you choose them |
| Variable representation | Text format (Decimal, DateTime, String) | Exact | For uncoded components |
| Temporal variable (`isTemporal`, `var/@temporal`) | Time dimension `TIME_PERIOD` | Transformational | Unless you name it as a dimension. Its values must become SDMX time periods in the data (quarter `3` of 2024 is `2024-Q3`) |
| Question text, else Concept description | Concept description | Partial | |
| PhysicalInstance, `fileDscr` | The variables used, the DSD's name | Conditional | With `--physical-instance` |
| Agency | Agency of every artefact | Exact | Unless `--agency` is given |
| (none, for microdata) | Measure `OBS_VALUE` | | DDI microdata have no measure: one generic measure |
| `nCube` | DSD, named after its `labl` | Partial | With `--ncube`, one table gives one DSD. The report gives a GroupDimensionDescriptor, and `labl` as a title attribute |
| `nCube/dmns`, by `@rank` | Dimensions, in that order (the key) | Exact | A temporal variable becomes `TIME_PERIOD` |
| `nCube/measure/@varRef` | Measure `OBS_VALUE`, named after the variable | Partial | The report gives a MeasureDimension. Only the first measure is used |
| `measure/@measUnit` | Attribute `UNIT_MEASURE` (SDMX concept), one code | Partial | The unit's text becomes a local code, not a code of an SDMX unit list |
| `measure/@aggrMeth` | Attribute `AGGR_METH`, one code | Exact | Not in table 5: ddi2sdmx's own |
| `measure/@scale` | Attribute `UNIT_MULT` (SDMX concept and codes) | Transformational | Not in table 5. A power of ten only: `thousands` becomes `3` |

Not mapped, and why:

- **Where a table's cells are (`locMap`, `dataItem`, `CubeCoord`,
  `physLoc`).** They place each observation in a data file; a structure
  holds no observations.
- **`nCube/universe`, `purpose`, `anlysUnit`, and groups of tables
  (`nCubeGrp`).** They describe a table rather than structure it. Table 5
  gives `anlysUnit` as a unit attribute, but it is the unit of analysis
  (persons, households), not the unit the measure is counted in.
- **A table's second and later measures.** A DSD made here has one measure;
  a warning names the others. Table 5 notes that several measures depend on
  how the cells are stored.
- **The Category name (`CategoryName`).** It names what a code means, not the
  code, so it is not the code's ID.
- **`isGeographic`, `var/@geog`.** A coded geographic variable is already a
  dimension by default; no other role is written.
- **The study's time period (`timePrd`) when no variable is temporal.** A
  structure holds no observations: the period goes in the data.
- **External category sets (`stdCatgry`).** Point at the external codelist
  with [reuse](../guide/reuse.md) or [mapping rules](../guide/mapping-rules.md).
- **The study documentation (`docDscr`, `stdyDscr`).** It is reference
  metadata (section 4.3), not structure, so it is not in the DSD. ddi2sdmx
  writes it apart, with `--output-msd` and `--output-metadata`
  ([Write reference metadata](../guide/reference-metadata.md)).
- **SDMX to DDI-CDI (section 4.1) and SKOS or XKOS (section 6.2).** The other
  direction, and other vocabularies.

---

## Example: one variable through the pipeline

**DDI-L input:** the variable `SEX` in `LFS.xml`.

<!-- docs-test: excerpt LFS.xml -->

```xml
<l:Variable>
  <r:Agency>ie.cso</r:Agency><r:ID>V_SEX</r:ID><r:Version>1.0.0</r:Version>
  <l:VariableName><r:String xml:lang="en">Sex</r:String></l:VariableName>
  <r:QuestionReference>...<r:ID>Q_SEX</r:ID>...</r:QuestionReference>
  <l:VariableRepresentation>
    <r:CodeRepresentation><r:CodeListReference>...<r:ID>CL_SEX</r:ID>...</r:CodeListReference></r:CodeRepresentation>
  </l:VariableRepresentation>
</l:Variable>
```

**Intermediate Python object** (step 2):

```python
from pathlib import Path

from ddi2sdmx.frontends import read_document

fmt, doc = read_document(Path("LFS.xml"), lang="en")
sex = next(v for v in doc.variables if v.name == "Sex")
print(sex)
```

Expected output:

```text
Variable(id='V_SEX', name='Sex', label='Sex', concept_ref=None, codelist_ref='CL_SEX', question_ref='Q_SEX', representation_type='Code', ...)
```

The variable has no `r:Label`, so its label is its name. Its question text is
filled in later, by `convert()`, from the questionnaire.

**SDMX output (Concept):** in `LFS_DSD.xml`, which `ddi2sdmx demo` writes from
`LFS.xml` with the questions of `Ireland_LabourSurvey.xml` and the agency
`IE_CSO`. The concept takes its name from the label and its description from
the question (step 6).

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:Concept id="SEX">
  <com:Name xml:lang="en">Sex</com:Name>
  <com:Description xml:lang="en">What is your sex? Male or Female.</com:Description>
</str:Concept>
```

**SDMX output (Dimension):** every coded variable is a dimension, in file
order, and `EMPLOYMENT_STATUS` comes first, so `SEX` is second (step 5).

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:Dimension id="SEX" position="2">
  <str:ConceptIdentity>urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_DSD_LFS_DEMO(1.0.0).SEX</str:ConceptIdentity>
  <str:LocalRepresentation>
    <str:Enumeration>urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)</str:Enumeration>
  </str:LocalRepresentation>
</str:Dimension>
```

---

## Provenance output

The provenance file and its queries are described in the guide: [Provenance](../guide/provenance.md).
