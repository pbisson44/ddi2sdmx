---
description: >-
  Every exercise solution and quiz answer of the ddi2sdmx course on one page,
  for instructors.
---

# Answer keys

Every exercise solution and quiz answer of the course, on one page, for
instructors. Learners working through a module can open the answer under
each exercise and question instead.

This page is generated from the modules by `scripts/gen_answer_keys.py`, so
it always matches them.

<!-- docs-test: skip-page each answer runs on its module page -->

## [Module 1: DDI and SDMX](module-01-ddi-and-sdmx.md)

### Exercises

#### Exercise 1 (O1)

- one **study**: the Household Finance Survey;
- three **variables**: HH_SIZE, TENURE and PROVINCE;
- two **codelists**: tenure and province;
- three **questions**, one per variable;
- two **waves** (PhysicalInstances): 2024 and 2025. The file is a series.

#### Exercise 2 (O2, O3)

- Dimensions: Province, Tenure, Year (Year is the time dimension,
  `TIME_PERIOD`).
- Attribute: Quality.
- Measure: Households (`OBS_VALUE`).

The Province column is described by a codelist (the provinces), a
concept in the concept scheme (what "province" means), and a dimension
in the DSD that points at both.

#### Exercise 3 (O4)

- the variable: a concept `TENURE` and a dimension (or attribute) that
  uses it;
- the label: the concept's name, "Tenure of the dwelling";
- the question: the concept's description;
- the codes: a codelist `CL_TENURE` with the codes `1` and `2`, named
  Owner and Renter.

Which households were asked (the universe), and interviewer
instructions, have no place in the DSD. `ddi2sdmx` can record them in
the provenance.

### Quiz

#### Question 1 (O1): In DDI-L, what is a PhysicalInstance?

**B.** A series file holds one PhysicalInstance per wave, each
listing its own variables.

#### Question 2 (O2): Which SDMX artefact says which columns identify a figure?

**C.** The DSD lists the dimensions, the attributes and the measure.
A codelist gives the values, the concept scheme the meanings, and a
dataflow is a dataset that follows a DSD.

#### Question 3 (O3): In a table of employment by sex and region, a column says whether each figure is provisional. What is it in the DSD?

**B.** It describes a figure without identifying it: two figures
cannot differ only by their status.

#### Question 4 (O3): A table has the columns Sex, Region, Year and Persons. Which is the measure?

**D.** The measure holds the figure. Sex and Region are dimensions,
and Year is the time dimension.

#### Question 5 (O4): Where does `ddi2sdmx` put a variable's question text?

**B.** The concept says what a column means, and the question is the
best description of that.

#### Question 6 (O4): The DDI-L file says who was asked each question (the universe). What happens to it?

**C.** A DSD describes the published table, not the survey. The
provenance record links each SDMX artefact to the DDI objects it came
from.

---

## [Module 2: Install ddi2sdmx](module-02-install.md)

### Exercises

#### Exercise 1 (O1, O2)

<!-- docs-test: skip creates a virtual environment and installs a package -->

```bash
python -m venv .venv
source .venv/bin/activate
pip install ddi2sdmx
```

```console
$ ddi2sdmx --version
ddi2sdmx, version ...
$ ddi2sdmx inspect --help
Usage: ddi2sdmx inspect [OPTIONS] FILE
...
  --write-config FILE ...
...
```

The option is `--write-config FILE`.

#### Exercise 2 (O3)

`prov query` needs `sparql` and `prove` needs `proofs`:

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[sparql,proofs]"
```

#### Exercise 3 (O4)

```console
$ ddi2sdmx demo --with-inputs
Wrote LFS.xml
Wrote Ireland_LabourSurvey.xml
Wrote Survey_series.xml
...
```

`Survey_series.xml`: it is the only file with two waves (2024 and 2025).
`LFS.xml` has one.

### Quiz

#### Question 1 (O1): Which Python versions can run `ddi2sdmx`?

**C.** Python 3.11 or newer, on Linux, macOS and Windows.

#### Question 2 (O2): How do you see every option of the `convert` command?

**B.** Each command has its own `--help`. The
[command-line reference](../reference/cli.md) prints the same text.

#### Question 3 (O3): You run `ddi2sdmx prov query` and it asks for an extra. Which install fixes it?

**B.** The `sparql` extra installs Oxigraph, which `prov load`,
`prov query` and `prov trace` use.

#### Question 4 (O3): What does the `fast` extra change in the SDMX you get?

**A.** It adds a reader written in Rust. The tests check that both
readers give byte-for-byte the same output.

#### Question 5 (O4): You run `ddi2sdmx demo` without `--with-inputs`. Which files do you get?

**B.** Only the outputs. `--with-inputs` adds the three input files.

---

## [Module 3: Look inside a DDI file](module-03-inspect.md)

### Exercises

#### Exercise 1 (O1, O2)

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

#### Exercise 2 (O2)

Five codes, from the CODES column. Its SDMX ID is `EDUCATION_LEVEL`: the
name, in capitals, with an underscore for the space (`inspect --json`
shows it as `"id"`). Sex and region give 2 × 8 = 16 cells.

#### Exercise 3 (O3)

```console
$ ddi2sdmx inspect Survey_series.xml --lang fr --json
{
...
      "label": "Enquête 2025",
...
}
```

"Enquête 2025".

#### Exercise 4 (O4)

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

### Quiz

#### Question 1 (O1): Which command shows the waves of `survey.xml`?

**B.** `inspect` lists the waves and the components, and writes
nothing.

#### Question 2 (O2): A component's line reads `attr  Age  Numeric  -  1  Age`. Why is it an attribute?

**B.** Uncoded variables become attributes. You can still choose
any coded variable as a dimension, or leave it as an attribute.

#### Question 3 (O2): What does a MERGED value of 2 tell you?

**B.** The file holds the same variable twice, for example once per
wave. `ddi2sdmx` writes it once.

#### Question 4 (O3): You run `inspect --lang fr` on a file with French labels. What changes in the NAME column?

**B.** NAME is the variable's name, which `--dimension` takes; LABEL
is in the chosen language.

#### Question 5 (O4): Which line lists the SDMX IDs of the dimension candidates?

**A.** `id` is the SDMX ID, `name` the DDI-L name, and `role` says
what a default conversion makes of the component.

---

## [Module 4: Your first conversion](module-04-first-conversion.md)

### Exercises

#### Exercise 1 (O1, O2)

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

#### Exercise 2 (O3, O4)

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

#### Exercise 3 (O5)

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

### Quiz

#### Question 1 (O1): You run `ddi2sdmx convert --physical LFS.xml` with no `--output-sdmx`. Where does the SDMX go?

**B.** Without `--output-sdmx` the XML goes to standard output, so you
can pipe it. The summary goes to standard error and does not mix
with it.

#### Question 2 (O2): `LFS.xml` has five variables. You convert it with `--dimension SEX` only. How many attributes does the DSD have?

**D.** Every variable that is not a dimension becomes an attribute:
5 − 1 = 4.

#### Question 3 (O2): You type `--dimension Sex` instead of `--dimension SEX`. What happens?

**B.** Names are matched without regard to case or spaces. Only a
name that matches no variable stops the conversion.

#### Question 4 (O3): The summary says `Questions linked: 0`. What did you forget?

**C.** The question text is in a separate file, given with
`--questionnaire`.

#### Question 5 (O4): Which of these does `--validate` not check?

**C.** Validation checks that the file is correct SDMX. Whether the
key suits your data is your decision; [Mapping rules](../guide/mapping-rules.md)
shows how to check it against a data file.

#### Question 6 (O5): How does a Python script learn that a conversion failed?

**B.** From Python, a failure raises `Ddi2SdmxError`; the command
line turns that into a message and an exit code.

---

## [Module 5: Languages, formats and config files](module-05-languages-formats-config.md)

### Exercises

#### Exercise 1 (O1, O2)

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --lang en --lang fr --agency EXAMPLE \
    --format sdmx-ml-2.1 --output-sdmx series_21.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
```

One dimension, `SEX`, and one attribute, `INCOME`: the 2024 wave has no
region. `Codelists` counts the codelists written: only `CL_SEX`, since
the 2024 wave has no region.

#### Exercise 2 (O1)

French is primary: it comes first. But `LFS.xml` has no French, so every
code name is written in English only. `ddi2sdmx` does not translate.

#### Exercise 3 (O3, O4)

```console
$ ddi2sdmx inspect Survey_series.xml --write-config series_2024.toml
Starter config written to series_2024.toml
...
```

```toml title="series_2024.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2024"
dimensions = ["SEX"]
validate = true
output_sdmx = "series_2024_DSD.xml"
```

```console
$ ddi2sdmx convert --config series_2024.toml
SDMX validation passed.
...
Dimensions     : 1
Attributes     : 1
...
$ ddi2sdmx convert --config series_2024.toml \
    --format sdmx-json-2.0 --output-sdmx series_2024.json
SDMX validation passed.
...
```

