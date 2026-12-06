---
description: >-
  Module 4 of the ddi2sdmx course: convert a DDI-L file to a validated SDMX
  structure, choose its dimensions, and do the same from Python.
---

# Module 4: Your first conversion

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Convert a DDI-L file to an SDMX structure with
      `ddi2sdmx convert --physical` and name the output file with
      `--output-sdmx`.
    - **O2.** Choose the dimensions with `--dimension`, and say what becomes
      of the other variables.
    - **O3.** Set the owning agency with `--agency`, and link the question
      text with `--questionnaire`.
    - **O4.** Check the output with `--validate` and read the conversion
      summary.
    - **O5.** Run the same conversion from Python with `convert()` and read
      `result.stats`.

**Prerequisites:** [Module 3](module-03-inspect.md)

**Time:** 30 min self-paced / 45 min instructor-led.

**New in this module:** `ddi2sdmx convert`, `--physical`, `--output-sdmx`,
`--dimension`, `--agency`, `--questionnaire`, `--validate`, `convert()`,
`ConversionResult.stats`

---

## 1. What a conversion writes

In [Module 3](module-03-inspect.md) you looked inside `LFS.xml`, the Irish
Labour Force Survey file: five variables, four of them coded. A conversion
turns that description into an SDMX **structure message**, one XML file that
holds three kinds of artefact:

- a **codelist** for each coded variable: `CL_SEX`, `CL_REGION`...;
- a **concept scheme** with one concept per variable: what each column means;
- the **Data Structure Definition** (DSD): which concepts are dimensions,
  which are attributes, and the measure, `OBS_VALUE`.

A registry such as FMR or .Stat Suite reads that file. So does any SDMX tool:
the DSD tells it what a dataset of this survey must look like.

---

## 2. Convert with the defaults

Work in the folder where you ran `ddi2sdmx demo --with-inputs` in
[Module 2](module-02-install.md). Give the DDI file with `--physical` and the
output file with `--output-sdmx`:

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
```

The summary matches what `inspect` showed: every coded variable became a
dimension (4), and the one uncoded variable, `Age`, became an attribute.

Without `--output-sdmx`, the XML goes to the terminal (standard output), so
you can pipe it to another program. The summary goes to standard error, so it
never mixes with the XML.

The DSD's ID is the file name without `.xml`: `LFS`. Set another with
`--dsd-id`.

---

## 3. Choose the dimensions

Dimensions are the columns that identify one row of the data: together they
form the **key**. A survey can have hundreds of coded variables, and a key
made of all of them is unusable. Name the ones you want with `--dimension`,
once for each:

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 0
```

Every other variable becomes an **attribute**: a value that describes an
observation without identifying it. Coded attributes keep their codelist,
which is why there are still four codelists.

Each variable has become one component:

```mermaid
--8<-- "docs/figures/en/lfs-mapping.mmd"
```

