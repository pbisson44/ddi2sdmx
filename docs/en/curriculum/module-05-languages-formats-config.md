---
description: >-
  Module 5 of the ddi2sdmx course: write a bilingual SDMX structure, choose
  the output format, and save a conversion in a config file.
---

# Module 5: Languages, formats and config files

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Write a bilingual structure with `--lang en --lang fr`, and say
      what happens to a label that has no French.
    - **O2.** Choose the output format with `--format`: SDMX-ML 3.0,
      SDMX-ML 2.1 or SDMX-JSON 2.0.
    - **O3.** Write a starter config file with `inspect --write-config`, and
      edit it.
    - **O4.** Run a conversion from a config file with `convert --config`,
      override one setting on the command line, and do the same from Python
      with `load_config()`.

**Prerequisites:** [Module 4](module-04-first-conversion.md)

**Time:** 30 min self-paced / 45 min instructor-led.

**New in this module:** `--lang`, `--format`, `--physical-instance` (a first
look), `inspect --write-config`, `convert --config`, `load_config()`

---

## 1. Two languages in one structure

In Canada, Belgium or Switzerland, a published table must carry its labels in
more than one language. SDMX allows it: each name has a language tag, and a
codelist can have its codes named in English and French side by side.

`Survey_series.xml` has its labels in both. Give `--lang` once for each
language; the first is the primary one:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --lang en --lang fr --agency EXAMPLE \
    --output-sdmx series_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

`--physical-instance pi-2025` picks one of the file's two waves: without it,
`ddi2sdmx` puts both waves in one structure and warns you. Module 6 is about
waves.

Each codelist and code now has two names:

<!-- docs-test: excerpt series_DSD.xml -->

```xml
<str:Codelist id="CL_SEX" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Sex</com:Name>
  <com:Name xml:lang="fr">Sexe</com:Name>
  <str:Code id="1">
    <com:Name xml:lang="en">Male</com:Name>
    <com:Name xml:lang="fr">Homme</com:Name>
  </str:Code>
  ...
</str:Codelist>
```

---

## 2. When a label has no translation

`LFS.xml` is in English only. Ask for both languages anyway:

```console
$ ddi2sdmx convert --physical LFS.xml --lang en --lang fr --agency IE_CSO \
    --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.
...
```

The conversion works. A name with no French is written in English only:
`ddi2sdmx` never invents a translation. The only French names in the file
are the ones it writes itself, such as "Concepts pour LFS" for the concept
scheme. The fix for missing French is in the DDI file, at the source.

---

## 3. Choose the output format

SDMX-ML 3.0 is the default. Registries that have not moved to SDMX 3.0 yet
read SDMX-ML 2.1, and web applications prefer SDMX-JSON. `--format` chooses:

| `--format` | Writes | Validated against |
| --- | --- | --- |
| `sdmx-ml-3.0` (default) | SDMX-ML 3.0 XML | the official SDMX-ML 3.0 schema |
| `sdmx-ml-2.1` | SDMX-ML 2.1 XML | the official SDMX-ML 2.1 schema |
| `sdmx-json-2.0` | SDMX-JSON 2.0 | the official SDMX-JSON 2.0 schema |

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --lang en --lang fr --agency EXAMPLE \
    --format sdmx-json-2.0 --output-sdmx series.json --validate
SDMX validation passed.
...
```

The JSON carries the same content. Read it like any JSON file:

```python
import json

with open("series.json", encoding="utf-8") as file:
    doc = json.load(file)
print(doc["meta"]["contentLanguages"])
print([cl["id"] for cl in doc["data"]["codelists"]])
```

Expected output:

```text
['en', 'fr']
['CL_SEX', 'CL_REGION']
```

---

## 4. A starter config file

A conversion with a wave, two languages, an agency and some dimensions is a
long command, and it has to be typed the same way next quarter. Save it in a
**config file** instead. `inspect --write-config` writes a starter one, with
the file's waves and coded variables listed as comments:

```console
$ ddi2sdmx inspect Survey_series.xml --write-config series.toml
Starter config written to series.toml
...
```

The file it writes looks like this:

<!-- docs-test: excerpt series.toml -->

```toml
#:schema https://raw.githubusercontent.com/pbisson44/ddi2sdmx/main/src/ddi2sdmx/schemas/config.schema.json
# ddi2sdmx configuration for Survey_series.xml (DDI-L 3.3),
# written by 'ddi2sdmx inspect' on 2026-10-27.
# Edit it, then run:  ddi2sdmx convert --config <this file>
# Paths are relative to this file.

physical = "Survey_series.xml"
agency = "ca.example"
lang = ["en"]            # e.g. ["en", "fr"] for a bilingual DSD

# This file has 2 waves. Pick one (ID or label):
# physical_instance = "pi-2024"  # Survey 2024 (2 variables)
# physical_instance = "pi-2025"  # Survey 2025 (2 variables)

# Dimensions: list the variables that identify a row. 2 coded variables found; uncomment the ones you want.
dimensions = [
  # "SEX",  # Sex of person (2 codes)
  # "REGION",  # Region (2 codes)
]
time_dimension = false

dataflow = false
validate = true
output_sdmx = "Survey_series_DSD.xml"
```

The first line points editors such as VS Code at the file's schema: they then
complete the setting names and flag a typo as you type.

Edit it: an SDMX agency ID, both languages, the 2025 wave, both dimensions,
and a shorter output name. Lines starting with `#` are comments:

```toml title="series.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "series_DSD.xml"
```

Every setting is listed in the [configuration reference](../reference/configuration.md).

---