#### Exercise 4 (O4)

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("series_2024.toml")
settings["output_sdmx"] = "from_python.xml"
result = convert(**settings)
print(result.stats.n_dimensions, result.stats.n_attributes)
```

Expected output:

```text
1 1
```

### Quiz

#### Question 1 (O1): You give `--lang fr --lang en`. Which language is primary?

**B.** The first `--lang` is the primary language.

#### Question 2 (O1): A code has an English name and no French one. You ask for `--lang en --lang fr`. What is written?

**A.** `ddi2sdmx` never invents a translation. Add the French label
to the DDI file.

#### Question 3 (O2): Your registry only reads SDMX 2.1. Which option?

**B.** `--validate` then checks the output against the SDMX-ML 2.1
schema.

#### Question 4 (O3): What does `inspect --write-config` put in the file as comments?

**B.** You choose by uncommenting: a wave, and the dimensions.

#### Question 5 (O4): `series.toml` asks for English and French. You run `convert --config series.toml --lang en`. Which languages are written?

**B.** An option given on the command line wins over the file.

#### Question 6 (O4): A config file in `configs/` reads its DDI file from `../data/survey.xml`. From which folder must you run it?

**C.** Paths in a config file are relative to the file itself.

---

## [Module 6: Survey waves and series](module-06-waves.md)

### Exercises

#### Exercise 1 (O1)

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

#### Exercise 2 (O2)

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

#### Exercise 3 (O3)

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

#### Exercise 4 (O4)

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

#### Exercise 5 (O5)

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

### Quiz

#### Question 1 (O1): What makes `Survey_series.xml` a series file?

**B.** A series file has one PhysicalInstance per wave, year or
quarter, side by side or inside a DDI-L Group. `inspect` lists them
in its Waves table.

#### Question 2 (O1): `inspect Survey_series.xml` says `Variables : 3`, but with `--physical-instance pi-2024` it says `Variables : 2`. Why?

**B.** The file has three variables; each wave uses two of them.

#### Question 3 (O2): You convert the wave `pi-2025`, labelled Survey 2025, without `--dsd-id`. What is the DSD's ID?

**C.** With a wave, the DSD takes the wave's label as its name and,
made into an SDMX ID, as its ID. `SURVEY_SERIES`, from the file
name, is the ID without a wave.

#### Question 4 (O2): Which of these does not select the 2025 wave?

**C.** The ID must match exactly, case included. A label matches in
any language the file has, ignoring case.

#### Question 5 (O2): You convert the 2024 wave with `--dimension SEX --dimension REGION`. What happens?

**B.** Only the wave's variables are used, so `REGION` is unknown:
`Unknown dimension variable(s): REGION.` This is why each wave
needs its own settings.

#### Question 6 (O3): You convert `Survey_series.xml` with no `--physical-instance`. What happens?

**D.** It is a warning, not an error, so a script carries on. The
DSD fits neither wave's data.

#### Question 7 (O4): On the command line, you give `--dataflow-id DF_SVY_2025` without `--dataflow`. What does the output hold?

**B.** On the command line, `--dataflow-id` writes the Dataflow
even without `--dataflow`. From Python, pass `dataflow=True` as
well.

#### Question 8 (O4): The 2026 wave arrives. You keep one config file per wave. What do you do?

**B.** The 2025 file stays as it was, so the 2025 structure can be
rebuilt the same way, and the 2026 choices are on record too.

#### Question 9 (O5): In Python, where do you get the wave IDs to loop over?

**A.** `inspect_file()` reads the file and lists every wave. Give
each `wave.id` to `convert(physical_instance=...)`.

---

## [Module 7: Reuse existing codelists and concepts](module-07-reuse.md)

### Exercises

#### Exercise 1 (O1, O2)

```toml title="series_2024.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2024"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_2024_DSD.xml"
```

```console
$ ddi2sdmx suggest --config series_2024.toml
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)

# Paste into the config, keeping the ones you agree with:
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
$ ddi2sdmx suggest --config series_2024.toml --reuse-from LFS_DSD.xml
1.00  codelist  CL_SEX -> IE_CSO:CL_SEX(1.0.0)  (all 2 codes are in it, exactly; 2 of 2 names agree)
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)
1.00  concept   SEX -> IE_CSO:CS_LFS(1.0.0).SEX  (same ID)
...
```

The built-in references are the SDMX common set. `CL_DECIMALS` has codes
`1` and `2`, but named One and Two: no name agrees, so it is not
proposed. The LFS codelist has the same codes with the same names, so it
is proposed once `LFS_DSD.xml` is among the references. `INCOME` gets
no proposal: it has no codelist, and no reference concept has its ID or
name.

#### Exercise 2 (O3, O4)

```console
$ ddi2sdmx convert --config series_2024.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)" \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 0
Dimensions     : 1
Attributes     : 1
Questions linked: 0
```

Then list what the file holds, with `show()` from section 4:

```python
show("series_2024_DSD.xml")
```

Expected output:

```text
Codelists: []
SEX: concept EXAMPLE:CS_SURVEY_2024(1.0.0).SEX, codelist IE_CSO:CL_SEX(1.0.0)
INCOME: concept EXAMPLE:CS_SURVEY_2024(1.0.0).INCOME
OBS_VALUE: concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE
```

None. The 2024 wave has one coded variable, `SEX`, and its codelist is
now a reference. The summary says so too: `Codelists: 0` counts the
codelists written.

#### Exercise 3 (O4)

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_REGION=IE_CSO:CL_REGION(1.0.0)"
Cannot reuse codelist IE_CSO:CL_REGION(1.0.0) for CL_REGION: it lacks codes N, S that CL_REGION uses.
```

The conversion stops with exit code 1 and writes nothing new. The Irish
regions are `01` to `08`; the series uses `N` and `S`. `suggest` with
`--reuse-from LFS_DSD.xml` never proposed `CL_REGION`: that was the
warning. A shared region codelist has to hold every region of every
survey that uses it.

#### Exercise 4 (O5)

```toml title="series_2024.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2024"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_2024_DSD.xml"
reuse_from = ["LFS_DSD.xml"]
reuse_codelists = { CL_SEX = "IE_CSO:CL_SEX(1.0.0)" }
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

```console
$ ddi2sdmx convert --config series_2024.toml
SDMX validation passed.
...
Dimensions     : 1
Attributes     : 1
...
```

The output is the same as in Exercise 2, and the next person to run the
file gets it too.

### Quiz

#### Question 1 (O1): Why refer to `SDMX:CL_FREQ(1.0)` instead of writing your own frequency codelist?

**B.** Reuse is about meaning: one shared codelist, not ten copies
that must be compared by hand. A local codelist is still valid SDMX.

#### Question 2 (O1): Which of these does `ddi2sdmx` not have built in?

**D.** No sex codelist is built in. The built-in set is
`CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`, `CL_OBS_STATUS`,
`CL_UNIT_MULT` and the cross-domain concepts. Any other codelist comes
from a file given with `--reuse-from`.

#### Question 3 (O2): `suggest` prints `0.50 codelist CL_STATUS -> ...` with the evidence `all 4 codes are in it, exactly; 0 of 4 names agree`. What does it mean?

**B.** The code IDs are the same, but no name agrees. Identical code
IDs count for half the score, matching names for the rest. `1` can
mean Male in one list and Employed in another.

#### Question 4 (O3): You convert with `--reuse` set to `CL_SEX=IE_CSO:CL_SEX(1.0.0)`. What is in the output?

**C.** The reused codelist is left out of the message, and the
component's codelist reference points at the target.

#### Question 5 (O3): You type `--reuse-concept OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE` in bash without quotes. What happens?

**B.** Bash stops with a syntax error: brackets mean something to
the shell, so `ddi2sdmx` never runs. Put the whole `LOCAL=REF` in
double quotes.

#### Question 6 (O4): `--reuse` set to `CL_SEX=IE_CSO:CL_SEX(1.0.0)` stops with `is not in the references`. What is missing?

**B.** `--reuse-from` with the file that defines it. Only the SDMX
common set is built in; any other codelist must come from an SDMX-ML
file, such as the output of the LFS conversion.

#### Question 7 (O4): Why does `ddi2sdmx` refuse to reuse a codelist that lacks a code the variable uses?

**A.** Data with that code could not be checked against the
codelist. A reused codelist must hold every code the variable uses,
or the structure would not fit the survey's own data.

#### Question 8 (O5): `series.toml` sets `reuse_concepts` for `OBS_VALUE`. You run it with `--reuse-concept` for `SEX` on the command line. Which concepts are reused?

**B.** As for `--dimension`, an option on the command line replaces
the setting from the file. Put every reuse on the command line, or
none.

---

## [Module 8: Mapping rules, keys from data, and proofs](module-08-mapping-rules.md)

### Exercises

#### Exercise 1 (O1, O2)

The specific rule must come first: a variable takes the first rule it
meets.

```toml title="office.toml"
# Education is published on its own, never in the key.
[[rule]]
when = { name = "education*" }
role = "attribute"

# Every other coded variable identifies a row.
[[rule]]
when = { coded = true }
role = "dimension"
```

```console
$ ddi2sdmx mapping office.toml --physical LFS.xml
Employment Status    dimension  rule 2
Sex                  dimension  rule 2
Age                  attribute  no rule
Region               dimension  rule 2
Education Level      attribute  rule 1
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --mapping office.toml --output-sdmx LFS_office.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 0
```

Three dimensions: `Employment Status`, `Sex` and `Region`. `Age` matches
no rule, so it becomes an attribute.

#### Exercise 2 (O2)

```toml title="swapped.toml"
[[rule]]
when = { coded = true }
role = "dimension"

