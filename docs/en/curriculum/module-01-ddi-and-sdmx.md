---
description: >-
  Module 1 of the ddi2sdmx course: what DDI-L and SDMX each describe, the
  objects you meet in both, and what a conversion keeps.
---

# Module 1: DDI and SDMX

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Say what DDI-L describes, and name its main objects: study,
      variable, codelist, question and wave (PhysicalInstance).
    - **O2.** Say what SDMX is for, and name the parts of a structure
      message: codelist, concept scheme, Data Structure Definition (DSD)
      and dataflow.
    - **O3.** Sort the columns of a statistical table into dimensions,
      attributes and the measure.
    - **O4.** Say what a DDI-L variable becomes in SDMX, and where
      `ddi2sdmx` keeps the DDI information that SDMX has no place for.

**Prerequisites:** None

**Time:** 30 min self-paced / 45 min instructor-led.

**New in this module:** no commands yet. The words the rest of the course
uses: study, variable, codelist, PhysicalInstance, DSD, dimension, attribute,
measure, concept scheme, dataflow, provenance.

---

## 1. Two standards, two jobs

A statistical office runs a survey, then publishes figures from it. Two
standards describe the two halves of that work:

- **DDI-L** (Data Documentation Initiative, Lifecycle) describes the
  **survey**: the questions asked, the variables in the data file, the codes
  each variable takes, and how all of that changes from one wave to the next.
  Archives and survey teams use it.
- **SDMX** (Statistical Data and Metadata eXchange) describes the
  **published data**: the shape of a table of figures, so that another
  organisation's software can read it without a phone call. Eurostat, the
  IMF, the OECD and national offices exchange data this way.

The two overlap: a variable in the survey becomes a column in the published
table. `ddi2sdmx` builds the SDMX description from the DDI one, so the survey
team's work is not typed again by hand.

---

## 2. DDI-L in five objects

A DDI-L file is XML. You will meet five kinds of object in it:

| Object | What it is | In the course file `LFS.xml` |
| --- | --- | --- |
| Study (`StudyUnit`) | One survey | The Irish Labour Force Survey |
| Variable | One column of the data file | `Sex`, `Age`, `Region`... |
| Codelist | The values a coded variable takes, with their meaning | `1` Male, `2` Female |
| Question (`QuestionItem`) | The exact words put to the respondent | "What is your sex?" |
| Wave (`PhysicalInstance`) | One data file of the study, such as one year | `PI_LFS_2020` |

In `LFS.xml` they point at each other by ID: the wave lists its
variables, and each variable points at its codelist and at its question,
which is in a second file:

```mermaid
--8<-- "docs/figures/en/lfs-ddi.mmd"
```

A survey repeated every year is a **series**: one file can hold several
waves, and each wave lists the variables it contains. Module 6 deals with
them.

[DDI-L](../concepts/ddi-l.md) describes these objects in more detail.

---

## 3. SDMX: a description of the published table

SDMX packs a table's description into a **structure message**. `ddi2sdmx`
writes four kinds of artefact in it:

| Artefact | What it says | Example |
| --- | --- | --- |
| Codelist | The allowed values of a column | `CL_SEX`: `1` Male, `2` Female |
| Concept scheme | What each column means | the concept `SEX`, "Sex of person" |
| Data Structure Definition (DSD) | Which columns identify a figure, which describe it, and where the figure is | `LFS`, the Labour Force Survey's structure |
| Dataflow | A published dataset that follows the DSD | `DF_LFS` (optional) |

Every artefact has an **agency** that owns it, an ID and a version, such as
`IE_CSO:CL_SEX(1.0.0)`. A **registry** (FMR, .Stat Suite) stores them so that
others can find and reuse them.

This is the DSD `ddi2sdmx` writes for `LFS.xml` in Module 4, with every
code:

```mermaid
--8<-- "docs/figures/en/lfs-dsd.mmd"
```

[SDMX](../concepts/sdmx.md) has the rest.