Use the names `inspect` printed in the NAME column. Case and spaces do not
matter: `SEX`, `Sex` and `sex` are the same variable, and `"Employment
Status"` and `EMPLOYMENT_STATUS` too. An unknown name stops the conversion:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SALARY
Unknown dimension variable(s): SALARY. Use the DDI-L variable names.
```

See [Convert a study](../guide/convert.md) for every way to choose them.

---

## 4. The agency and the questions

Every SDMX artefact belongs to an **agency**, the organisation that maintains
it. Without `--agency`, `ddi2sdmx` takes the agency the DDI-L file names
(`ie.cso` in `LFS.xml`), and writes the placeholder `AGENCY` only when the
file names none; a registry would refuse that placeholder. Give `--agency` to
set it yourself. DDI and SDMX write agency IDs differently: DDI uses a
reversed domain name, such as `ie.cso`, and SDMX an ID such as `IE_CSO`, the
Irish Central Statistics Office. Give `--agency` too when the file names the
survey team rather than the office.

A DDI-L study often keeps its questions in a separate file. Give it with
`--questionnaire`, and each variable's question text is written into its
concept's description:

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION \
    --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Three of the five variables have a question in `Ireland_LabourSurvey.xml`:
employment status, sex and age.

---

## 5. Validate the output

`--validate` checks the file before it is written:

- against the official SDMX-ML 3.0 schema;
- for duplicate IDs and SDMX ID rules;
- that every reference points at something in the file or a known registry.

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION \
    --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

A failure prints what is wrong and exits with a non-zero code, so a script
or a CI job stops there. [Exit codes](../reference/exit-codes.md) lists them.

Here is the heart of the file you wrote, the DSD, cut short:

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:DataStructure id="LFS" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Ireland Labour Force Survey 2020</com:Name>
  <str:DataStructureComponents>
    <str:DimensionList id="DimensionDescriptor">
      <str:Dimension id="SEX" position="1">
        <str:ConceptIdentity>urn:sdmx:...Concept=IE_CSO:CS_LFS(1.0.0).SEX</str:ConceptIdentity>
        <str:LocalRepresentation>
          <str:Enumeration>urn:sdmx:...Codelist=IE_CSO:CL_SEX(1.0.0)</str:Enumeration>
        </str:LocalRepresentation>
      </str:Dimension>
      <str:Dimension id="REGION" position="2">...</str:Dimension>
    </str:DimensionList>
    <str:AttributeList id="AttributeDescriptor">
      <str:Attribute id="EMPLOYMENT_STATUS" usage="optional">...</str:Attribute>
      <str:Attribute id="AGE" usage="optional">...</str:Attribute>
      <str:Attribute id="EDUCATION_LEVEL" usage="optional">...</str:Attribute>
    </str:AttributeList>
    <str:MeasureList id="MeasureDescriptor">
      <str:Measure id="OBS_VALUE">...</str:Measure>
    </str:MeasureList>
  </str:DataStructureComponents>
</str:DataStructure>
```

---

## 6. The same conversion from Python

Every command has a Python equivalent. `convert()` takes the same settings,
with Python names, and returns a `ConversionResult`:

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",
    agency_id="IE_CSO",
    dimensions=["SEX", "REGION"],
    output_sdmx="LFS_DSD.xml",
    validate=True,
)
print(result.stats)
```

Expected output:

```text
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

`result.stats` holds the counts as numbers too, for a script to check:

```python
print(result.stats.n_dimensions, result.stats.n_attributes)
```

Expected output:

```text
2 3
```

A failure raises `Ddi2SdmxError` instead of exiting. The result also keeps
the SDMX document itself, in `result.sdmx_bytes`. The
[`convert` reference](../reference/api/convert.md) lists every argument.

---

## Exercises

!!! example "Scenario"
    The Central Statistics Office wants to publish employment figures by
    sex. Its dissemination team asks you for an SDMX structure of the Labour
    Force Survey with two dimensions, employment status and sex, owned by
    `IE_CSO`, with the question text, and checked before it reaches the
    registry.

**Exercise 1 (O1, O2).** Convert `LFS.xml` to `LFS_EMP.xml` with
`EMPLOYMENT_STATUS` and `SEX` as the only dimensions. How many attributes
does the summary report, and which variables are they?

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_EMP.xml \
        --dimension EMPLOYMENT_STATUS --dimension SEX

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 5
    Codelists      : 4
    Dimensions     : 2
    Attributes     : 3
    Questions linked: 0
    ```

    Three attributes: `AGE`, `REGION` and `EDUCATION_LEVEL`, every variable
    that is not a dimension.

**Exercise 2 (O3, O4).** Run the conversion of Exercise 1 again, owned by
`IE_CSO`, with the questions from `Ireland_LabourSurvey.xml`, and validated.
Which two lines of the output tell you the dissemination team's last two
wishes were met?

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_EMP.xml \
        --dimension EMPLOYMENT_STATUS --dimension SEX \
        --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml --validate
    SDMX validation passed.

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 5
    Codelists      : 4
    Dimensions     : 2
    Attributes     : 3
    Questions linked: 3
    ```

    `Questions linked: 3` shows the question text was found for three
    variables, and `SDMX validation passed.` shows the file was checked. The
    agency does not show in the summary: it is in the file, as
    `agencyID="IE_CSO"` on every artefact.

**Exercise 3 (O5).** Do Exercise 2 from Python, and print only the number of
dimensions and the number of questions linked.