[[rule]]
when = { name = "education*" }
role = "attribute"
```

```console
$ ddi2sdmx mapping swapped.toml --physical LFS.xml
Employment Status    dimension  rule 1
Sex                  dimension  rule 1
Age                  attribute  no rule
Region               dimension  rule 1
Education Level      dimension  rule 1
Rules that match no variable: 2
```

`Education Level` is now a dimension: it is coded, so rule 1 takes it
before rule 2 is tried. `Rules that match no variable: 2` shows that
rule 2 never decides anything. An earlier rule hides it.

#### Exercise 3 (O3)

The targets are in `series_2024.xml`, so give it with `--reuse-from`:

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --mapping rules.toml --reuse-from series_2024.xml \
    --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 3
Dimensions     : 2
Attributes     : 3
Questions linked: 0
```

```python
import xml.etree.ElementTree as ET

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
root = ET.parse("LFS_DSD.xml").getroot()
print([cl.get("id") for cl in root.iter(f"{STR}Codelist")])
```

Expected output:

```text
['CL_EMPLOYMENT_STATUS', 'CL_REGION', 'CL_EDUCATION_LEVEL']
```

`CL_SEX` is not written: the `SEX` dimension refers to
`EXAMPLE:CL_SEX(1.0.0)`, whose codes 1 and 2 are the ones the survey
uses. The attributes keep their own codelists. No warning this time: all
three rules match a variable of `LFS.xml`.

#### Exercise 4 (O4)

`Sex` and `Region` no longer identify a row: `1,01` appears twice, once
for the employed and once for the unemployed. All three coded columns
are needed, listed in the order of the DDI file.

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_2020_status.csv --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 0
Key from data  : Employment Status, Sex, Region
```

#### Exercise 5 (O5)

```console
$ ddi2sdmx prove
...
codelist-ids     NCNameIDType         proved
...
```

`codelist-ids` proves that every codelist ID of the shape `ddi2sdmx`
writes, `CL_` and then capitals, digits, `_` or `-`, is a valid
`NCNameIDType`, for every possible ID.

```python
from ddi2sdmx.proofs import Theorem, prove

for both_ways in (False, True):
    result = prove(
        Theorem(
            "upload-ids",
            r"[A-Z][A-Z0-9_]*",
            "NCNameIDType",
            "colleague's script",
            both_ways=both_ways,
        )
    )
    print(result.proved, result.direction, result.counterexample)
```

Expected output:

```text
True None None
False too strict ...
```

One way, it is proved: every ID the script accepts is valid. Both ways,
it fails as `too strict`: Z3 finds a valid ID that the script refuses,
such as `a`, because SDMX allows lowercase letters. The script never lets
an invalid ID through, but it may refuse a valid one from another agency.

### Quiz

#### Question 1 (O1): A variable meets the conditions of rule 2 and of rule 4. Which rule decides what it becomes?

**B.** Rules are tried from the top, and a variable takes the first
one it meets. Put specific rules before general ones.

#### Question 2 (O1): Your mapping file makes `SEX` a dimension. No rule matches `Education Level`. What does it become?

**B.** Once the file makes a variable a dimension, every variable no
rule matches becomes an attribute.

#### Question 3 (O2): `ddi2sdmx mapping` ends with `Rules that match no variable: 2`. What does it mean?

**C.** It is a note on standard error, and the command succeeds. The
rule may be for another survey, or hidden by an earlier rule, or have
a typo in its pattern: try it on the other files it is meant for.

#### Question 4 (O3): A rule matches every numeric variable and has a `codelist` key. What happens when you convert `LFS.xml`?

**C.** Only a coded variable can refer to a codelist. The message
names the rule by its place in the file, for example: `Rule 2 reuses
codelist ... for Age, which has no codelist.`

#### Question 5 (O3): A rule reuses `EXAMPLE:CL_SEX(1.0.0)`, and you convert without `--reuse-from series_2024.xml`. What happens?

**A.** The target must be in the built-in SDMX common set or in a
file given with `--reuse-from`. `ddi2sdmx` never swaps an artefact it
cannot check.

#### Question 6 (O4): In a data file, `Age` differs on every row, and so do `Sex` and `Region` together. Which dimensions does `--key-from` choose?

**B.** `Age` alone is a key, but it has no codelist. `--key-from`
takes the smallest key made of coded variables.

#### Question 7 (O4): You give `--dimension SEX` and `--key-from lfs_2020.csv`. What are the dimensions?

**B.** `--key-from` is used only when you give no dimensions, by
`--dimension` or by a rule. A warning says it is not used, and the
summary has no `Key from data` line.

#### Question 8 (O5): What does `ddi2sdmx prove` show that `--validate` does not?

**B.** `--validate` checks the file you have. A proof covers every
string, including the ones no test tried.

#### Question 9 (O5): A proof prints `FAILS (too strict: 'a')`. What is wrong with the check?

**B.** `too strict` means a valid value is refused; `too loose` means
an invalid one is accepted. Both fail, and `prove` exits with code 1.

---

## [Module 9: Provenance: where each part came from](module-09-provenance.md)

### Exercises

#### Exercise 1 (O1, O2)

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
    --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.ttl --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

In `LFS_EMP_prov.ttl`, the dimension points at its DDI variable, and the
variable's entity gives its place in `LFS.xml`:

<!-- docs-test: excerpt LFS_EMP_prov.ttl -->

```turtle
<urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).EMPLOYMENT_STATUS> a prov:Entity ;
    prov:wasDerivedFrom <urn:ddi:ie.cso:V_EMPSTAT:1.0.0> ;
    prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
    ddi2sdmx:sdmxType "Dimension" .

<urn:ddi:ie.cso:V_EMPSTAT:1.0.0> a prov:Entity ;
    ddi2sdmx:byteEnd 3186 ;
    ddi2sdmx:byteStart 2525 ;
    ddi2sdmx:ddiId "V_EMPSTAT" ;
    ddi2sdmx:ddiType "Variable" ;
    ddi2sdmx:inFile ddi2sdmx:source_LFS ;
    ddi2sdmx:line 38 .
```

The variable is `urn:ddi:ie.cso:V_EMPSTAT:1.0.0`, on line 38 of `LFS.xml`,
bytes 2525 to 3186. The DSD is still called `LFS`: its ID comes from the
input file's name, not the output's.

#### Exercise 2 (O1, O3)

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
    --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.jsonld
...
```

```python
from rdflib import Graph
from rdflib.compare import isomorphic

turtle = Graph().parse("LFS_EMP_prov.ttl")
jsonld = Graph().parse("LFS_EMP_prov.jsonld")
print(len(turtle) == len(jsonld), isomorphic(turtle, jsonld))
```

Expected output:

```text
True True
```

The two files are two spellings of the same statements: the `.jsonld`
name is the only difference.

#### Exercise 3 (O2, O3)

```python
import hashlib

from rdflib import Graph, Literal, Namespace

PROV = Namespace("http://www.w3.org/ns/prov#")
DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

graph = Graph().parse("LFS_EMP_prov.ttl")
source = graph.value(predicate=PROV.value, object=Literal("LFS.xml"))
with open("LFS.xml", "rb") as file:
    archived = hashlib.sha256(file.read()).hexdigest()
print(archived == str(graph.value(source, DDI2SDMX.sha256)))

for code in sorted(graph.subjects(DDI2SDMX.sdmxType, Literal("Code"))):
    if "CL_SEX(1.0.0)." in code:
        ddi = graph.value(code, PROV.wasDerivedFrom)
        print(code.split(".")[-1], graph.value(ddi, DDI2SDMX.ddiId),
              "line", graph.value(ddi, DDI2SDMX.line))
```

Expected output:

```text
True
1 CL_SEX/1 line 156
2 CL_SEX/2 line 157
```

The SHA-256 matches, so it is the same file, to the byte. Codes `1` and
`2` are on lines 156 and 157.

#### Exercise 4 (O4)

```console
$ ddi2sdmx prov load --db prov_db LFS_EMP_prov.ttl
file:///LFS_EMP_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)"
CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_EMP_prov.ttl
CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N"
Code cl-region/N  Survey_series.xml:37 bytes 4755-5020  in file:///series_2025_prov.ttl
```

Two conversions of `LFS.xml` are in the store, and both wrote `CL_SEX`.
Only the 2025 wave of `Survey_series.xml` has a region, so only its
conversion wrote `CL_REGION`. The codes in `Survey_series.xml` have IDs
of their own, so they get a byte range.

#### Exercise 5 (O5)

```console
$ ddi2sdmx prov query --db prov_db \
    "SELECT ?graph ?sdmx WHERE { \
       GRAPH ?graph { ?sdmx prov:wasDerivedFrom/ddi2sdmx:ddiId ?id } \
       FILTER(STRSTARTS(?id, 'cl-region')) \
     } ORDER BY ?graph ?sdmx"
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).S
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_REGION(1.0.0)
```

