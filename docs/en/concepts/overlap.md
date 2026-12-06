# DDI-L and SDMX: Where They Overlap

## Two standards, one goal

Both DDI-L and SDMX describe statistical data.
They do it from different angles:

- **DDI-L** is designed for **survey metadata** — questionnaires, variables, codelists, physical files.
  It is rich in context: it stores the question that was asked, the concept behind a variable, and how the data was collected.

- **SDMX** is designed for **data exchange** — sharing numbers between statistical agencies in a standard, machine-readable way.
  It focuses on structure: dimensions, attributes, measures, and codelists.

`ddi2sdmx` bridges the two by converting DDI-L metadata into an SDMX Data Structure Definition (DSD).

---

## Concept mapping

The table below shows how DDI-L objects map to SDMX artefacts.

| DDI-L object | Maps to | SDMX artefact | Notes |
|---|---|---|---|
| `Variable` (coded) | → | `Dimension` | Variable has a `CodeListReference` |
| `Variable` (numeric) | → | `Attribute` | No codelist; numeric value |
| `Variable` (text) | → | `Attribute` | Free-text value |
| `CodeList` | → | `Codelist` | Codes become `<str:Code>` elements |
| `Code.value` | → | `Code id` | The machine-readable key |
| `Code.label` | → | `Code Name` | Human-readable label |
| `Variable.concept_ref` | → | `Concept` in `ConceptScheme` | Abstract idea behind the dimension |
| `Variable.label` | → | `Concept Name` | Label becomes the concept name |
| `Variable.question_text` / `Variable.concept_description` | → | `Concept Description` | Question text or dereferenced concept definition |
| `Variable.name` | → | Dimension/Attribute `id` | Short machine-readable ID |
| `PhysicalInstance` | → | One `DataStructure` | One DSD per wave or one combined; `r:Citation/r:Title` becomes the DSD name |
| `StudyUnit` | → | DSD `id` prefix | Source agency context |

---

## What DDI-L has that SDMX does not

DDI-L is more detailed about the **research process**:

- The exact question asked (`QuestionItem`)
- Instructions given to the interviewer
- Universe of people who were asked
- Concept scheme hierarchy
- Data collection method
- Dates and geographic coverage at the variable level

SDMX does not carry this information.
When `ddi2sdmx` converts a DDI-L file, this context is preserved in the **PROV-O provenance graph** (Turtle file), not in the SDMX DSD.

---

## What SDMX has that DDI-L does not

SDMX is stronger at describing **data exchange**:

- Time series structure and periodicity
- Constraint artefacts (which codes are valid for which dimension combination)
- Data flows and data providers
- Version and agency metadata at the artefact level

These SDMX features are outside the scope of `ddi2sdmx` conversion.
The package produces a DSD; adding constraints or data flows requires additional tooling.

---

## Shared concepts

Both standards share these ideas, even if the names differ:

| Concept | DDI-L name | SDMX name |
|---|---|---|
| A variable that groups data | `Variable` with `CodeList` | `Dimension` |
| A fixed set of codes | `CodeList` | `Codelist` |
| A human-readable name | `Label > Content` | `Name` element |
| A machine-readable ID | `r:ID` | `id` attribute |
| The agency that owns it | `r:Agency` | `agencyID` attribute |
| Version of the artefact | `r:Version` | `version` attribute |

---

## Why convert at all?

DDI-L files are well-suited for **archiving** and **documentation**.
SDMX files are well-suited for **publishing** and **machine consumption**.

Converting a DDI-L survey into an SDMX DSD lets you:

1. Publish metadata to SDMX registries (e.g., Eurostat, national portals).
2. Use standard SDMX tools to browse, search, or validate the structure.
3. Combine data from multiple sources that share the same DSD.
4. Generate data dissemination files that reference a known DSD.
