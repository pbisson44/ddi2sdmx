# SDMX: Statistical Data and Metadata eXchange

## What is SDMX?

SDMX is a standard for sharing statistical data between organisations.
It stands for **Statistical Data and Metadata eXchange**.
Eurostat, the World Bank, the IMF, and national statistical offices all use it.

SDMX defines both a **data format** (how to package numbers) and a **metadata format** (how to describe what those numbers mean).
`ddi2sdmx` produces the metadata part — specifically a **Data Structure Definition (DSD)**.

---

## What is a DSD?

A Data Structure Definition describes the shape of a dataset:

- Which **dimensions** identify a row (e.g., country, year, age group).
- Which **attributes** add context to a row or value (e.g., unit, status).
- What **measure** holds the actual number.
- Which **code lists** define the allowed values for each dimension.

Think of a DSD as the header row and legend for a statistical table.
Without it, a column of numbers has no meaning.

Here is the DSD `ddi2sdmx` writes for the course's Labour Force Survey,
with sex and region as dimensions, and every code of its codelists:

```mermaid
--8<-- "docs/figures/en/lfs-dsd.mmd"
```

---

## SDMX versions

| Version | Notes |
|---|---|
| SDMX 2.1 | Widely deployed; uses `<str:PrimaryMeasure>` |
| SDMX 3.0 | Current; uses `<str:Measure>`; cleaner URN references |

`ddi2sdmx` produces **SDMX 3.0** XML.

---

## Key artefacts produced by ddi2sdmx

The examples below are excerpts of `LFS_DSD.xml`, the DSD that
`ddi2sdmx demo` writes for the course's Labour Force Survey (`...` stands
for the lines left out).

### ConceptScheme

A list of concepts — the abstract ideas behind dimensions and attributes.
Example: the concept `AGE` is the idea of a person's age, independent of how it is coded.

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:ConceptScheme id="CS_DSD_LFS_DEMO" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Concepts for DSD_LFS_DEMO</com:Name>
  ...
  <str:Concept id="AGE">
    <com:Name xml:lang="en">Age</com:Name>
    <com:Description xml:lang="en">How old are you? Please give your age in completed years.</com:Description>
  </str:Concept>
  ...
</str:ConceptScheme>
```

`<com:Description>` is populated when the variable has question text (from the same file or a questionnaire file)
or a description from a linked DDI-L `Concept` fragment. It is omitted when neither is available.

### Codelist

A fixed list of allowed values for a coded dimension.

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:Codelist id="CL_SEX" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Sex</com:Name>
  <str:Code id="1">
    <com:Name xml:lang="en">Male</com:Name>
  </str:Code>
  <str:Code id="2">
    <com:Name xml:lang="en">Female</com:Name>
  </str:Code>
</str:Codelist>
```

### DataStructure

The DSD itself — wires together concepts, codelists, and the measure.

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:DataStructure id="DSD_LFS_DEMO" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Ireland Labour Force Survey 2020</com:Name>
  <str:DataStructureComponents>
    <str:DimensionList id="DimensionDescriptor">
      ...
      <str:Dimension id="SEX" position="2">
        <str:ConceptIdentity>urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_DSD_LFS_DEMO(1.0.0).SEX</str:ConceptIdentity>
        <str:LocalRepresentation>
          <str:Enumeration>urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)</str:Enumeration>
        </str:LocalRepresentation>
      </str:Dimension>
      ...
    </str:DimensionList>
    <str:AttributeList id="AttributeDescriptor">
      ...
    </str:AttributeList>
    <str:MeasureList id="MeasureDescriptor">
      <str:Measure id="OBS_VALUE">
        <str:ConceptIdentity>urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_DSD_LFS_DEMO(1.0.0).OBS_VALUE</str:ConceptIdentity>
      </str:Measure>
    </str:MeasureList>
  </str:DataStructureComponents>
</str:DataStructure>
```

---

## Namespaces used by ddi2sdmx output

| Prefix | URI | Purpose |
|---|---|---|
| `str` | `http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure` | Structural artefacts |
| `com` | `http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common` | Shared elements (Name, Description) |
| `mes` | `http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message` | Message envelope |

---

## Validation

`--validate` (or `validate=True`) checks the output in three ways:

1. Against the official SDMX-ML 3.0.0 XML Schema, which ships with `ddi2sdmx`.
2. For duplicate IDs, and for concept and codelist references that point nowhere.
3. If the optional `sdmx1` package is installed (`pip install 'ddi2sdmx[validate]'`),
   by loading it with `sdmx.read_sdmx()`.

Any problem raises `Ddi2SdmxError` with the first errors found.

```bash
ddi2sdmx convert --physical LFS.xml --validate
```

---

## Further reading

- SDMX standard: <https://sdmx.org>
- SDMX 3.0 specification: <https://sdmx.org/?page_id=5008>