Three items, all in the 2025 conversion: the codelist and its two codes.
The 2024 release has no region and does not change.

### Quiz

#### Question 1 (O1): A user asks which DDI codelist the published `CL_EDUCATION_LEVEL` came from. Where is the answer?

**B.** The DSD has only SDMX IDs. The provenance file links
`CL_EDUCATION_LEVEL` to the DDI codelist `CL_EDLEVEL`, with its line
and bytes in `LFS.xml`.

#### Question 2 (O1): You run `convert` with `--output-prov LFS_prov.jsonld`. What is written?

**C.** A name ending in `.jsonld` gives JSON-LD; a name ending in
`.ttl` gives Turtle. `--format` chooses the SDMX output's format, not
the provenance's.

#### Question 3 (O2): In the provenance graph, what does `prov:wasDerivedFrom` link an SDMX dimension to?

**A.** Every SDMX artefact points at the DDI object it was made from.
A dimension or an attribute points at its variable (or at each
variable, when several were merged).

#### Question 4 (O2): Why does the provenance record two hashes of each input file, but not its path?

**B.** A changed byte changes the hashes, so they identify the
content. The provenance records the file's name only, never its
path.

#### Question 5 (O3): You cut a DDI element out of `Survey_series.xml` with its `byteStart` and `byteEnd`, but the text is shifted by a few characters. What went wrong?

**B.** In text mode, Python counts characters, and a character such
as the `ê` of `Enquête` takes two bytes in UTF-8. Read the file in
binary mode, slice, then decode.

#### Question 6 (O4): `prov trace` prints two lines for the same SDMX URN. Why?

**C.** One line per graph that mentions the item. Loading a file of
the same name replaces its graph, so the store never holds one file
twice.

#### Question 7 (O5): You want each answer of a `prov query` to say which conversion it came from. What do you add to the query?

**B.** Each provenance file is a named graph; `GRAPH ?graph` binds its
name. `SERVICE` is refused: queries stay local.

---

## [Module 10: Reproducible releases and the store](module-10-store.md)

### Exercises

#### Exercise 1 (O1, O2)

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --format sdmx-json-2.0 --canonical \
    --prepared 2025-01-02T09:00:00Z --output-sdmx survey_a.json
...
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --format sdmx-json-2.0 --canonical \
    --prepared 2025-01-02T09:00:00Z --output-sdmx survey_b.json
...
```

```python
from pathlib import Path

from ddi2sdmx import convert

print(Path("survey_a.json").read_bytes() == Path("survey_b.json").read_bytes())
as_json = convert(
    "Survey_series.xml",
    physical_instance="pi-2025",
    agency_id="EXAMPLE",
    output_format="sdmx-json-2.0",
)
as_xml = convert("Survey_series.xml", physical_instance="pi-2025", agency_id="EXAMPLE")
print(as_json.content_ids().root == as_xml.content_ids().root)
```

Expected output:

```text
True
True
```

The fixed time makes the bytes repeatable; the content ID ignores the
format and the header, so it is the same for both formats.

#### Exercise 2 (O3)

```toml title="series_1.0.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en"]
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.0"
prepared = 2025-01-02T09:00:00Z
validate = true
```

```toml title="series_1.0.1.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.1"
prepared = 2025-04-01T09:00:00Z
validate = true
```

```console
$ ddi2sdmx store record --db survey.db --config series_1.0.toml \
    --subject EXAMPLE:SURVEY --valid-from 2025-01-01
lineage 048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d
517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
$ ddi2sdmx store record --db survey.db --config series_1.0.1.toml \
    --subject EXAMPLE:SURVEY --valid-from 2025-04-01
lineage aabf7fcfaa94da8449a0ef2a5e7b26abbd1722bd49d08c6df777db135ca0ec29
ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
$ ddi2sdmx store history --db survey.db --subject EXAMPLE:SURVEY
517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. ...  recorded ...  superseded ...
517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. 2025-04-01T00:00:00+00:00  recorded ...
ff18de3ed8da9cd3  valid 2025-04-01T00:00:00+00:00 .. ...  recorded ...
```

The second line: 1.0.0 (`517067746324ffb0`) is valid from 2025-01-01
up to 2025-04-01. The first line, with no end, was superseded when
1.0.1 was recorded.

#### Exercise 3 (O4)

```console
$ ddi2sdmx store diff --db survey.db \
    517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891 \
    ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
changed  codelist/CL_REGION
changed  codelist/CL_SEX
changed  conceptscheme
changed  context
changed  datastructure
```

The two codelists, the concept scheme and the DSD gained French names;
`context` holds the languages and the version. Nothing was added or
removed. Only names changed, so by SDMX semantic versioning it is a
patch: 1.0.0 becomes 1.0.1
([Module 11](module-11-batch-and-registry.md) teaches the rules).

```console
$ ddi2sdmx store as-of --db survey.db --subject EXAMPLE:SURVEY \
    --valid-at 2025-02-15 --output-sdmx audit.xml
517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
```

```python
from pathlib import Path

print(b'xml:lang="fr"' in Path("audit.xml").read_bytes())
```

Expected output:

```text
False
```

The root is that of 1.0.0, the English-only release.

#### Exercise 4 (O5)

Use the `lineage` line that `record` printed for 1.0.0:

```console
$ ddi2sdmx store lineage --db survey.db \
    048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d \
    --check Survey_series.xml
048e4f4e16527bf0  output    ...
a6bdf85959df00d4  message   {"id": "517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891"}
...
matches       Survey_series.xml
$ ddi2sdmx store verify --db survey.db
All objects match their hashes.
```

`matches`: the file is the one 1.0.0 was made from, and
`series_1.0.toml` holds the settings, so the release can be rebuilt.
`verify` shows nothing in the store has changed since it was recorded.

### Quiz

#### Question 1 (O1): You run the same conversion twice, a minute apart, with no `--prepared` and no `SOURCE_DATE_EPOCH`. What differs between the two files?

**B.** The message ID is a fingerprint of the structures, so it is
the same. Only the time of writing differs; `--prepared` fixes it.

#### Question 2 (O1): `SOURCE_DATE_EPOCH` is set, and you also give `--prepared 2027-01-01T00:00:00Z`. Which time is written?

**B.** `--prepared` (or `prepared` in a config file) comes first,
then `SOURCE_DATE_EPOCH`, then the clock.

#### Question 3 (O2): Which of these changes a structure's content ID root?

**D.** A content ID hashes the content of the artefacts only: not
the format, the header or the layout of the file. French labels
change the content.

#### Question 4 (O3): A line of `store history` ends in `superseded` and a time. What does it mean?

**B.** The store never erases a fact. A recording that contradicts
it marks it superseded, and records again whatever part of it still
holds.

#### Question 5 (O4): A new release changes only `artefact_version`, from 1.0.0 to 1.1.0. What does `store diff` list?

**B.** The version is kept in `context`. The codelists, concept
scheme and DSD have the same content, so the same hashes, and are
not listed.

#### Question 6 (O4): An auditor asks which structure you published as valid for June 2020, as you knew it in January 2021. Which options answer?

**B.** `--valid-at` is the time in the real world the release
applies to; `--known-at` is the time of what you believed. Without
`--known-at`, `as-of` answers with what you believe today, which
may include later corrections.

#### Question 7 (O5): `store lineage ... --check LFS.xml` prints `changed LFS.xml` and exits with 1. What does it tell you?

**B.** The lineage keeps the hash of each input file. A file that
was not an input is reported as `not an input`; a damaged store is
what `store verify` finds.

#### Question 8 (O5): What does `store verify` check?

**B.** It re-hashes every object. A change on disk shows as
`changed:` and the hash, with exit code 1.

---

## [Module 11: Many conversions, and publishing to a registry](module-11-batch-and-registry.md)

### Exercises

#### Exercise 1 (O1, O2)

```toml title="survey_en.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en"]
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "survey_en.xml"
```

```toml title="survey_bi.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "survey_bi.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx batch survey_en.toml survey_bi.toml lfs_emp.toml \
    --workers 2 --cache-dir cache
3 conversions (auto: processes).
ok      ...s  survey_en.toml  survey_en.xml
ok      ...s  survey_bi.toml  survey_bi.xml
FAIL    ...s  lfs_emp.toml  Unknown dimension variable(s): EMPLOYMNET_STATUS. Use the DDI-L variable names.
2 done, 1 failed.
```

`lfs_emp.toml` failed: `EMPLOYMNET_STATUS` is a typo for
`EMPLOYMENT_STATUS`. The two survey configs still ran and wrote their
files, and the exit code is 1. Fix the dimension:

```toml title="lfs_emp.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "EMPLOYMENT_STATUS"]
validate = true
output_sdmx = "lfs_emp.xml"
```

```console
$ ddi2sdmx batch survey_en.toml survey_bi.toml lfs_emp.toml \
    --workers 2 --cache-dir cache
3 conversions (auto: processes).
ok      ...s  survey_en.toml  survey_en.xml
ok      ...s  survey_bi.toml  survey_bi.xml
ok      ...s  lfs_emp.toml  lfs_emp.xml
3 done, 0 failed.
```

#### Exercise 2 (O3)

```python
from collections import Counter
from pathlib import Path