---

## 4. Dimensions, attributes and the measure

Take this table of employed persons, in thousands:

| Sex | Region | Quarter | Employed | Status |
| --- | --- | --- | --- | --- |
| Female | Dublin | 2025-Q1 | 412.3 | |
| Male | Dublin | 2025-Q1 | 438.9 | |
| Female | Border | 2025-Q1 | 98.1 | provisional |

The DSD sorts its columns into three kinds:

- **Dimensions** identify one figure: sex, region and quarter. Together they
  form the **key**: `F.DUBLIN.2025-Q1` names exactly one cell. Time is a
  special dimension, `TIME_PERIOD`.
- **Attributes** describe a figure without identifying it: the status
  `provisional`. Two figures cannot differ only by an attribute.
- **The measure** is the figure itself: `OBS_VALUE`, here 412.3.

A good test for a dimension: if you remove the column, do two rows become
impossible to tell apart? Then it was a dimension.

---

## 5. From DDI-L to SDMX

`ddi2sdmx` follows the mapping in the UNECE report on DDI and SDMX
interoperability. For each DDI-L variable:

| DDI-L | SDMX |
| --- | --- |
| Variable | A concept, and a dimension or an attribute that uses it |
| Its codelist | A codelist; each code's ID is the value found in the data |
| Its label | The concept's name |
| Its question | The concept's description |
| A variable marked as time (`isTemporal`) | The `TIME_PERIOD` time dimension |
| A wave | One DSD, named after it |

By default every coded variable becomes a dimension and the rest become
attributes. You will choose better ones in Module 4.

For `LFS.xml`, with sex and region chosen as dimensions:

```mermaid
--8<-- "docs/figures/en/lfs-mapping.mmd"
```

[How the mapping works](../concepts/mapping.md) goes through it step by step.

---

## 6. What does not fit, and where it goes

DDI-L knows more about the survey than SDMX can say: who was asked (the
universe), interviewer instructions, how a variable was derived, which wave
it came from. A DSD has no place for most of it.

`ddi2sdmx` does not throw that away. It can write a **provenance** record
(PROV-O, in RDF) next to the DSD: which DDI object each SDMX artefact came
from, by which run, from which file. Module 9 shows how to query it.

---

## Exercises

!!! example "Scenario"
    You join a statistical office's dissemination team. The survey team
    sends you the DDI-L documentation of its quarterly Household Finance
    Survey and asks what the published SDMX structure will look like. Answer
    on paper; no software is needed.

**Exercise 1 (O1).** The survey team writes: "Our file has the 2024 and
2025 data files. Each has the variables HH_SIZE (a number), TENURE (owner or
renter, coded 1 and 2) and PROVINCE (coded). Each variable comes from a
question." Name the DDI-L objects this file holds, and how many waves.

??? success "Answer"
    - one **study**: the Household Finance Survey;
    - three **variables**: HH_SIZE, TENURE and PROVINCE;
    - two **codelists**: tenure and province;
    - three **questions**, one per variable;
    - two **waves** (PhysicalInstances): 2024 and 2025. The file is a series.

**Exercise 2 (O2, O3).** The team will publish this table:

| Province | Tenure | Year | Households | Quality |
| --- | --- | --- | --- | --- |
| ON | Owner | 2025 | 3 912 | A |

Sort the columns into dimensions, attributes and the measure. Which SDMX
artefacts describe the Province column?

??? success "Answer"
    - Dimensions: Province, Tenure, Year (Year is the time dimension,
      `TIME_PERIOD`).
    - Attribute: Quality.
    - Measure: Households (`OBS_VALUE`).

    The Province column is described by a codelist (the provinces), a
    concept in the concept scheme (what "province" means), and a dimension
    in the DSD that points at both.

**Exercise 3 (O4).** The variable TENURE has the label "Tenure of the
dwelling", the question "Do you own or rent this dwelling?" and the codes
`1` Owner, `2` Renter. What does each piece become in SDMX? Which piece of
the DDI documentation, mentioned in section 6, has no place in the DSD?

