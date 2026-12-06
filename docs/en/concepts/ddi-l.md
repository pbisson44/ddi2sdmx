# DDI-L: Data Documentation Initiative — Lifecycle

## What is DDI-L?

DDI-L is a standard way to describe survey data.
It stands for **Data Documentation Initiative — Lifecycle**.
Statistical agencies use it to document what each variable means, how it was collected, and how the data is organized.

Think of it as a detailed label on a filing box:
it tells you what is inside, who created it, and how to use it.

The standard is maintained by the
[DDI Alliance](https://ddialliance.org), a group of statistical agencies and universities.

---

## Core building blocks

| Object | What it describes |
|---|---|
| `StudyUnit` | One survey or research project |
| `Variable` | One column in the data (e.g., age, employment status) |
| `CodeList` | A fixed list of allowed values (e.g., 1=Male, 2=Female) |
| `QuestionItem` | The exact question asked to the respondent |
| `PhysicalInstance` | One version of the data file (e.g., Q1 2022) |
| `DataRelationship` | Which variables are included in one dataset |
| `Group` | A series that links many StudyUnits together |

---

## How files are structured

A DDI-L file is XML.
The most common format is a **FragmentInstance** — a container that holds many objects as separate **Fragments**.
`LFS.xml`, the course's demo file, is one (`...` stands for the lines left out):

<!-- docs-test: excerpt LFS.xml -->

```xml
<FragmentInstance xmlns="ddi:instance:3_3"
    xmlns:r="ddi:reusable:3_3"
    xmlns:l="ddi:logicalproduct:3_3"
    xmlns:pi="ddi:physicalinstance:3_3">
  ...
  <Fragment>
    <l:Variable>
      <r:Agency>ie.cso</r:Agency><r:ID>V_AGE</r:ID><r:Version>1.0.0</r:Version>
      <l:VariableName><r:String xml:lang="en">Age</r:String></l:VariableName>
      ...
    </l:Variable>
  </Fragment>
  ...
  <Fragment>
    <l:CodeList>
      <r:Agency>ie.cso</r:Agency><r:ID>CL_SEX</r:ID><r:Version>1.0.0</r:Version>
      ...
    </l:CodeList>
  </Fragment>
  ...
</FragmentInstance>
```

Each Fragment holds exactly one object. The objects are not nested by meaning — they are linked by ID references.

The other common format is a **DDIInstance**, where objects sit inside schemes,
as in `tests/data/ddi33_instance.xml`, a test file of the ddi2sdmx repository:

<!-- docs-test: excerpt tests/data/ddi33_instance.xml -->

```xml
<ddi:DDIInstance xmlns:ddi="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"
    xmlns:s="ddi:studyunit:3_3" xmlns:c="ddi:conceptualcomponent:3_3"
    xmlns:d="ddi:datacollection:3_3" xmlns:l="ddi:logicalproduct:3_3"
    xmlns:pi="ddi:physicalinstance:3_3">
  ...
  <s:StudyUnit>
    ...
    <l:LogicalProduct>
      ...
      <l:CodeListScheme>
        ...
        <l:CodeList>
          ...
        </l:CodeList>
        ...
      </l:CodeListScheme>
      <l:VariableScheme>
        ...
        <l:Variable>
          <r:Agency>ca.example</r:Agency><r:ID>v-age</r:ID><r:Version>1</r:Version>
          <l:VariableName><r:String>AGE</r:String></l:VariableName>
          ...
        </l:Variable>
      </l:VariableScheme>
    </l:LogicalProduct>
    <pi:PhysicalInstance>
      ...
    </pi:PhysicalInstance>
  </s:StudyUnit>
</ddi:DDIInstance>
```

`ddi2sdmx` reads both layouts the same way.

### An example: the objects of `LFS.xml`

The Labour Force Survey file of the [course](../curriculum/index.md) holds
one wave, five variables and four codelists; its questions are in a second
file. Each arrow is a reference by ID:

```mermaid
--8<-- "docs/figures/en/lfs-ddi.mmd"
```

A dashed arrow points into the questionnaire file. `ddi2sdmx` follows it
when you give that file with `--questionnaire`.

---

## Namespaces

DDI-L uses XML namespaces to separate different parts of the standard.
The three main namespaces are:

| Prefix | URI (version 3.3) | Purpose |
|---|---|---|
| `r` | `ddi:reusable:3_3` | IDs, labels, references (shared) |
| `l` | `ddi:logicalproduct:3_3` | Variables, codelists, categories |
| `pi` | `ddi:physicalinstance:3_3` | Physical dataset descriptions |

Earlier versions (3.1, 3.2) use the same structure but different URI strings.
`ddi2sdmx` auto-detects the version so you do not need to worry about this.

DDI-L 3.1 also differs in a few element names, which `ddi2sdmx` handles:

| DDI-L 3.2 and 3.3 | DDI-L 3.1 |
|---|---|
| `l:CodeList` | `l:CodeScheme` |
| `r:CodeListReference` | `r:CodeSchemeReference` |
| `r:Value`, `r:CategoryReference` in a code | `l:Value`, `l:CategoryReference` |
| `r:ID` child element | `id` attribute |
| `r:Label/r:Content` | text directly in `r:Label` |

---

## Series files vs single-survey files

**Single-survey file**: one StudyUnit, one PhysicalInstance, all variables in one place.

**Series file**: a Group that links many StudyUnits (one per year or quarter).
Each StudyUnit has its own PhysicalInstance. DataRelationship fragments list the specific variables for each wave.

The Ireland LFS series file is a good example of a series file:
it contains 22 PhysicalInstances (one per quarter, 2020–2025) with over 9,000 variables total.

The course's `Survey_series.xml` is a small one: two waves that share
`SEX`. Converting each wave on its own gives one DSD per wave, with only
that wave's variables:

```mermaid
--8<-- "docs/figures/en/series-waves.mmd"
```

---

## Versions supported by ddi2sdmx

| DDI-L version | Status |
|---|---|
| 3.1 | Supported |
| 3.2 | Supported |
| 3.3 | Supported (primary) |

---

## Further reading

- DDI Alliance: <https://ddialliance.org>
- DDI-L 3.3 specification: <https://ddialliance.org/Specification/DDI-Lifecycle/3.3/>