from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

changes = compare(
    snapshot(Path("survey_en.xml").read_bytes()),
    snapshot(Path("survey_bi.xml").read_bytes()),
)
print(Counter(change.level for change in changes))
print(changes[0])
print(bump("1.0.0", level_of(changes)))
```

Expected output:

```text
Counter({'patch': 11, 'minor': 1})
minor  Dataflow EXAMPLE:DF_SURVEY_2025: new artefact
1.1.0
```

The eleven patches are the French names, of the codelists, codes,
concepts and DSD. The new Dataflow is a whole new artefact: minor. The
most serious change sets the level, so the next version is 1.1.0.
Without the Dataflow, it would be 1.0.1.

#### Exercise 3 (O4)

<!-- docs-test: registry survey_en.xml -->

```console
$ ddi2sdmx plan --config survey_bi.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --json
{
  "registry": "fmr https://fmr.example.org/ws/public/sdmxapi/rest",
  "dsd": "EXAMPLE:SURVEY_2025",
  "remote_version": "1.0.0",
  "level": "minor",
  "proposed_version": "1.1.0",
  "changes": [
    {
      "level": "minor",
      "artefact": "Dataflow EXAMPLE:DF_SURVEY_2025",
      "what": "new artefact"
    },
    ...
  ]
}
```

`level` is `minor` and `proposed_version` is `1.1.0`, as in Exercise 2,
but against what the registry really holds. `survey_bi.toml` gives no
version, so its `artefact_version` is 1.0.0; that only counts for a
first publication. Here the registry has the DSD, so `plan` raises the
registry's version, `remote_version`.

#### Exercise 4 (O5)

<!-- docs-test: skip reads a token from the keyboard -->
<!-- docs-test: env DDI2SDMX_REGISTRY_TOKEN=example -->

```bash
read -rs DDI2SDMX_REGISTRY_TOKEN   # paste the token, then Enter
export DDI2SDMX_REGISTRY_TOKEN
```

First without `--yes`, to see what would be sent:

```console
$ ddi2sdmx apply --config survey_bi.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest
Registry : dotstat https://nsi.example.org/rest
DSD      : EXAMPLE:SURVEY_2025 (registry has 1.0.0)
Changes  : 12 (minor)
  minor  Dataflow EXAMPLE:DF_SURVEY_2025: new artefact
...
Version  : 1.0.0 -> 1.1.0

Nothing sent. Run again with --yes to submit 5014 bytes to https://nsi.example.org/rest/structure.
```

Then for real, and remove the token:

```console
$ ddi2sdmx apply --config survey_bi.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest --yes
...
Version  : 1.0.0 -> 1.1.0
...
Published EXAMPLE:SURVEY_2025 1.1.0 to https://nsi.example.org/rest/structure.
```

```bash
unset DDI2SDMX_REGISTRY_TOKEN
```

For a .Stat Suite, `apply` sends SDMX-ML 2.1, the format its NSI web
service accepts, to `https://nsi.example.org/rest/structure`. The token
was typed in answer to `read`, so it is in no file, no command line and
no shell history.

### Quiz

#### Question 1 (O1): You run `ddi2sdmx batch` with `--executor auto` on the usual Python, which has the GIL. How do the conversions run?

**C.** `auto` uses threads only on a Python without the GIL. With
the GIL, only one thread runs Python code at a time, so `batch`
uses processes.

#### Question 2 (O1): With `--cache-dir cache`, which change makes the next conversion read the DDI file again?

**D.** The cache key is a hash of the input bytes, with the reading
settings, the limits and the `ddi2sdmx` version. The dimensions, the
format and a second language do not change what is read. Changing
the first language would also read the file again.

#### Question 3 (O2): You run `batch` on four configs, and the second one names a wave that is not in its file. What happens?

**B.** One failing conversion does not stop the others, and the
results are printed in the order given. Any failure makes the exit
code 1.

#### Question 4 (O2): `ddi2sdmx batch a.toml b.toml` exits with code 2 and converts nothing. What is the likely cause?

**B.** Exit code 2 means the command line itself was wrong, such as
a config file that does not exist. A misspelt setting also stops
everything, but with code 1; an unknown dimension or a failed
validation fails one conversion only.

#### Question 5 (O3): The registry has a DSD at 2.3.1. Your new release removes one code from a codelist and adds French names. Which version do you publish?

**C.** Removing a code is major: data that uses it is no longer
valid. The most serious change sets the level, and a major bump
gives 3.0.0.

#### Question 6 (O3): What does `compare(old, new)` do with a Dataflow that is in `old` and not in `new`?

**B.** `ddi2sdmx` publishes and never deletes, so only what is in the
new release is compared with the registry.

#### Question 7 (O4): What does `ddi2sdmx plan` send to the registry?

**B.** `plan` only reads. `apply` is the command that sends, and
only with `--yes`.

#### Question 8 (O4): `plan` says `not in the registry yet` for a structure you published last month. What do you check first?

**A.** The registry answers "not found" for a DSD it does not have.
A wrong path that answers with a web page stops `plan` with
`check --registry`, but one that reaches another SDMX service, or the
wrong registry, looks just like a DSD it does not have.
`artefact_version` plays no part in the lookup, which uses the agency
and the DSD ID.

#### Question 9 (O5): Where do you give `apply` the FMR password?

**C.** Credentials come only from the environment. A config file is
shared and kept in version control; a command line, URL included, is
kept in the shell history and visible in the list of processes. There
is no `password` setting and no `--password` option.

#### Question 10 (O5): `apply --yes` stops with `The registry already has different content at these versions`. What happened?

**B.** A published version never changes. Remove or rename the
artefact the message names in the registry, then run `apply` again.

---

## [Module 12: Capstone: three releases, start to finish](module-12-capstone.md)

### Exercises

#### Exercise 1 (O1)

Look first. `LFS.xml` has one wave and five variables, four of them
coded:

```console
$ ddi2sdmx inspect LFS.xml
File      : LFS.xml (DDI-L 3.3)
Agency    : ie.cso
Variables : 5
...
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       Employment Status            Code         3      1  Employment Status
  dim       Sex                          Code         2      1  Sex
  attr      Age                          Numeric      -      1  Age
  dim       Region                       Code         8      1  Region
  dim       Education Level              Code         5      1  Education Level
```

The file's agency, `ie.cso`, is in the reverse-domain form DDI asks for.
The CSO's SDMX agency is `IE_CSO`, so every command below gives
`--agency IE_CSO`.

In the table, no two of `Sex`, `Region` and `Employment Status` identify
a row: `Sex` and `Region` give `1,01` twice, once per employment status,
and the other pairs repeat too. All three together do. `Education Level`
is not in the table, and `Age` has no codelist. Check it against the
data, with no dimensions given:

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_table.csv --output-sdmx key_check.xml
...
Dimensions     : 3
Attributes     : 2
Questions linked: 0
Key from data  : Employment Status, Sex, Region
```

Put every choice in the config file. You could write
`key_from = "lfs_table.csv"` instead of the list, but not both: with
both, the list wins and a warning says `key_from` is not used. The list
keeps the decision even when next year's extract has other columns.

```toml title="lfs_release.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
dataflow = true
validate = true
output_sdmx = "lfs_release.xml"
```

```console
$ ddi2sdmx convert --config lfs_release.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 3
$ ddi2sdmx convert --config lfs_release.toml \
    --format sdmx-json-2.0 --output-sdmx lfs_release.json
SDMX validation passed.
...
Questions linked: 3
```

Count the names by language, and read the JSON as the partner's portal
will:

```python
import json
import xml.etree.ElementTree as ET

COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"

names = list(ET.parse("lfs_release.xml").getroot().iter(f"{COM}Name"))
print(sum(name.get(LANG) == "en" for name in names), "names in English")
print([name.text for name in names if name.get(LANG) == "fr"])

with open("lfs_release.json", encoding="utf-8") as file:
    doc = json.load(file)
dsd = doc["data"]["dataStructures"][0]
dimensions = dsd["dataStructureComponents"]["dimensionList"]["dimensions"]
print(doc["meta"]["contentLanguages"], [d["id"] for d in dimensions])
print([flow["id"] for flow in doc["data"]["dataflows"]])
```

Expected output:

```text
31 names in English
['Concepts pour LFS', "Valeur de l'observation"]
['en', 'fr'] ['EMPLOYMENT_STATUS', 'SEX', 'REGION']
['DF_LFS']
```

For the note: the only French names are the two `ddi2sdmx` writes
itself. `LFS.xml` has no French, and `ddi2sdmx` never translates, so the
partner sees every other name in English. The fix is at the source: the
survey team adds French labels to the DDI file, and the same config then
writes them. The dimensions follow the order of the variables in
`LFS.xml`, not the order of the list
([How the mapping works](../concepts/mapping.md)).

#### Exercise 2 (O2, O3)

The rules of [Module 8](module-08-mapping-rules.md), with the reuse on
the sex rule:

```toml title="rules.toml"
# Sex identifies every table, with the codes and concept of Survey 2024.
[[rule]]
when = { name = "sex" }
role = "dimension"
codelist = "EXAMPLE:CL_SEX(1.0.0)"
concept = "EXAMPLE:CS_SURVEY_2024(1.0.0).SEX"

