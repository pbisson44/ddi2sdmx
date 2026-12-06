---
description: >-
  Module 6 of the ddi2sdmx course: list the waves of a series file, convert
  one wave or every wave, add a Dataflow, and keep one config file per wave.
---

# Module 6: Survey waves and series

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Tell a series file from a single-wave file, list its waves
      with `ddi2sdmx inspect`, and look at one wave with
      `inspect --physical-instance`.
    - **O2.** Convert one wave with `convert --physical-instance`, by its ID
      or by its label, and say what its DSD is called.
    - **O3.** Say what a conversion of a series file without
      `--physical-instance` writes, and spot its warning.
    - **O4.** Add a Dataflow with `--dataflow` or `--dataflow-id`, and keep
      one config file per wave.
    - **O5.** Convert every wave from Python, in a loop over
      `inspect_file().waves`.

**Prerequisites:** [Module 5](module-05-languages-formats-config.md)

**Time:** 30 min self-paced / 45 min instructor-led.

**New in this module:** `inspect --physical-instance`,
`convert --physical-instance`, `--dataflow`, `--dataflow-id`,
`convert(physical_instance=..., dataflow=...)`, `Inspection.waves`,
`ConversionResult.structure`

---

## 1. What a series file is

A survey that runs every year or every quarter produces one data file per
round: a **wave**. DDI-L describes each data file as a **PhysicalInstance**,
so the DDI-L of a repeated survey holds one PhysicalInstance per wave, year
or quarter. That is a **series file**.

Some series files gather the studies in a DDI-L **Group**: the Irish
Labour Force Survey series in the project's repository
(`demo/Ireland_LFS_Series.xml`) has one study per year, with one
PhysicalInstance per quarter, 22 in all. Others, like `Survey_series.xml`,
hold several PhysicalInstances side by side. `ddi2sdmx` treats both the same
way: what counts is the number of PhysicalInstances.

The variables, codelists and concepts are described once, and shared. Each
PhysicalInstance lists the variables of its own data file, through a
DataRelationship. So the waves can differ: a question added in 2025 is a
variable of the 2025 wave only.

`inspect` lists the waves:

```console
$ ddi2sdmx inspect Survey_series.xml
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 3

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Survey 2024
  pi-2025                                      2  Survey 2025

Components (3, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sex of person
  attr      INCOME                       Numeric      -      1  Total income
  dim       REGION                       Code         2      1  Region
```

