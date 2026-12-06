---
description: >-
  Module 3 of the ddi2sdmx course: look inside a DDI-L file with inspect,
  read its waves and components, and do the same from Python.
---

# Module 3: Look inside a DDI file

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** List the waves and the SDMX components of a DDI-L file with
      `ddi2sdmx inspect`.
    - **O2.** Read a component's line: its role, name, type, number of codes,
      merged variables and label.
    - **O3.** Show the labels in another language with `--lang`, and get
      the same report as JSON with `--json`.
    - **O4.** Inspect a file from Python with `inspect_file()`, and list the
      dimension candidates.

**Prerequisites:** [Module 2](module-02-install.md)

**Time:** 30 min self-paced / 40 min instructor-led.

**New in this module:** `ddi2sdmx inspect`, `--lang`, `--json`,
`inspect_file()`, `Inspection`, `ComponentInfo`

---

## 1. Why look first

A DDI-L file from a survey team can hold hundreds of variables and several
waves. Converting it blind gives a DSD with every coded variable as a
dimension: correct SDMX, but not the table anyone wants to publish.

`inspect` shows what a conversion would make of the file, before you convert
it. You use what it shows to choose the dimensions (Module 4) and the wave
(Module 6).

---

## 2. Inspect a file

Work in the course folder from [Module 2](module-02-install.md):

```console
$ ddi2sdmx inspect LFS.xml
File      : LFS.xml (DDI-L 3.3)
Agency    : ie.cso
Variables : 5

Waves (1) — use with --physical-instance
  ID                                        VARS  LABEL
  PI_LFS_2020                                  5  Ireland Labour Force Survey 2020

Components (5, 4 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       Employment Status            Code         3      1  Employment Status
  dim       Sex                          Code         2      1  Sex
  attr      Age                          Numeric      -      1  Age
  dim       Region                       Code         8      1  Region
  dim       Education Level              Code         5      1  Education Level
```

The report has three parts:

- **The file:** its format and version (DDI-L 3.3), the agency that owns it,
  and how many variables it has.
- **The waves:** each PhysicalInstance, with its ID, the number of variables
  in it, and its title. This file has one.
- **The components:** one line per SDMX dimension or attribute a default
  conversion would write.

`inspect` reads DDI-Codebook 2.5 and 2.6 files too; the first line then says
`DDI-Codebook`, and a file with aggregate tables (`nCube`) gets an
*Aggregate tables* list, to use with `--ncube`.

---

## 3. Read a component's line

Each column of the components table tells you something:

| Column | Meaning | `Region` |
| --- | --- | --- |
| ROLE | What a default conversion makes of it: `dim` (dimension), `attr` (attribute) or `time` (the time dimension) | `dim` |
| NAME | The DDI-L variable name: give it to `--dimension` | `Region` |
| TYPE | `Code` for a coded variable; otherwise `Numeric`, `Text` or `DateTime` | `Code` |
| CODES | How many codes its codelist has | 8 |
| MERGED | How many DDI-L variables were folded into this one component | 1 |
| LABEL | The variable's label, in the chosen language | `Region` |

By default, every coded variable is a dimension. That is a starting point,
not a recommendation: here the default key would have four dimensions and
3 × 2 × 8 × 5 = 240 cells per period.

**MERGED** is more than 1 when a file holds the same variable several times,
for example once per wave with a different ID. `ddi2sdmx` writes it once.

A variable that the file marks as time (`isTemporal` in DDI-L, `temporal="Y"`
in DDI-Codebook) is listed first, with the role `time`: it becomes
`TIME_PERIOD`.

---

## 4. Other languages, and JSON

`Survey_series.xml` has its labels in English and French. `--lang` chooses
the language of the labels shown:

```console
$ ddi2sdmx inspect Survey_series.xml --lang fr
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 3

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Enquête 2024
  pi-2025                                      2  Enquête 2025

Components (3, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sexe de la personne
  attr      INCOME                       Numeric      -      1  Revenu total
  dim       REGION                       Code         2      1  Région
```

Without `--lang`, `inspect` uses the first language it finds. The NAME column
does not change: names are not translated.

For a script, `--json` prints the same report as JSON:

```console
$ ddi2sdmx inspect LFS.xml --json
{
  "path": "LFS.xml",
  "ddi_version": "3.3",
  "agency": "ie.cso",
  "n_variables": 5,
...
}
```

---

## 5. Inspect from Python

`inspect_file()` returns the same report as Python objects:

```python
from ddi2sdmx.inspection import inspect_file

info = inspect_file("LFS.xml")
print(info.ddi_version, info.agency, info.n_variables)
for c in info.components:
    print(c.role, c.id, c.n_codes)
```

Expected output:

```text
3.3 ie.cso 5
dimension EMPLOYMENT_STATUS 3
dimension SEX 2
attribute AGE 0
dimension REGION 8
dimension EDUCATION_LEVEL 5
```

Each component is a `ComponentInfo`: `id` is the SDMX ID the conversion would
write, and `name` the DDI-L name. Ask for the dimension candidates:

```python
print([c.name for c in info.components if c.role == "dimension"])
```

Expected output:

```text
['Employment Status', 'Sex', 'Region', 'Education Level']
```

The [reading API reference](../reference/api/reading.md) lists every field.

---

## Exercises

!!! example "Scenario"
    A survey team sends you two DDI-L files and asks which tables you could
    publish from them. Before you promise anything, you look inside.