# So does the region, whatever the variable is called.
[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

# Numbers describe a row; they never identify it.
[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

```console
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2025
SEX                  dimension  rule 1  concept EXAMPLE:CS_SURVEY_2024(1.0.0).SEX  codelist EXAMPLE:CL_SEX(1.0.0)
REGION               dimension  rule 2
Rules that match no variable: 3
```

Rule 3 matches nothing here: Survey 2025 has no numeric variable. It is
there for the surveys that have one, such as Survey 2024 and its
`INCOME`.

The config file names the mapping file and the file that defines the
targets:

```toml title="series_2025.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
mapping = "rules.toml"
reuse_from = ["series_2024.xml"]
dataflow = true
validate = true
output_sdmx = "series_2025.xml"
```

```console
$ ddi2sdmx convert --config series_2025.toml
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

The warning is the note of the `mapping` command, about rule 3. Now
compare with what the registry holds:

```python
from pathlib import Path

from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

published = snapshot(Path("published_2025.xml").read_bytes())
changes = compare(published, snapshot(Path("series_2025.xml").read_bytes()))
for change in changes:
    print(change)
level = level_of(changes)
version = published.find("DataStructure", "EXAMPLE", "SURVEY_2025").version
print(level, version, "->", bump(version, level))
```

Expected output:

```text
major  ConceptScheme EXAMPLE:CS_SURVEY_2025: concept 'SEX' removed
major  DataStructure EXAMPLE:SURVEY_2025: dimension 'SEX' concept is EXAMPLE:CS_SURVEY_2024.SEX (was EXAMPLE:CS_SURVEY_2025.SEX)
major 1.0.0 -> 2.0.0
```

Two changes, both major, with one cause. The `SEX` dimension now refers
to the 2024 concept: the DSD's dimension points at another concept, and
the 2025 concept scheme no longer holds a `SEX` concept. Anyone who
refers to `EXAMPLE:CS_SURVEY_2025(1.0.0).SEX`, another structure or a
user's mapping, would not find it in the new version. The concept's
version is left out of the comparison, so a scheme that only moves to a
new version is not a change.
`CL_SEX` is not listed: it is no longer in the message, and the
dimension refers to the same `EXAMPLE:CL_SEX` as before. The output, at
1.0.0, must not go out: it would be other content under a version the
registry already holds. Set the version in the config file:

```toml title="series_2025.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
mapping = "rules.toml"
reuse_from = ["series_2024.xml"]
dataflow = true
artefact_version = "2.0.0"
validate = true
output_sdmx = "series_2025.xml"
```

```console
$ ddi2sdmx convert --config series_2025.toml
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.
...
```

Check the release: what it defines, what its dimensions refer to, and
its version:

```python
import xml.etree.ElementTree as ET

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"

root = ET.parse("series_2025.xml").getroot()
print([codelist.get("id") for codelist in root.iter(f"{STR}Codelist")])
for dim in root.iter(f"{STR}Dimension"):
    concept = dim.find(f"{STR}ConceptIdentity").text.split("=")[1]
    codelist = dim.find(f"{STR}LocalRepresentation/{STR}Enumeration")
    print(dim.get("id"), concept, codelist.text.split("=")[1])

release = snapshot(Path("series_2025.xml").read_bytes())
level = level_of(compare(published, release))
new = release.find("DataStructure", "EXAMPLE", "SURVEY_2025").version
print(level, new, bump(version, level) == new)
```

Expected output:

```text
['CL_REGION']
SEX EXAMPLE:CS_SURVEY_2024(1.0.0).SEX EXAMPLE:CL_SEX(1.0.0)
REGION EXAMPLE:CS_SURVEY_2025(2.0.0).REGION EXAMPLE:CL_REGION(2.0.0)
major 2.0.0 True
```

The version is written on every artefact the message defines, so
`CL_REGION` goes to 2.0.0 too, although its codes did not change. The
references to the 2024 artefacts keep their own version, 1.0.0. The
registry already holds them, with `series_2024.xml`; one that did not
would refuse the new structure.

#### Exercise 3 (O4, O5)

Start from the config of Project 1, and add the version, the time and
the provenance:

```toml title="lfs_1.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
dataflow = true
artefact_version = "1.0.0"
prepared = 2026-11-02T09:00:00Z
validate = true
output_sdmx = "lfs_1.0.xml"
output_prov = "lfs_1.0_prov.ttl"
```

```console
$ ddi2sdmx convert --config lfs_1.0.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 3
```

The config's `prepared` wins over `SOURCE_DATE_EPOCH` and the clock:

```python
from pathlib import Path

release = Path("lfs_1.0.xml").read_bytes()
print(b"<mes:Prepared>2026-11-02T09:00:00Z</mes:Prepared>" in release)
```

Expected output:

```text
True
```

Trace the dimension for the note, from the provenance store:

<!-- docs-test: needs pyoxigraph -->

```console
$ ddi2sdmx prov load --db prov_db lfs_1.0_prov.ttl
file:///lfs_1.0_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).EMPLOYMENT_STATUS"
Variable V_EMPSTAT  LFS.xml:38 bytes 2525-3186  in file:///lfs_1.0_prov.ttl
```

Record the release. It is valid from the year the data cover, not from
today:

```console
$ ddi2sdmx store record --db releases.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01
lineage 896e955544f0c5306c3bf126fb67cf6537a53e7107756b30cdbd645fb318e074
5d42c54d44ae4c5b083c330806acf408d35eb0a8b84a1c8ef3ce2040268276e5
$ ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
5d42c54d44ae4c5b  valid 2020-01-01T00:00:00+00:00 .. ...  recorded ...
```

The last line of `record` is the release's root, the first its
lineage's. Check the inputs against the lineage, then the store:

```console
$ ddi2sdmx store lineage --db releases.db \
    896e955544f0c5306c3bf126fb67cf6537a53e7107756b30cdbd645fb318e074 \
    --check LFS.xml --check Ireland_LabourSurvey.xml
896e955544f0c530  output    {"blake3": "3ca55cbf3fe1b826c7015fe38df11fc2c2f17acb0ff3ed782e03bc974ddd817f", "format"...
653e6f82ca30fd80  message   {"id": "5d42c54d44ae4c5b083c330806acf408d35eb0a8b84a1c8ef3ce2040268276e5"}
...
matches       LFS.xml
matches       Ireland_LabourSurvey.xml
$ ddi2sdmx store verify --db releases.db
All objects match their hashes.
```

`store record` converted the config again, on its own. Its output hash,
on the `output` line, is the hash of the file the conversion wrote: the
published file is this release, and the config rebuilds it byte for
byte.

```python
from ddi2sdmx.lineage import file_hash

print(file_hash(Path("lfs_1.0.xml")))
```

Expected output:

```text
3ca55cbf3fe1b826c7015fe38df11fc2c2f17acb0ff3ed782e03bc974ddd817f
```

Now the auditor's copy:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store lineage --db releases.db \
    896e955544f0c5306c3bf126fb67cf6537a53e7107756b30cdbd645fb318e074 \
    --check archive/LFS.xml --check archive/Ireland_LabourSurvey.xml
...
changed       LFS.xml
matches       Ireland_LabourSurvey.xml
```

`changed`: the archive's `LFS.xml` does not have the bytes the release
was made from. That is what the lineage can say. Whether the release can
be rebuilt from it is another question: convert the copy with the same
settings, writing nothing, and compare its root with the recorded one.
`load_config()` gives the arguments of `convert()`, where the DDI file is
`physical_path` and the questions are `questionnaire_path`.

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("lfs_1.0.toml")
settings.update(
    physical_path="archive/LFS.xml",
    questionnaire_path="archive/Ireland_LabourSurvey.xml",
    output_sdmx=None,  # write nothing: the release's files stay as they are
    output_prov=None,
)
rebuilt = convert(**settings)
root = "5d42c54d44ae4c5b083c330806acf408d35eb0a8b84a1c8ef3ce2040268276e5"
print(rebuilt.content_ids().root == root)
print(rebuilt.sdmx_bytes == release)
```

Expected output:

```text
True
True
```

For the note: the copy differs only in its line endings, which change
the bytes but not the content `ddi2sdmx` reads. Release 1.0.0 can be
rebuilt from it, byte for byte. The copy no longer matches the
provenance, though: the hashes and byte ranges recorded there are those
of the original file. Put the original back in the archive.

### Quiz

#### Question 1 (O1): `LFS.xml` has English labels only. You convert it with `--lang en --lang fr`. What is in French in the output?

**C.** `ddi2sdmx` never translates: a name with no French is written
in English only. The fix is a French label in the DDI file.

#### Question 2 (O1): The output of Project 1 passed `--validate`. Which of these does validation not tell you?

**D.** Validation checks that the file is correct SDMX. Whether the
key fits the data is your decision; `--key-from` checks it against a
data file.

#### Question 3 (O1): Your config file lists `dimensions`, and you add `--key-from lfs_table.csv` on the command line. Which dimensions does the DSD get?

**B.** `--key-from` is used only when no dimensions are given, by
`--dimension`, `dimensions` or a mapping rule. The summary then has
no `Key from data` line: check for it.

#### Question 4 (O2): A script converts `Survey_series.xml` without `--physical-instance`, and exits with code 0. What did it write?

**C.** The warning names the waves, and the exit code is 0, so a
script carries on. Give the wave, as Project 2 does with
`physical_instance`.

#### Question 5 (O2): A mapping rule refers to `EXAMPLE:CL_SEX(1.0.0)`, and the conversion stops with `is not in the references`. What is missing?

**B.** A reused artefact must be in the built-in SDMX common set or in
a file given with `reuse_from` (`--reuse-from`). The message names
`reuse_codelists` even when a rule asked for the reuse.

#### Question 6 (O3): The registry holds version 1.2.0. `compare()` lists one minor and two patch changes. Which version do you publish?

**C.** `level_of()` gives the highest level, minor, and
`bump("1.2.0", "minor")` gives 1.3.0. The patch changes go out with it.

#### Question 7 (O3): Which of these changes is major?

**D.** Whoever refers to the removed concept loses it. Names alone
are a patch; an added code or attribute is minor.

#### Question 8 (O3): What does `ddi2sdmx plan` send to the registry?

**B.** `plan` sends nothing. `apply` sends, and only with `--yes`.
Project 2 does what `plan` does, offline.

#### Question 9 (O4): The config file says `prepared = 2026-11-02T09:00:00Z`, and `SOURCE_DATE_EPOCH` is set to 27 October 2026. Which time is in the header?

**B.** `prepared` (or `--prepared`) comes first, then
`SOURCE_DATE_EPOCH`, then the clock.

#### Question 10 (O4): A user asks which DDI variable the published `EMPLOYMENT_STATUS` dimension came from. Where is the answer?

**B.** The DSD holds SDMX IDs only. The provenance links each SDMX
artefact to the DDI object it was made from.

#### Question 11 (O5): `store lineage --check` says `changed` for a copy of `LFS.xml`, but a conversion of the copy gives the release's root. What do you conclude?

**B.** The lineage compares the hash of the file's bytes; the root
is the content ID of what the conversion made. Line endings change
the first and not the second. A damaged store is what `store verify`
finds.

---

## [Module 13: Find variables, codes and concepts](module-13-search.md)

### Exercises

#### Exercise 1 (O1, O2)

```console
$ ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --db office.db
Indexed 27 items from LFS.xml.
Indexed 3 items from Ireland_LabourSurvey.xml.
Indexed 9 items from Survey_series.xml.
$ ddi2sdmx search sexe --db office.db --kind variable
  5.38  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
  5.27  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
```

Both files have one: `Survey_series.xml:variable:v-sex` and
`LFS.xml:variable:V_SEX`. The `LFS.xml` variable is labelled in English
only; it is found because the bilingual labels of `Survey_series.xml`
taught the index that `sexe` goes with `sex`.

#### Exercise 2 (O2, O3)

```console
$ ddi2sdmx search regoin --db office.db --kind codelist
  4.56  codelist  cl-region            Region  [Survey_series.xml:codelist:cl-region]
  4.55  codelist  CL_REGION            Region  [LFS.xml:codelist:CL_REGION]
$ ddi2sdmx search --db office.db --related Survey_series.xml:codelist:cl-region
-> code        Survey_series.xml:code:cl-region/N
-> code        Survey_series.xml:code:cl-region/S
<- codelist of Survey_series.xml:variable:v-region
$ ddi2sdmx search --db office.db --related Survey_series.xml:variable:v-region
-> codelist    Survey_series.xml:codelist:cl-region
-> wave        Survey_series.xml:wave:pi-2025
```

The typo is matched to `region`. `cl-region` has two codes, `N` and `S`,
and is used by the variable `v-region`, which is in the 2025 wave only.

#### Exercise 3 (O4)

```console
$ ddi2sdmx search employment --db office.db --limit 3
  5.06  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
  5.05  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
  5.00  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
$ ddi2sdmx search employment --db office.db --chose LFS.xml:variable:V_EMPSTAT
Recorded: 'LFS.xml:variable:V_EMPSTAT' for 'employment'.
$ ddi2sdmx search --db office.db --train
Learned from 5 pairs: bm25=5.16, coverage=3.00, name=2.00, fuzzy=0.67, vector=2.00, bias=0.00
$ ddi2sdmx search employment --db office.db --limit 3
 10.43  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
  9.61  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
  8.70  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
```

The variable is first. `Employed` went from first to third: it was one
of the 5 results the variable had to beat, and the new weights trust word
counts (`bm25`) much more and spelling (`fuzzy`) less. They apply to
every query now, which is why the team should keep recording choices
before they rely on the order.

#### Exercise 4 (O5)

```python
from ddi2sdmx.search.engine import Catalog

with Catalog("office.db") as catalog:
    for hit in catalog.search("sex", kinds=["variable"]):
        waves = [key for _, kind, key in catalog.neighbours(hit.key) if kind == "wave"]
        print(hit.key, waves)
```

Expected output:

```text
Survey_series.xml:variable:v-sex ['Survey_series.xml:wave:pi-2024', 'Survey_series.xml:wave:pi-2025']
LFS.xml:variable:V_SEX ['LFS.xml:wave:PI_LFS_2020']
```

The series' sex variable is in both waves, and the Labour Force Survey's
in its one wave: a variable the office has kept from one wave to the
next, and a good one to reuse.

### Quiz

#### Question 1 (O1): You run `ddi2sdmx search sex` with no `--file` and no `--db`, and it stops with `Nothing to search`. Why?

**B.** `search` only looks in its index. Give the files with `--file`,
or an index you built earlier with `--db`.

#### Question 2 (O1): What does the key `LFS.xml:code:CL_SEX/2` name?

**B.** A key is `file:kind:ID`, and a code's ID is its codelist and
its value.

#### Question 3 (O2): `sexe` finds the sex variable of the English-only `LFS.xml`, but `femme` does not find its code `Female`. Why?

**B.** Nothing is translated by a model: the pairs come from your own
bilingual labels. Index more bilingual files and the index learns
more pairs.

#### Question 4 (O2): A script must tell a search with results from one without. What does it check?

**B.** No match is not an error: the exit code is 0 either way.

#### Question 5 (O3): `--related LFS.xml:codelist:CL_SEX` prints `<- codelist of LFS.xml:variable:V_SEX`. What does that line tell you?

**B.** `<-` means the other item links to this one, and
`codelist of` says how: `CL_SEX` is the codelist of the variable
`V_SEX`.

#### Question 6 (O4): You record one choice for `sex` and train. Why does a search for `employment` now give a different order?

**B.** Training does not store an answer per query: it changes the six
weights that rank every search. Record many choices, over many
queries, before you train. Training again on the same choices gives
the same weights: each run starts from the defaults.

#### Question 7 (O5): Which `Catalog` method shows which other words a query word also matches?

**C.** `expand()` gives each query word with its close spellings and
learned translations: `{'sexe': ['sex']}`.

---

## [Module 14: Files you did not write](module-14-untrusted-files.md)

### Exercises

#### Exercise 1 (O1)

```python
from pathlib import Path

series = Path("Survey_series.xml").read_text(encoding="utf-8")
declaration, rest = series.split("\n", 1)
doctype = '<!DOCTYPE FragmentInstance [\n  <!ENTITY x "' + "x" * 50_000 + '">\n]>\n'
Path("blowup.xml").write_text(
    declaration + "\n" + doctype + rest.replace("Sex of person", "&x;" * 2_000),
    encoding="utf-8",
)
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical blowup.xml --physical-instance pi-2025 \
    --output-sdmx blowup_DSD.xml
blowup.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

The file is refused at once, with exit code 1: its DOCTYPE declares an
entity, so the 100 MB of text is never made. Nothing is written.

#### Exercise 2 (O2)

With 12 objects, the file is refused:

```toml title="partner.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
max_input_mb = 1
max_objects = 12
output_sdmx = "partner_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config partner.toml
The input has more than 12 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

With 13, it converts:

```toml title="partner.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
max_input_mb = 1
max_objects = 13
output_sdmx = "partner_DSD.xml"
```

```console
$ ddi2sdmx convert --config partner.toml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

The 13 objects are two waves, two data relationships, two code lists,
four categories and three variables. The 2024 wave counts: the limit
applies while the whole file is read, before a wave is chosen. In real
use, leave room above your largest file.

#### Exercise 3 (O3, O5)

```toml title="upload.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
sandbox = true
sandbox_memory_mb = 512
sandbox_cpu_seconds = 60
output_sdmx = "upload_DSD.xml"
```

```console
$ ddi2sdmx convert --config upload.toml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

caps = InputLimits(memory_mb=512, cpu_seconds=60)
result = convert(
    "Survey_series.xml", physical_instance="pi-2025", sandbox=True, limits=caps
)
print(result.stats.n_variables)
try:
    convert("bomb.xml", sandbox=True, limits=caps)
except Ddi2SdmxError as exc:
    print(exc.message)
```

Expected output:

```text
2
bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

The caps do not change the result for a good file: the parser needs far
less. The bomb is refused inside the sandbox as soon as its DOCTYPE is
read, before any cap is reached, and `convert()` raises
`Ddi2SdmxError`, as every refusal does in Python.

#### Exercise 4 (O4)

```python
from pathlib import Path

from ddi2sdmx.input_validation import input_errors

names = [
    "LFS.xml",
    "Ireland_LabourSurvey.xml",
    "Survey_series.xml",
    "wrong_agency.xml",
]
for name in names:
    problems = input_errors(Path(name))
    print(name, "valid" if not problems else problems[0])
```

Expected output:

```text
LFS.xml valid
Ireland_LabourSurvey.xml valid
Survey_series.xml valid
wrong_agency.xml line 10: Element '{ddi:reusable:3_3}Agency': [facet 'pattern'] The value 'IE_CSO' is not accepted by the pattern '[a-zA-Z0-9\-]{1,63}(\.[a-zA-Z0-9\-]{1,63})*'.
```

The three course files pass. `wrong_agency.xml` does not: its agency is
in the SDMX form. `ddi2sdmx` converts it, but a service that converts
with `--validate-input` refuses it.

#### Exercise 5 (O5)

The first is a wrong command: exit code 2. The script is at fault.

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx convert --physical LFS.xml --max-input-mb 0
Usage: ddi2sdmx convert [OPTIONS]
Try 'ddi2sdmx convert --help' for help.

Error: Invalid value for '--max-input-mb': 0 is not in the range x>=1.
```

The second is a refused file: exit code 1. The file is at fault. In the
sandbox, the message is the same as outside it:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical bomb.xml --sandbox
bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

The third succeeds: exit code 0. `Survey_series.xml` passes the schema
and stays within the limits of `partner.toml`.

```console
$ ddi2sdmx convert --config partner.toml --sandbox --validate-input
...
Variables      : 2
...
```

### Quiz

#### Question 1 (O1): A DDI file declares an entity that points at `file:///etc/passwd` and uses it in a label. What ends up in the SDMX that `ddi2sdmx` writes?

**D.** Entities are never expanded, so the file they name is never
read, and a file that declares any is refused with exit code 1:
reading it without them would lose the label. B is what an older
`ddi2sdmx` did. A DOCTYPE that only names a DTD, and declares
nothing, is not refused.

#### Question 2 (O1): Why is an 8 KB file with nested entities dangerous to a careless parser?

**B.** Nine levels of ten copies make a billion. The file is refused
before any entity is expanded, with exit code 1: `ddi2sdmx` refuses
a DOCTYPE that declares entities, and the XML library's
amplification guard backs that check up.

#### Question 3 (O2): You want to refuse files over 50 MB and files with more than 100,000 DDI objects. What do you write?

**A.** The same two limits are `max_input_mb = 50` and
`max_objects = 100000` in a config file. B counts in MB, so it allows
50 TB. C leaves the size limit at its default, 2048 MB: the two limits
are separate. D counts in bytes, so it refuses any file over 50 bytes.

#### Question 4 (O3): What does `--sandbox` protect against that the limits do not?

**B.** The limits are checked by `ddi2sdmx`; the sandbox also
contains what it cannot check. The parser runs in a separate process
capped in memory and CPU time, unable to write files, and sends back
plain JSON only.

#### Question 5 (O4): `wrong_agency.xml` converts, but fails with `--validate-input`. Why?

**B.** `ddi2sdmx` reads what it needs and tolerates the rest.
`--validate-input` checks the input files, the `--physical` file
and the questionnaire, against the DDI Alliance's schemas shipped
with `ddi2sdmx`; output checks are `--validate`.

#### Question 6 (O5): A CI job stops with exit code 2 after a `ddi2sdmx convert` step. Where do you look first?

**B.** Exit code 2 means the command line itself is wrong. A refused
or invalid file gives 1, and success gives 0, warnings or not.

#### Question 7 (O2, O5): A script calls `convert()` from Python on a file over the size limit. What happens?

**B.** In Python, every refusal is a `Ddi2SdmxError`; catch it and
read `message`. Only the command line turns it into exit code 1.

---

## [Module 15: Sign what you publish](module-15-signing.md)

### Exercises

#### Exercise 1 (O1, O2)

```console
$ ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 \
    --output-sdmx LFS_1.0.json
SDMX validation passed.
...
Questions linked: 3
```

```python
import base64
import hashlib
from pathlib import Path

digest = hashlib.sha256(Path("LFS_1.0.json").read_bytes()).digest()
print(digest.hex())
print(base64.b64encode(digest).decode())
```

Expected output:

```text
3335242b673f9a77fdf103f0900efa196b18a34f3baa03ee7b23c51cfd577ddb
MzUkK2c/mnf98QPwkA76GWsYo087qgPueyPFHP1Xfds=
```

The hex digest shows that a download is the file the portal names. But
anyone who can change the file on the portal can change the digest
next to it. It does not say who made the file; a signature does.

#### Exercise 2 (O2)

```console
$ ddi2sdmx convert --config lfs_1.0.toml --output-sdmx rebuilt.xml
...
$ ddi2sdmx convert --config lfs_1.0.toml --prepared 2027-01-01T00:00:00Z \
    --output-sdmx late.xml
...
```

```python
import hashlib
from pathlib import Path


def sha256(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


print(sha256("rebuilt.xml") == sha256("LFS_1.0.xml"))
print(sha256("late.xml") == sha256("LFS_1.0.xml"))
```

Expected output:

```text
True
False
```

`rebuilt.xml` has the same bytes, so the published bundle holds for
it: `verify-signature rebuilt.xml --bundle LFS_1.0.xml.sigstore.json`
with the office's identity proves that what the office published is
what the DDI files and the config give. `late.xml` has another
`Prepared` time in its header:
same content ID, other bytes, and the check would fail with
`Bundle message digest mismatch`.

#### Exercise 3 (O3)

The steps that convert and sign become:

<!-- docs-test: skip part of a GitHub Actions workflow -->

```yaml
      - run: ddi2sdmx convert --config lfs_1.0.toml
      - run: ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 --output-sdmx LFS_1.0.json
      - run: ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
```

The workflow keeps `permissions: id-token: write`: without it, the job
gets no identity token. `sign` prints one bundle per file:

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```console
$ ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
LFS_1.0.xml.sigstore.json
LFS_1.0.json.sigstore.json
```

```python
from pathlib import Path

from ddi2sdmx.signing import bundle_path

files = [Path("LFS_1.0.xml"), Path("LFS_1.0.json")]
print([str(f) for f in files if not f.is_file()])
for f in files:
    print(bundle_path(f))
```

Expected output:

```text
[]
LFS_1.0.xml.sigstore.json
LFS_1.0.json.sigstore.json
```

The upload step lists the four: the two releases and their two
bundles. An empty list of missing files means `sign` signs both: with
one missing, it would sign neither, and say which file it lacks.

#### Exercise 4 (O4)

The first night, the job downloaded the file but not its bundle:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
File not found: LFS_1.0.xml.sigstore.json
```

Download `LFS_1.0.xml.sigstore.json` too, next to the file.

- `Could not check ...`: the job could not reach Sigstore. The file
  was not checked. Do not load it; retry when the network is back.
- `Bundle message digest mismatch`: the file is not the one the office
  signed. Do not load it, and tell the office.

In both cases the command exits with 1, so the job stops before it
loads the file.

### Quiz

#### Question 1 (O1): The portal prints the SHA-256 of `LFS_1.0.xml` next to the download link. What does that hash prove on its own?

**B.** Anyone can compute a hash, including someone who changed the
file and the hash next to it. Only a signature ties the bytes to an
identity.

#### Question 2 (O1): What does a Sigstore signature prove that a content ID does not?

**C.** A content ID names content: anyone can compute it. A signature
can only be made by the identity that signs, and the transparency
log records when. Rebuilding (D) is what the store and lineage of
Module 10 check.

#### Question 3 (O2): You sign `LFS_1.0.xml`, then convert again from the command line, without `--canonical`, to the same file name, and publish it. What happens when a partner checks it?

**B.** A signature covers bytes, through their SHA-256 digest. The
indented file has the same content but other bytes. Sign last, and
publish the file you signed.

#### Question 4 (O3): Which files does `ddi2sdmx sign LFS_1.0.xml LFS_1.0.json` write?

**C.** Each file gets a bundle next to it, named after it with
`.sigstore.json`. The log holds an entry too, but the partner needs
the bundle to check the file.

#### Question 5 (O3): Where does `ddi2sdmx sign` get the identity it signs with?

**C.** There is no key to keep: the identity token is turned into a
short-lived certificate. `ddi2sdmx` does not open a browser; set the
token in the environment, never on the command line or in a file.

#### Question 6 (O4): Why does `verify-signature` require `--identity` and `--issuer`?

**B.** A forger can sign a forged file with their own identity, and
that signature is valid. Only the check against the identity you
expect, from the issuer you expect, catches it.

#### Question 7 (O4): `verify-signature` prints `Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).` What do you conclude?

**C.** The trust root could not be downloaded: a network problem, not
a verdict on the file. A verdict starts with `does not hold`: a
changed file gives `Bundle message digest mismatch`, another signer
`Certificate's SANs do not match`. A missing bundle gives
`File not found`.