??? success "Answer"
    - the variable: a concept `TENURE` and a dimension (or attribute) that
      uses it;
    - the label: the concept's name, "Tenure of the dwelling";
    - the question: the concept's description;
    - the codes: a codelist `CL_TENURE` with the codes `1` and `2`, named
      Owner and Renter.

    Which households were asked (the universe), and interviewer
    instructions, have no place in the DSD. `ddi2sdmx` can record them in
    the provenance.

---

## Quiz

???+ question "Question 1 (O1): In DDI-L, what is a PhysicalInstance?"
    **A.** A printed copy of the questionnaire.

    **B.** One data file of a study, such as one wave of a series.

    **C.** A variable with a numeric value.

    **D.** The organisation that owns the study.

    ??? success "Answer"
        **B.** A series file holds one PhysicalInstance per wave, each
        listing its own variables.

???+ question "Question 2 (O2): Which SDMX artefact says which columns identify a figure?"
    **A.** The codelist.

    **B.** The concept scheme.

    **C.** The Data Structure Definition.

    **D.** The dataflow.

    ??? success "Answer"
        **C.** The DSD lists the dimensions, the attributes and the measure.
        A codelist gives the values, the concept scheme the meanings, and a
        dataflow is a dataset that follows a DSD.

???+ question "Question 3 (O3): In a table of employment by sex and region, a column says whether each figure is provisional. What is it in the DSD?"
    **A.** A dimension.

    **B.** An attribute.

    **C.** The measure.

    **D.** The time dimension.

    ??? success "Answer"
        **B.** It describes a figure without identifying it: two figures
        cannot differ only by their status.

???+ question "Question 4 (O3): A table has the columns Sex, Region, Year and Persons. Which is the measure?"
    **A.** Sex

    **B.** Region

    **C.** Year

    **D.** Persons

    ??? success "Answer"
        **D.** The measure holds the figure. Sex and Region are dimensions,
        and Year is the time dimension.

???+ question "Question 5 (O4): Where does `ddi2sdmx` put a variable's question text?"
    **A.** Nowhere: SDMX has no place for it.

    **B.** In the concept's description.

    **C.** In the codelist's name.

    **D.** In the dimension's ID.

    ??? success "Answer"
        **B.** The concept says what a column means, and the question is the
        best description of that.

???+ question "Question 6 (O4): The DDI-L file says who was asked each question (the universe). What happens to it?"
    **A.** It becomes an attribute.

    **B.** It becomes a codelist.

    **C.** The DSD has no place for it; the provenance record can keep it.

    **D.** The conversion fails.

    ??? success "Answer"
        **C.** A DSD describes the published table, not the survey. The
        provenance record links each SDMX artefact to the DDI objects it came
        from.

---

## Check yourself

- [ ] I can say what DDI-L describes and name a study, a variable, a
  codelist, a question and a wave. (O1)
- [ ] I can say what SDMX is for and name a codelist, a concept scheme, a
  DSD and a dataflow. (O2)
- [ ] I can sort a table's columns into dimensions, attributes and the
  measure. (O3)
- [ ] I can say what a DDI-L variable becomes in SDMX, and where the rest of
  the DDI information goes. (O4)

---

!!! tip "Instructor notes"
    - **Start from a real table.** Bring a table your learners know, from
      your own office's website, and sort its columns together before
      section 4. The vocabulary sticks better on familiar figures.
    - **Common confusion:** learners often take every column with codes for
      a dimension. Use the "remove the column" test from section 4: a status
      flag has codes but identifies nothing.
    - **Common confusion:** "concept" in SDMX is not "concept" in a
      questionnaire design sense. In SDMX it is simply what a column means,
      with a name and a description.
    - **Discussion:** ask who in the room writes DDI and who publishes SDMX.
      In many offices they are different teams; this tool sits between them.