## 5. Convert from the config file

```console
$ ddi2sdmx convert --config series.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

An option given on the command line wins over the file. To get the same
structure as JSON, without touching the file:

```console
$ ddi2sdmx convert --config series.toml \
    --format sdmx-json-2.0 --output-sdmx series.json
SDMX validation passed.
...
```

Paths in a config file are relative to the file itself, not to the folder you
run the command from: the file still works when you run it from elsewhere.

From Python, `load_config()` reads the file as the arguments of `convert()`:

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("series.toml")
print(settings["lang"], settings["dimensions"])
result = convert(**settings)
print(result.stats.n_dimensions)
```

Expected output:

```text
['en', 'fr'] ['SEX', 'REGION']
2
```

[Config files](../guide/config.md) has more, such as one file per wave.

---

## Exercises

!!! example "Scenario"
    Your office publishes the survey in English and French, to a registry
    that reads SDMX-ML 2.1, and to a web page that reads SDMX-JSON. You want
    a conversion anyone on the team can run again next year without
    retyping it.

**Exercise 1 (O1, O2).** Convert the 2024 wave of `Survey_series.xml` in
English and French, owned by `EXAMPLE`, to SDMX-ML 2.1 in `series_21.xml`,
validated. How many dimensions and attributes does it have?

??? success "Answer"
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

**Exercise 2 (O1).** You convert `LFS.xml` with `--lang fr --lang en`. Which
language is primary, and in which language are the code names written?

??? success "Answer"
    French is primary: it comes first. But `LFS.xml` has no French, so every
    code name is written in English only. `ddi2sdmx` does not translate.

**Exercise 3 (O3, O4).** Write a starter config for the 2024 wave of
`Survey_series.xml`, edit it into `series_2024.toml` (both languages,
`SEX` as the only dimension, output `series_2024_DSD.xml`), and run it.
Then run it again to get SDMX-JSON in `series_2024.json`, without editing the
file.

??? success "Answer"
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

**Exercise 4 (O4).** From Python, run `series_2024.toml` with
`load_config()`, but write the output to `from_python.xml` instead.

??? success "Answer"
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

---

## Quiz

???+ question "Question 1 (O1): You give `--lang fr --lang en`. Which language is primary?"
    **A.** English, always.

    **B.** French: the first one given.

    **C.** Whichever the file has more of.

    **D.** Neither: SDMX has no primary language.

    ??? success "Answer"
        **B.** The first `--lang` is the primary language.

???+ question "Question 2 (O1): A code has an English name and no French one. You ask for `--lang en --lang fr`. What is written?"
    **A.** The English name, tagged as English only.

    **B.** The English name twice, tagged English and French.

    **C.** A machine translation.

    **D.** Nothing: the conversion fails.

    ??? success "Answer"
        **A.** `ddi2sdmx` never invents a translation. Add the French label
        to the DDI file.

???+ question "Question 3 (O2): Your registry only reads SDMX 2.1. Which option?"
    **A.** `--format sdmx-ml-3.0`

    **B.** `--format sdmx-ml-2.1`

    **C.** `--format sdmx-json-2.0`

    **D.** `--version 2.1`

    ??? success "Answer"
        **B.** `--validate` then checks the output against the SDMX-ML 2.1
        schema.

???+ question "Question 4 (O3): What does `inspect --write-config` put in the file as comments?"
    **A.** Nothing: the file is empty.

    **B.** The file's waves and coded variables, for you to uncomment.

    **C.** The whole DDI file.

    **D.** The SDMX output.

    ??? success "Answer"
        **B.** You choose by uncommenting: a wave, and the dimensions.

???+ question "Question 5 (O4): `series.toml` asks for English and French. You run `convert --config series.toml --lang en`. Which languages are written?"
    **A.** English and French.

    **B.** English only: the command line wins.

    **C.** French only.

    **D.** The command fails: the two disagree.

    ??? success "Answer"
        **B.** An option given on the command line wins over the file.

???+ question "Question 6 (O4): A config file in `configs/` reads its DDI file from `../data/survey.xml`. From which folder must you run it?"
    **A.** From `configs/`.

    **B.** From `data/`.

    **C.** From any folder: paths are relative to the config file.

    **D.** From the folder above both.

    ??? success "Answer"
        **C.** Paths in a config file are relative to the file itself.

---

## Check yourself

- [ ] I can write a bilingual structure with `--lang en --lang fr`, and say
  what happens to a label with no French. (O1)
- [ ] I can choose SDMX-ML 3.0, SDMX-ML 2.1 or SDMX-JSON 2.0 with `--format`.
  (O2)
- [ ] I can write a starter config with `inspect --write-config` and edit it.
  (O3)
- [ ] I can run a config with `convert --config`, override a setting, and do
  the same with `load_config()`. (O4)

---

!!! tip "Instructor notes"
    - **Open the bilingual output.** Show `series_DSD.xml` next to the DDI
      file: every French name in the output has a French label in the input.
    - **Common mistake:** learners write `lang = "en, fr"` in the config.
      It must be a list, one string per language: `lang = ["en", "fr"]`.
    - **Common mistake:** learners keep `agency = "ca.example"` from the
      starter file. It is the agency of the DDI file, and a valid SDMX ID
      (the dot marks a sub-agency), but not one a registry knows. Use your
      office's SDMX agency ID.
    - **Editors:** if learners use VS Code, install the "Even Better TOML"
      extension before the session: the `#:schema` line then gives them
      completion and checks.
    - **Extension activity:** fast finishers can write one config per wave
      and run both with `ddi2sdmx batch` (Module 11 covers it).