??? success "Answer"
    ```python
    from ddi2sdmx import convert

    result = convert(
        "LFS.xml",
        questionnaire_path="Ireland_LabourSurvey.xml",
        agency_id="IE_CSO",
        dimensions=["EMPLOYMENT_STATUS", "SEX"],
        output_sdmx="LFS_EMP.xml",
        validate=True,
    )
    print(result.stats.n_dimensions, result.stats.n_questions_linked)
    ```

    Expected output:

    ```text
    2 3
    ```

---

## Quiz

???+ question "Question 1 (O1): You run `ddi2sdmx convert --physical LFS.xml` with no `--output-sdmx`. Where does the SDMX go?"
    **A.** To `LFS_DSD.xml`, next to the input.

    **B.** To the terminal (standard output).

    **C.** Nowhere: the command only prints the summary.

    **D.** To `LFS.sdmx.xml`.

    ??? success "Answer"
        **B.** Without `--output-sdmx` the XML goes to standard output, so you
        can pipe it. The summary goes to standard error and does not mix
        with it.

???+ question "Question 2 (O2): `LFS.xml` has five variables. You convert it with `--dimension SEX` only. How many attributes does the DSD have?"
    **A.** 0

    **B.** 1

    **C.** 3

    **D.** 4

    ??? success "Answer"
        **D.** Every variable that is not a dimension becomes an attribute:
        5 − 1 = 4.

???+ question "Question 3 (O2): You type `--dimension Sex` instead of `--dimension SEX`. What happens?"
    **A.** The conversion stops: unknown variable.

    **B.** The same as `--dimension SEX`: case does not matter.

    **C.** `Sex` becomes a second, separate dimension.

    **D.** The option is ignored and every coded variable is a dimension.

    ??? success "Answer"
        **B.** Names are matched without regard to case or spaces. Only a
        name that matches no variable stops the conversion.

???+ question "Question 4 (O3): The summary says `Questions linked: 0`. What did you forget?"
    **A.** `--validate`

    **B.** `--agency`

    **C.** `--questionnaire`

    **D.** `--dimension`

    ??? success "Answer"
        **C.** The question text is in a separate file, given with
        `--questionnaire`.

???+ question "Question 5 (O4): Which of these does `--validate` not check?"
    **A.** The official SDMX-ML 3.0 schema.

    **B.** That every reference points at something that exists.

    **C.** That the dimensions you chose are the right ones for your data.

    **D.** Duplicate IDs.

    ??? success "Answer"
        **C.** Validation checks that the file is correct SDMX. Whether the
        key suits your data is your decision; [Mapping rules](../guide/mapping-rules.md)
        shows how to check it against a data file.

???+ question "Question 6 (O5): How does a Python script learn that a conversion failed?"
    **A.** `convert()` returns `None`.

    **B.** `convert()` raises `Ddi2SdmxError`.

    **C.** `result.stats.n_dimensions` is 0.

    **D.** The script exits with code 1.

    ??? success "Answer"
        **B.** From Python, a failure raises `Ddi2SdmxError`; the command
        line turns that into a message and an exit code.

---

## Check yourself

- [ ] I can convert a DDI-L file with `ddi2sdmx convert --physical` and
  write the result to a file with `--output-sdmx`. (O1)
- [ ] I can choose the dimensions with `--dimension` and say which
  variables become attributes. (O2)
- [ ] I can set the agency with `--agency` and link the questions with
  `--questionnaire`. (O3)
- [ ] I can validate the output with `--validate` and read the summary.
  (O4)
- [ ] I can run the same conversion with `convert()` and read
  `result.stats`. (O5)

---

!!! tip "Instructor notes"
    - **Show the file.** After section 5, open `LFS_DSD.xml` in an editor and
      find the three parts: codelists, concept scheme, DSD. Learners who have
      never seen SDMX-ML need to see that it is ordinary XML.
    - **Common mistake:** learners write `--dimension SEX,REGION`. That is one
      name, which matches nothing. Repeat the option instead.
    - **Common mistake:** in Exercise 2, learners leave out `--output-sdmx`
      and get a screen full of XML. Point at the summary at the end: it went
      to standard error, and the XML to standard output.
    - **Discussion:** ask why a registry would refuse `AGENCY`. It leads to
      maintenance and ownership, which [Publish to a registry](../guide/registries.md)
      comes back to.
    - **Extension activity:** fast finishers can add `--lang en --lang fr`
      and see what happens on a file with English labels only; Module 5
      explains it.