The Waves table has one line per PhysicalInstance: the ID to give to
`--physical-instance`, the number of variables in the wave, and its label
(the wave's title in the DDI-L file).
The `Variables` line and the Components table count the whole file: three
variables, although each wave has two. The two waves share `SEX`:

| Variable | `pi-2024` (Survey 2024) | `pi-2025` (Survey 2025) |
| --- | --- | --- |
| `SEX` | yes | yes |
| `INCOME` | yes | no |
| `REGION` | no | yes |

`LFS.xml`, from Module 4, is not a series: its Waves table has one line.

---

## 2. Look at one wave

To see what one wave holds, give its ID to `inspect --physical-instance`:

```console
$ ddi2sdmx inspect Survey_series.xml --physical-instance pi-2025
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 2

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Survey 2024
  pi-2025                                      2  Survey 2025

Components (2, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sex of person
  dim       REGION                       Code         2      1  Region
```

`Variables` and the Components table now describe the 2025 wave only: `SEX`
and `REGION`, and no `INCOME`. The Waves table still lists every wave, so
you can see the others. The `Agency` line is the agency of the chosen wave.

---

## 3. Convert one wave

One wave is one data file, so it gets its own DSD. Give the wave to
`convert` with `--physical-instance`:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --output-sdmx survey_2025.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Only the variables of that wave are used: two variables, two dimensions.

Without a wave, the DSD's ID comes from the file name, as in Module 4. With
a wave, the DSD takes the wave's label: its name is the label, and its ID is
the label made into an SDMX ID (upper case, underscores for spaces, accents
dropped). The ID uses the wave's first label in the file, whatever `--lang`
says, so the same wave always gets the same ID. The concept scheme follows the DSD ID:

<!-- docs-test: excerpt survey_2025.xml -->

```xml
<str:ConceptScheme id="CS_SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Concepts for SURVEY_2025</com:Name>
  ...
</str:ConceptScheme>
...
<str:DataStructure id="SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Survey 2025</com:Name>
  ...
</str:DataStructure>
```

So the two waves give two DSDs, `SURVEY_2024` and `SURVEY_2025`, that can
sit side by side in one registry. If your office has a naming rule, or the
registry already holds the DSD under another ID, set the ID with `--dsd-id`.

---

## 4. Give the wave by its label

A wave's ID is often a code or a long UUID, hard to remember. You can give
the wave's label instead, in any language the file has, in upper or lower
case. Quote it, because it has a space:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance "enquête 2025" \
    --agency EXAMPLE --output-sdmx survey_2025.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
...
```

The output is the same file, byte for byte, as with `pi-2025`: the DSD is
still `SURVEY_2025`, named "Survey 2025". Byte for byte holds because the
header time is fixed here: the course runs with `SOURCE_DATE_EPOCH` set.
Without it, two runs differ in their `Prepared` time; Module 10 shows how
to fix it.

The ID is different: it must match exactly, case included. A wave that
matches nothing stops the conversion, and the message lists the IDs:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance PI-2025 \
    --agency EXAMPLE --output-sdmx survey_2025.xml
'PI-2025' is not a wave in this file. Use one of these IDs:
  pi-2024  Survey 2024
  pi-2025  Survey 2025
```

If two waves have the same label, the label matches several waves and the
conversion stops too: give the ID. [Convert a study](../guide/convert.md)
has more on series files.

---

## 5. Without `--physical-instance`

Leave out `--physical-instance` on a series file, and `ddi2sdmx` puts the
variables of every wave into one DSD. It warns you:

```console
$ ddi2sdmx convert --physical Survey_series.xml \
    --agency EXAMPLE --output-sdmx survey_all.xml --validate
Warning: Survey_series.xml has 2 waves (PhysicalInstances); all their variables go into one DSD. Choose one with physical_instance=... (--physical-instance), or list them with 'ddi2sdmx inspect'.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 3
Codelists      : 2
Dimensions     : 2
Attributes     : 1
Questions linked: 0
```

The DSD has `SEX` and `REGION` as dimensions and `INCOME` as an attribute.
Its ID comes from the file name: `SURVEY_SERIES`. It is valid SDMX, but it
describes neither data file: the 2024 data has no `REGION` column, so none
of its rows has a full key, and the 2025 data has no `INCOME`.

The warning is not an error. The exit code is 0, and a script carries on.
Read the warnings a conversion prints, or always give the wave.

---

## 6. A Dataflow for each wave

A DSD describes the shape of a dataset. A **Dataflow** names the data
published with that shape: registries and platforms such as .Stat Suite
load and serve data by Dataflow, so each wave you publish needs one.
`--dataflow` writes a Dataflow that points at the DSD:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --dataflow --output-sdmx survey_2025.xml --validate
SDMX validation passed.
...
```

The summary does not mention it. It is at the end of the file:

<!-- docs-test: excerpt survey_2025.xml -->

```xml
<str:Dataflow id="DF_SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Survey 2025</com:Name>
  <str:Structure>urn:sdmx:...DataStructure=EXAMPLE:SURVEY_2025(1.0.0)</str:Structure>
</str:Dataflow>
```

Its ID is `DF_` followed by the DSD ID, and its name is the wave's label.
`--dataflow-id` sets another ID. On the command line it writes the Dataflow
even without `--dataflow`:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --dataflow-id DF_SVY_2025 \
    --output-sdmx survey_2025.xml --validate
SDMX validation passed.
...
```

From Python, pass `dataflow=True` to write the Dataflow, and add
`dataflow_id=` to set its ID.

---

## 7. One config file per wave

Each wave is a conversion of its own, with its own output file and
Dataflow, and sometimes its own dimensions: the 2024 wave has no `REGION`.
Give each wave its own config file ([Module 5](module-05-languages-formats-config.md)),
so each choice is on record and runs the same way next year:

```toml title="survey_2024.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2024"
dimensions = ["SEX"]
dataflow = true
validate = true
output_sdmx = "survey_2024_DSD.xml"
```

```toml title="survey_2025.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "survey_2025_DSD.xml"
```

```console
$ ddi2sdmx convert --config survey_2024.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
$ ddi2sdmx convert --config survey_2025.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

`Codelists` counts the codelists each DSD uses: the 2024 wave has no region,
so its DSD has `CL_SEX` only.

Each wave now has its own DSD, with only that wave's variables:

```mermaid
--8<-- "docs/figures/en/series-waves.mmd"
```

When the 2026 wave arrives, copy the 2025 file, and change the wave and the
output name. You could keep one config and give the wave on the command line
instead (`--physical-instance pi-2024 --output-sdmx ...`), but then the
choice is not on record. `ddi2sdmx batch` runs several config files in one
command: see [Many conversions](../guide/batch.md).

---

## 8. Every wave from Python

From Python, `inspect_file()` gives the waves ([Module 3](module-03-inspect.md)),
and `convert()` takes the wave as `physical_instance=`. A loop converts them
all:

```python
from ddi2sdmx import convert
from ddi2sdmx.inspection import inspect_file

info = inspect_file("Survey_series.xml")
for wave in info.waves:
    result = convert(
        "Survey_series.xml",
        physical_instance=wave.id,
        agency_id="EXAMPLE",
        lang=["en", "fr"],
        dataflow=True,
        output_sdmx=f"{wave.id}_DSD.xml",
        validate=True,
    )
    print(wave.id, result.structure.dsd_id, result.structure.dataflow_id)
```

Expected output:

```text
pi-2024 SURVEY_2024 DF_SURVEY_2024
pi-2025 SURVEY_2025 DF_SURVEY_2025
```

Each wave has `id`, `label` and `n_variables`. `result.structure` holds
what was written, whatever the format: here the DSD ID and the Dataflow ID.

Each `convert()` call reads the file again. That takes no time here, but a
large series takes seconds to read: add `cache_dir="cache"`, and each call
after the first reuses the document already read
([Many conversions](../guide/batch.md)). The script
`demo/demo_lfs_quarterly.py`, in the project's repository, reads the Irish
LFS series once with `parse_document()` and builds each wave's DSD itself.

---

## Exercises

!!! example "Scenario"
    Your office runs a small household survey every year. The survey team
    keeps every wave in one DDI-L file, `Survey_series.xml`. The
    dissemination team wants one bilingual structure per year, owned by
    `EXAMPLE`, each with a Dataflow whose ID follows the registry's rule:
    `DF_SVY_` and the year.

**Exercise 1 (O1).** Without opening the XML, find which variables are in
the 2024 wave and which are in the 2025 wave.

??? success "Answer"
    ```console
    $ ddi2sdmx inspect Survey_series.xml --physical-instance pi-2024
    ...
    Variables : 2
    ...
      dim       SEX                          Code         2      1  Sex of person
      attr      INCOME                       Numeric      -      1  Total income
    $ ddi2sdmx inspect Survey_series.xml --physical-instance pi-2025
    ...
    Variables : 2
    ...
      dim       SEX                          Code         2      1  Sex of person
      dim       REGION                       Code         2      1  Region
    ```

    2024 has `SEX` and `INCOME`; 2025 has `SEX` and `REGION`. A plain
    `inspect` lists the wave IDs to use, but its Components table mixes the
    two waves.

**Exercise 2 (O2).** Convert the 2024 wave, giving it by its French label,
in English and French, owned by `EXAMPLE`, validated, to `svy_2024.xml`.
What are the DSD's ID and names? Then check from Python that giving the ID
instead gives the same bytes.

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical Survey_series.xml \
        --physical-instance "Enquête 2024" --lang en --lang fr \
        --agency EXAMPLE --output-sdmx svy_2024.xml --validate
    SDMX validation passed.

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 2
    Codelists      : 1
    Dimensions     : 1
    Attributes     : 1
    Questions linked: 0
    ```

    The DSD's ID is `SURVEY_2024`. It has two names, one per language: the
    wave's labels.

    <!-- docs-test: excerpt svy_2024.xml -->

    ```xml
    <str:DataStructure id="SURVEY_2024" agencyID="EXAMPLE" version="1.0.0">
      <com:Name xml:lang="en">Survey 2024</com:Name>
      <com:Name xml:lang="fr">Enquête 2024</com:Name>
      ...
    </str:DataStructure>
    ```

    ```python
    from ddi2sdmx import convert

    by_id = convert(
        "Survey_series.xml",
        physical_instance="pi-2024",
        lang=["en", "fr"],
        agency_id="EXAMPLE",
        validate=True,
    )
    with open("svy_2024.xml", "rb") as file:
        print(file.read() == by_id.sdmx_bytes)
    print(by_id.structure.dsd_id)
    ```

    Expected output:

    ```text
    True
    SURVEY_2024
    ```

    `True` needs a fixed header time, as in the course folder; otherwise the
    two files differ in their `Prepared` time (Module 10).

**Exercise 3 (O3).** A colleague's script runs this command, sees
`SDMX validation passed.` and sends `survey.xml` to the registry team. What
is wrong with `survey.xml`, which line of the output says so, and what is
the fix?

```bash
ddi2sdmx convert --physical Survey_series.xml --agency EXAMPLE \
    --output-sdmx survey.xml --validate
```

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical Survey_series.xml --agency EXAMPLE \
        --output-sdmx survey.xml --validate
    Warning: Survey_series.xml has 2 waves (PhysicalInstances); all their variables go into one DSD. ...
    SDMX validation passed.

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 3
    ...
    ```

    The `Warning:` line says it: the DSD `SURVEY_SERIES` mixes both waves,
    with `REGION` as a dimension and `INCOME` as an attribute. Neither
    year's data fits it. Validation passes because the file is correct
    SDMX; it does not know what your data looks like. The fix is one
    conversion per wave, with `--physical-instance pi-2024` and
    `--physical-instance pi-2025`.

**Exercise 4 (O4).** Write `svy_2025.toml` for the 2025 wave: English and
French, owned by `EXAMPLE`, `SEX` and `REGION` as dimensions, a Dataflow
`DF_SVY_2025`, validated, output `svy_2025.xml`. Run it, and check that the
Dataflow is in the file.

??? success "Answer"
    ```toml title="svy_2025.toml"
    physical = "Survey_series.xml"
    agency = "EXAMPLE"
    lang = ["en", "fr"]
    physical_instance = "pi-2025"
    dimensions = ["SEX", "REGION"]
    dataflow = true
    dataflow_id = "DF_SVY_2025"
    validate = true
    output_sdmx = "svy_2025.xml"
    ```

    ```console
    $ ddi2sdmx convert --config svy_2025.toml
    SDMX validation passed.

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 2
    Codelists      : 2
    Dimensions     : 2
    Attributes     : 0
    Questions linked: 0
    ```

    The summary does not show the Dataflow; the file does:

    ```python
    with open("svy_2025.xml", encoding="utf-8") as file:
        print('<str:Dataflow id="DF_SVY_2025"' in file.read())
    ```

    Expected output:

    ```text
    True
    ```

    Keep `dataflow = true` next to `dataflow_id`: the file then works the
    same from Python, with `convert(**load_config("svy_2025.toml"))`.

**Exercise 5 (O5).** From Python, convert every wave of
`Survey_series.xml` in English and French, owned by `EXAMPLE`, validated,
with the Dataflows `DF_SVY_2024` and `DF_SVY_2025`, to `svy_2024.xml` and
`svy_2025.xml`. Print each wave's DSD ID and Dataflow ID. The year is the
last four characters of the wave ID.

??? success "Answer"
    ```python
    from ddi2sdmx import convert
    from ddi2sdmx.inspection import inspect_file

    for wave in inspect_file("Survey_series.xml").waves:
        year = wave.id[-4:]
        result = convert(
            "Survey_series.xml",
            physical_instance=wave.id,
            lang=["en", "fr"],
            agency_id="EXAMPLE",
            dataflow=True,
            dataflow_id=f"DF_SVY_{year}",
            output_sdmx=f"svy_{year}.xml",
            validate=True,
        )
        print(result.structure.dsd_id, result.structure.dataflow_id)
    ```

    Expected output:

    ```text
    SURVEY_2024 DF_SVY_2024
    SURVEY_2025 DF_SVY_2025
    ```

    When a 2026 wave is added to the file, with an ID that ends in its
    year, the same loop converts it too, with no change.

---

## Quiz

???+ question "Question 1 (O1): What makes `Survey_series.xml` a series file?"
    **A.** Its labels are in English and French.

    **B.** It holds more than one PhysicalInstance: one per wave.

    **C.** Its variables have codelists.

    **D.** Its name ends in `_series`.

    ??? success "Answer"
        **B.** A series file has one PhysicalInstance per wave, year or
        quarter, side by side or inside a DDI-L Group. `inspect` lists them
        in its Waves table.

???+ question "Question 2 (O1): `inspect Survey_series.xml` says `Variables : 3`, but with `--physical-instance pi-2024` it says `Variables : 2`. Why?"
    **A.** The 2024 wave has an error.

    **B.** Without a wave, `inspect` counts the whole file; with one, only
    that wave's variables.

    **C.** `inspect` counts codelists, not variables.

    **D.** The second command reads only half of the file.

    ??? success "Answer"
        **B.** The file has three variables; each wave uses two of them.

???+ question "Question 3 (O2): You convert the wave `pi-2025`, labelled Survey 2025, without `--dsd-id`. What is the DSD's ID?"
    **A.** `SURVEY_SERIES`

    **B.** `pi-2025`

    **C.** `SURVEY_2025`

    **D.** `DSD_PI_2025`

    ??? success "Answer"
        **C.** With a wave, the DSD takes the wave's label as its name and,
        made into an SDMX ID, as its ID. `SURVEY_SERIES`, from the file
        name, is the ID without a wave.

???+ question "Question 4 (O2): Which of these does not select the 2025 wave?"
    **A.** `--physical-instance pi-2025`

    **B.** `--physical-instance "Enquête 2025"`

    **C.** `--physical-instance PI-2025`

    **D.** `--physical-instance "survey 2025"`

    ??? success "Answer"
        **C.** The ID must match exactly, case included. A label matches in
        any language the file has, ignoring case.

???+ question "Question 5 (O2): You convert the 2024 wave with `--dimension SEX --dimension REGION`. What happens?"
    **A.** `REGION` becomes a dimension with no codes.

    **B.** The conversion stops: `REGION` is not a variable of that wave.

    **C.** `REGION` is ignored, with a warning.

    **D.** Both waves are merged into one DSD.

    ??? success "Answer"
        **B.** Only the wave's variables are used, so `REGION` is unknown:
        `Unknown dimension variable(s): REGION.` This is why each wave
        needs its own settings.

???+ question "Question 6 (O3): You convert `Survey_series.xml` with no `--physical-instance`. What happens?"
    **A.** The conversion stops and asks for a wave.

    **B.** Only the first wave is converted.

    **C.** One DSD is written per wave.

    **D.** The variables of both waves go into one DSD, with a warning, and
    the exit code is 0.

    ??? success "Answer"
        **D.** It is a warning, not an error, so a script carries on. The
        DSD fits neither wave's data.

???+ question "Question 7 (O4): On the command line, you give `--dataflow-id DF_SVY_2025` without `--dataflow`. What does the output hold?"
    **A.** No Dataflow: `--dataflow` is missing.

    **B.** A Dataflow `DF_SVY_2025` that points at the DSD.

    **C.** A Dataflow `DF_SURVEY_2025`.

    **D.** Nothing: the command fails.

    ??? success "Answer"
        **B.** On the command line, `--dataflow-id` writes the Dataflow
        even without `--dataflow`. From Python, pass `dataflow=True` as
        well.

???+ question "Question 8 (O4): The 2026 wave arrives. You keep one config file per wave. What do you do?"
    **A.** Edit `survey_2025.toml` so that it points at the 2026 wave.

    **B.** Copy `survey_2025.toml` to `survey_2026.toml`, change the wave and
    the output name, and run it.

    **C.** Remove `physical_instance` so that every wave goes into one DSD.

    **D.** Type the 2026 settings on the command line each time.

    ??? success "Answer"
        **B.** The 2025 file stays as it was, so the 2025 structure can be
        rebuilt the same way, and the 2026 choices are on record too.

???+ question "Question 9 (O5): In Python, where do you get the wave IDs to loop over?"
    **A.** `inspect_file("Survey_series.xml").waves`, each with `.id` and
    `.label`.

    **B.** `convert("Survey_series.xml").stats.waves`

    **C.** `load_config("Survey_series.xml")`

    **D.** `result.structure.dsd_id`

    ??? success "Answer"
        **A.** `inspect_file()` reads the file and lists every wave. Give
        each `wave.id` to `convert(physical_instance=...)`.

---

## Check yourself

- [ ] I can tell a series file from a single-wave file, list its waves with
  `inspect`, and look at one wave with `inspect --physical-instance`. (O1)
- [ ] I can convert one wave with `--physical-instance`, by ID or by label,
  and say what its DSD is called. (O2)
- [ ] I can say what a conversion of a series file without
  `--physical-instance` writes, and spot its warning. (O3)
- [ ] I can add a Dataflow with `--dataflow` or `--dataflow-id`, and keep
  one config file per wave. (O4)
- [ ] I can convert every wave from Python with `inspect_file().waves` and
  `convert(physical_instance=...)`. (O5)

---

!!! tip "Instructor notes"
    - **Open the file.** Before section 1, open `Survey_series.xml` and
      follow `pi-2024` to its DataRelationship `dr-2024`, then to the
      variables `v-sex` and `v-income`. Learners see that each variable is
      written once and each wave points at its own.
    - **Common mistake:** learners type the ID in capitals, `PI-2025`. The
      symptom is `'PI-2025' is not a wave in this file`. The message lists
      the IDs to copy.
    - **Common mistake:** a script converts a series file without
      `--physical-instance`. The symptom is a DSD called `SURVEY_SERIES`
      with the variables of every wave, and a warning nobody read.
    - **Common mistake:** learners copy the 2025 config for 2024 and keep
      `REGION`. The symptom is `Unknown dimension variable(s): REGION.`
    - **Discussion:** one DSD per wave, or one DSD for the whole series
      with a time dimension? Ask when each fits. The answer turns on
      whether the variables change from one wave to the next.
    - **Extension activity:** fast finishers can run both config files of
      section 7 with one `ddi2sdmx batch` command
      ([Many conversions](../guide/batch.md)), or add `cache_dir="cache"`
      to the loop of section 8 and print `result.stats.from_cache` for each
      wave.