**Exercise 1 (O1, O2).** Inspect `Survey_series.xml`. How many waves does it
have, and how many variables does each hold? Which variable would not be a
dimension in a default conversion, and why?

??? success "Answer"
    ```console
    $ ddi2sdmx inspect Survey_series.xml
    File      : Survey_series.xml (DDI-L 3.3)
    Agency    : ca.example
    Variables : 3

    Waves (2) — use with --physical-instance
      ID                                        VARS  LABEL
      pi-2024                                      2  Survey 2024
      pi-2025                                      2  Survey 2025
    ...
      attr      INCOME                       Numeric      -      1  Total income
    ...
    ```

    Two waves of two variables each. `INCOME` would be an attribute: it is
    numeric, with no codelist, and only coded variables are dimensions by
    default.

**Exercise 2 (O2).** In `LFS.xml`, how many codes does the education level
have, and what is its SDMX ID? If you kept only `Sex` and `Region` as
dimensions, how many cells would the key have per period?

??? success "Answer"
    Five codes, from the CODES column. Its SDMX ID is `EDUCATION_LEVEL`: the
    name, in capitals, with an underscore for the space (`inspect --json`
    shows it as `"id"`). Sex and region give 2 × 8 = 16 cells.

**Exercise 3 (O3).** Get the French labels of `Survey_series.xml` as JSON.
What is the label of the 2025 wave?

??? success "Answer"
    ```console
    $ ddi2sdmx inspect Survey_series.xml --lang fr --json
    {
    ...
          "label": "Enquête 2025",
    ...
    }
    ```

    "Enquête 2025".

**Exercise 4 (O4).** With `inspect_file()`, print the wave IDs of
`Survey_series.xml` and the names of its coded variables.

??? success "Answer"
    ```python
    from ddi2sdmx.inspection import inspect_file

    info = inspect_file("Survey_series.xml")
    print([w.id for w in info.waves])
    print([c.name for c in info.components if c.codelist_id])
    ```

    Expected output:

    ```text
    ['pi-2024', 'pi-2025']
    ['SEX', 'REGION']
    ```

---

## Quiz

???+ question "Question 1 (O1): Which command shows the waves of `survey.xml`?"
    **A.** `ddi2sdmx convert --physical survey.xml`

    **B.** `ddi2sdmx inspect survey.xml`

    **C.** `ddi2sdmx demo survey.xml`

    **D.** `ddi2sdmx waves survey.xml`

    ??? success "Answer"
        **B.** `inspect` lists the waves and the components, and writes
        nothing.

???+ question "Question 2 (O2): A component's line reads `attr  Age  Numeric  -  1  Age`. Why is it an attribute?"
    **A.** Its name is too short.

    **B.** It has no codelist: by default only coded variables are dimensions.

    **C.** It appears in only one wave.

    **D.** Ages cannot be dimensions in SDMX.

    ??? success "Answer"
        **B.** Uncoded variables become attributes. You can still choose
        any coded variable as a dimension, or leave it as an attribute.

???+ question "Question 3 (O2): What does a MERGED value of 2 tell you?"
    **A.** The variable has two codes.

    **B.** Two DDI-L variables were folded into this one component.

    **C.** The variable is in two languages.

    **D.** The conversion will fail.

    ??? success "Answer"
        **B.** The file holds the same variable twice, for example once per
        wave. `ddi2sdmx` writes it once.

???+ question "Question 4 (O3): You run `inspect --lang fr` on a file with French labels. What changes in the NAME column?"
    **A.** The names are translated.

    **B.** Nothing: names are not translated, only labels.

    **C.** The names are written in capitals.

    **D.** The column disappears.

    ??? success "Answer"
        **B.** NAME is the variable's name, which `--dimension` takes; LABEL
        is in the chosen language.

???+ question "Question 5 (O4): Which line lists the SDMX IDs of the dimension candidates?"
    **A.** `[c.id for c in info.components if c.role == "dimension"]`

    **B.** `[c.name for c in info.waves]`

    **C.** `info.dimensions`

    **D.** `[c.label for c in info.components]`

    ??? success "Answer"
        **A.** `id` is the SDMX ID, `name` the DDI-L name, and `role` says
        what a default conversion makes of the component.

---

## Check yourself

- [ ] I can list the waves and components of a DDI-L file with
  `ddi2sdmx inspect`. (O1)
- [ ] I can read a component's role, name, type, codes, merged count and
  label. (O2)
- [ ] I can show the labels in another language with `--lang` and get JSON
  with `--json`. (O3)
- [ ] I can call `inspect_file()` and list the dimension candidates. (O4)

---

!!! tip "Instructor notes"
    - **Make the default visible.** Multiply the CODES of the four default
      dimensions out loud (240 cells for one quarter). It explains, before
      Module 4, why choosing dimensions matters.
    - **Common confusion:** NAME against ID. `inspect` shows the DDI-L NAME,
      which `--dimension` takes; the SDMX ID (`EMPLOYMENT_STATUS`) appears in
      `--json`, in Python and in the converted file. Both work with
      `--dimension`.
    - **Common mistake:** learners run `inspect` from another folder and get
      "File not found". Check that everyone is in the course folder.
    - **Extension activity:** fast finishers can inspect a DDI file of their
      own office's, if they have one, and count its coded variables.
