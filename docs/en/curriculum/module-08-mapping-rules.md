---
description: >-
  Module 8 of the ddi2sdmx course: choose the dimensions and what to reuse
  with rules in a mapping file, find the key from the data, and prove that
  the IDs written fit SDMX.
---

# Module 8: Mapping rules, keys from data, and proofs

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Write a mapping file whose rules choose the dimensions, and
      apply it with `convert --mapping` to two waves of a survey.
    - **O2.** Check a mapping file with `ddi2sdmx mapping`: say which rule
      decided each variable, and find the rules that match nothing.
    - **O3.** Reuse an existing codelist and concept by rule, with the
      `codelist` and `concept` keys.
    - **O4.** Choose the dimensions from a data file with `--key-from`, and
      explain the key it finds.
    - **O5.** Prove with `ddi2sdmx prove` that the IDs and versions written
      fit the SDMX schema, and say what a proof shows that a test does not.

**Prerequisites:** [Module 7](module-07-reuse.md)

**Time:** 45 min self-paced / 60 min instructor-led.

**New in this module:** mapping files (`[[rule]]`, `when`, `role`,
`codelist`, `concept`), `convert --mapping`, `ddi2sdmx mapping`,
`--key-from`, `ddi2sdmx prove`, `convert(key_from=...)`,
`ConversionStats.key`, `Theorem` and `prove()`

---

## 1. Why rules instead of lists

In Modules 4 and 5 you chose the dimensions with a list: `--dimension SEX
--dimension REGION`, or `dimensions = [...]` in a config file. A list names
the variables of one file. When next year's survey adds, drops or renames a
variable, the list no longer fits.

`Survey_series.xml` shows it. Survey 2025 has `SEX` and `REGION`. Survey 2024
has `SEX` and `INCOME`, and no region. The 2025 list stops on the 2024 wave:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --dimension SEX --dimension REGION \
    --output-sdmx series_2024.xml
Unknown dimension variable(s): REGION. Use the DDI-L variable names.
```

The other way round is worse. The 2024 list, `--dimension SEX`, runs on the
2025 wave without a word, and `REGION` quietly becomes an attribute.

What the office decided is not a list but a rule: "sex and region identify a
row, whenever the survey has them". A **mapping file** writes such rules down
once. Every wave, and every survey that follows the same conventions, can
then use the same file.

---

## 2. Write a mapping file

A mapping file is a TOML file with one `[[rule]]` table per rule. Each rule
has a `when` table, the conditions a variable must meet, and a `role`, what
the variable becomes: `"dimension"` or `"attribute"`.

```toml title="rules.toml"
# Rules for the office's household surveys.

# Sex identifies every published table.
[[rule]]
when = { name = "sex" }
role = "dimension"

# So does the region, whatever the variable is called.
[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

# Numbers such as age or income describe a row; they never identify it.
[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

The conditions you can put in `when`:

| Condition | Holds when | Examples |
| --- | --- | --- |
| `name` | the variable name matches a pattern | `"sex"`, `"AGE*"`, `"*income*"` |
| `label` | the variable label matches a pattern | `"region*"` |
| `coded` | the variable has a codelist (`true`), or has none (`false`) | `true` |
| `representation` | the DDI representation is this one | `"Code"`, `"Numeric"`, `"Text"`, `"DateTime"` |

How the rules are read:

- Patterns are shell patterns, and ignore case: `*` stands for any text and
  `?` for one character. `"sex"` matches `Sex` in `LFS.xml` and `SEX` in
  `Survey_series.xml`.
- Every condition of one `when` must hold. Rule 2 needs a label that starts
  with "region" **and** a codelist.
- Each variable takes the **first** rule it meets, from the top of the file.
  Order matters.
- Once a rule makes a variable a dimension, every variable that no rule
  matches becomes an attribute. Rule 3 says out loud what happens to numbers.

A file with no `role = "dimension"` rule at all leaves the dimensions as they
would be without it: every coded variable, or the key from the data
(section 6). So does a file whose dimension rules match none of the
variables. Both `ddi2sdmx mapping` and `ddi2sdmx convert` then say so, for
example
`No dimension rule matches a variable, so the default applies (every coded variable is a dimension).`

---

## 3. Check a mapping file with `ddi2sdmx mapping`

Before you convert, ask `ddi2sdmx mapping` what the rules make of a file's
variables. Give it the mapping file, the DDI file with `--physical`, and the
wave with `--physical-instance` when the file has several:

```console
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2024
SEX                  dimension  rule 1
INCOME               attribute  rule 3
Rules that match no variable: 2
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2025
SEX                  dimension  rule 1
REGION               dimension  rule 2
Rules that match no variable: 3
```

Each line gives a variable's name, what it becomes, and the rule that
decided it. The last line lists the rules that matched none of this wave's
variables. It is a note, not an error: 2024 has no region and 2025 has no
income. A rule that matches nothing in **every** file you try points at a
typo in a pattern, or at a rule that an earlier one hides.

`LFS.xml` names its variables differently. The same file works:

```console
$ ddi2sdmx mapping rules.toml --physical LFS.xml
Employment Status    attribute  no rule
Sex                  dimension  rule 1
Age                  attribute  rule 3
Region               dimension  rule 2
Education Level      attribute  no rule
```

`no rule` means that no rule matched: the variable becomes an attribute,
because the file names dimensions.

The file is type-checked before anything runs. A mistake stops the command,
and the message names the file, the rule and the key:

```toml title="typo.toml"
[[rule]]
when = { name = "sex" }
role = "dimension"

[[rule]]
when = { label = "region*" }
role = "dimention"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx mapping typo.toml --physical LFS.xml
typo.toml: rule 2, role: Input should be 'dimension' or 'attribute'
```

An unknown key, such as `when = { variable = "sex" }`, an empty `when`, and a
malformed reference stop it in the same way. `convert --mapping` runs the
same checks.

---

## 4. Convert with `--mapping`

`convert --mapping` applies the file. The same file now works on both waves:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --mapping rules.toml \
    --output-sdmx series_2024.xml --validate
Warning: Mapping rules that match no variable: 2.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --mapping rules.toml \
    --output-sdmx series_2025.xml --validate
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

In 2024, `SEX` is the dimension and `INCOME` an attribute. In 2025, `SEX` and
`REGION` are the dimensions. The warning is the note of section 3.

In a config file, the key is `mapping = "rules.toml"`, a path relative to the
config file. Options on the command line win over the mapping file:
`--dimension` over its dimensions, `--reuse` and `--reuse-concept` over its
reuse.

---

## 5. Reuse by rule

[Module 7](module-07-reuse.md) pointed a DSD at an existing codelist or
concept instead of writing a copy. A rule can do the same for every variable
it matches, with two more keys:

- `codelist = "AGENCY:ID(VERSION)"`: the codelist to refer to, for a coded
  variable;
- `concept = "AGENCY:SCHEME(VERSION).ID"`: the concept to refer to.

The office published the 2024 structure, `series_2024.xml`. From now on,
every survey should refer to its sex codelist and concept, not write new
copies. Add two lines to rule 1:

```toml title="rules.toml"
# Rules for the office's household surveys.

# Sex identifies every published table, with the published codes.
[[rule]]
when = { name = "sex" }
role = "dimension"
codelist = "EXAMPLE:CL_SEX(1.0.0)"
concept = "EXAMPLE:CS_SURVEY_2024(1.0.0).SEX"

# So does the region, whatever the variable is called.
[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

# Numbers such as age or income describe a row; they never identify it.
[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

`mapping` shows the reuse at the end of the line:

```console
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2025
SEX                  dimension  rule 1  concept EXAMPLE:CS_SURVEY_2024(1.0.0).SEX  codelist EXAMPLE:CL_SEX(1.0.0)
REGION               dimension  rule 2
Rules that match no variable: 3
```

The codelist and concept must exist. They are not in the SDMX common set
built into `ddi2sdmx`, so give the file that defines them with
`--reuse-from`, as in Module 7:

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --mapping rules.toml --reuse-from series_2024.xml \
    --output-sdmx series_2025.xml --validate
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.
...
```

The 2025 message now defines only `CL_REGION`, and only the `REGION` and
`OBS_VALUE` concepts. Its `SEX` dimension refers to the 2024 ones:

<!-- docs-test: excerpt series_2025.xml -->

```xml
<str:Dimension id="SEX" position="1">
  <str:ConceptIdentity>urn:sdmx:...Concept=EXAMPLE:CS_SURVEY_2024(1.0.0).SEX</str:ConceptIdentity>
  <str:LocalRepresentation>
    <str:Enumeration>urn:sdmx:...Codelist=EXAMPLE:CL_SEX(1.0.0)</str:Enumeration>
  </str:LocalRepresentation>
</str:Dimension>
```

The checks of Module 7 still apply: a reused codelist must have every code
the variable uses. [Mapping rules](../guide/mapping-rules.md) sums up the
syntax.

---

## 6. Dimensions from the data: `--key-from`

Rules say what the office decided. The data says what identifies a row: the
dimensions of a table are the columns that, together, single out each row.
Give `--key-from` a CSV of the data, and `ddi2sdmx` takes as dimensions the
smallest set of coded variables whose values are unique on every row.

Here is an illustrative extract of a table the Labour Force Survey team will
publish: persons in employment, in thousands, by sex and region, for three of
the eight regions. Name the columns as `inspect` prints the variables. As
with `--dimension`, case, accents and spacing do not count, so `SEX` and
`EMPLOYMENT_STATUS` would do as well:

```csv title="lfs_2020.csv"
Sex,Region,Employment Status,OBS_VALUE
1,01,1,96.4
2,01,1,81.7
1,02,1,382.0
2,02,1,355.9
1,08,1,113.5
2,08,1,98.2
```

Find the key yourself before you run the command:

- `Sex` alone does not identify a row: `1` appears three times. Neither does
  `Region`: `01` appears twice.
- `Employment Status` is `1` (Employed) on every row. It tells no row apart.
- `Sex` and `Region` together differ on every row.
- `OBS_VALUE` is not a variable of `LFS.xml`, so it is not searched.

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_2020.csv --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 0
Key from data  : Sex, Region
```

The `Key from data` line names the key it found. Without `--key-from`, all
four coded variables would be dimensions (Module 4). The data shows that two
are enough. `Employment Status`, and `Education Level`, which is not in the
data at all, become attributes with `Age`.

How the search works:

- It is exact. It looks at sets of one column, then of two, up to four, and
  keeps every minimal key: a set from which no column can be dropped.
- Only coded variables can be dimensions. Among keys of the same size, the
  first in column order wins, so the choice is the same on every run. The key
  is then listed in the DDI file's order, the order of the DSD's dimensions.
- The first line names the columns. Fields can be separated by commas,
  semicolons, tabs or pipes.
- When rows repeat, or no set of up to four coded variables is unique, the
  conversion stops and asks you to choose with `--dimension`.

Dimensions you give yourself win: with `--dimension`, or with a mapping file
that makes a dimension, `--key-from` is not used, and a warning says so
(`--key-from lfs_2020.csv is not used: the dimensions are given ...`). In a
config file, the key is `key_from`.

From Python, `result.stats.key` holds the key:

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    agency_id="IE_CSO",
    key_from="lfs_2020.csv",
    output_sdmx="LFS_DSD.xml",
    validate=True,
)
print(result.stats.key)
```

Expected output:

```text
('Sex', 'Region')
```

[Config files](../guide/config.md#dimensions-from-the-data) has more on
dimensions from the data.

---

## 7. Prove that the IDs fit SDMX: `ddi2sdmx prove`

`--validate` checks one output file, and a test checks the inputs someone
thought of. Neither shows that **every** ID `ddi2sdmx` could write is valid
SDMX. `ddi2sdmx prove` does: the Z3 solver shows, for every possible string,
that the shapes of the IDs and versions `ddi2sdmx` writes fit the patterns of
the official SDMX-ML 3.0 schema. It reads the patterns from the schema files
that come with `ddi2sdmx`.

It needs the `proofs` extra from [Module 2](module-02-install.md):

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[proofs]"
```

<!-- docs-test: needs z3 -->

```console
$ ddi2sdmx prove
ncname-ids       NCNameIDType         proved
codelist-ids     NCNameIDType         proved
code-ids         IDType               proved
agency-ids       NestedNCNameIDType   proved
default-version  VersionType          proved
rule-id          IDType               proved
rule-ncname      NCNameIDType         proved
rule-agency      NestedNCNameIDType   proved
rule-version     VersionType          proved
```

Each line gives a theorem, the SDMX-ML 3.0 type it is about, and the
verdict:

- The first five are about what `ddi2sdmx` writes: component and concept IDs,
  codelist IDs (`CL_...`), code IDs, agency IDs, and the default version
  `1.0.0`. Every value of that shape is valid.
- The four `rule-` lines are about the checks `--validate` runs (rules
  `IM-ID` and `IM-VERSION`). They are proved both ways: every value the check
  accepts is valid, and every valid value is accepted. A check must be
  neither looser nor stricter than the schema.

When a proof fails, `prove` prints `FAILS` with a counterexample and exits
with code 1. The first time `prove` ran, it found one: the version check
accepted `1.2.3.4`, which the schema refuses. The check now accepts exactly
the schema's versions.

You can prove a check of your own from Python. Say your upload script
accepts any version made of numbers and dots:

```python
from ddi2sdmx.proofs import Theorem, prove

my_check = Theorem(
    "my-version-check",
    r"\d+(\.\d+)*",
    "VersionType",
    "our upload script",
    both_ways=True,
)
result = prove(my_check)
print(result.proved, result.direction, result.counterexample)
```

Expected output:

```text
False too loose ...
```

`too loose` means Z3 found a value the check accepts and the schema refuses,
such as `1.1.1.0`: four numbers, where SDMX 3.0 allows at most three. `too
strict` means the opposite: a valid value the check refuses. The
[API reference](../reference/api/mapping.md) lists `Theorem`, `prove()` and
the theorems `prove` runs.

---

## Exercises

!!! example "Scenario"
    Your office publishes the Labour Force Survey and several smaller
    household surveys every year. The metadata team wants one rule file that
    every survey uses, structures that refer to codelists already published,
    a key for each table that matches the data, and an answer for the IT
    auditor who asks how you know that every ID you write is valid SDMX.

**Exercise 1 (O1, O2).** The office decides that education level is never
part of the key, and that every other coded variable is. Write `office.toml`
with two rules, check what it makes of `LFS.xml`, then convert `LFS.xml` with
it to `LFS_office.xml`, owned by `IE_CSO` and validated. How many dimensions
does the DSD have?

??? success "Answer"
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

**Exercise 2 (O2).** Copy `office.toml` to `swapped.toml` with the two rules
the other way round, and run `ddi2sdmx mapping` on `LFS.xml` again. What
changed, and what does the last line tell you?

??? success "Answer"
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

**Exercise 3 (O3).** Make the Labour Force Survey refer to the published sex
codelist and concept too. Convert `LFS.xml` with the `rules.toml` of section 5
to `LFS_DSD.xml`, owned by `IE_CSO` and validated. Then list, from Python,
the codelists the message still defines.

??? success "Answer"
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

**Exercise 4 (O4).** The team adds the unemployed to the table. Before you
run anything, say which key `--key-from` will find in `lfs_2020_status.csv`.
Then check.

```csv title="lfs_2020_status.csv"
Sex,Region,Employment Status,OBS_VALUE
1,01,1,96.4
2,01,1,81.7
1,02,1,382.0
2,02,1,355.9
1,08,1,113.5
2,08,1,98.2
1,01,2,6.1
2,01,2,4.3
1,02,2,24.8
2,02,2,19.5
1,08,2,7.0
2,08,2,5.2
```

??? success "Answer"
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

**Exercise 5 (O5).** Run `ddi2sdmx prove`, and name the line that answers
the auditor for codelist IDs. Then a colleague's upload script checks IDs
with `[A-Z][A-Z0-9_]*`. From Python, prove it against `NCNameIDType` one
way, then both ways. What do the two results mean?

??? success "Answer"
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

---

## Quiz

???+ question "Question 1 (O1): A variable meets the conditions of rule 2 and of rule 4. Which rule decides what it becomes?"
    **A.** Rule 4: the last rule wins.

    **B.** Rule 2: the first rule it meets wins.

    **C.** Neither: the file is refused.

    **D.** The rule with more conditions.

    ??? success "Answer"
        **B.** Rules are tried from the top, and a variable takes the first
        one it meets. Put specific rules before general ones.

???+ question "Question 2 (O1): Your mapping file makes `SEX` a dimension. No rule matches `Education Level`. What does it become?"
    **A.** A dimension, as every coded variable would.

    **B.** An attribute.

    **C.** Nothing: it is left out of the DSD.

    **D.** The conversion stops.

    ??? success "Answer"
        **B.** Once the file makes a variable a dimension, every variable no
        rule matches becomes an attribute.

???+ question "Question 3 (O2): `ddi2sdmx mapping` ends with `Rules that match no variable: 2`. What does it mean?"
    **A.** Rule 2 has a syntax error.

    **B.** The command failed and exited with code 1.

    **C.** None of this file's variables was decided by rule 2.

    **D.** Rule 2 was applied twice.

    ??? success "Answer"
        **C.** It is a note on standard error, and the command succeeds. The
        rule may be for another survey, or hidden by an earlier rule, or have
        a typo in its pattern: try it on the other files it is meant for.

???+ question "Question 4 (O3): A rule matches every numeric variable and has a `codelist` key. What happens when you convert `LFS.xml`?"
    **A.** `Age` refers to the codelist.

    **B.** The `codelist` key is ignored for `Age`.

    **C.** The conversion stops: the rule reuses a codelist for `Age`, which
    has no codelist.

    **D.** `Age` becomes a dimension.

    ??? success "Answer"
        **C.** Only a coded variable can refer to a codelist. The message
        names the rule by its place in the file, for example: `Rule 2 reuses
        codelist ... for Age, which has no codelist.`

???+ question "Question 5 (O3): A rule reuses `EXAMPLE:CL_SEX(1.0.0)`, and you convert without `--reuse-from series_2024.xml`. What happens?"
    **A.** The conversion stops: the codelist is not in the references.

    **B.** `ddi2sdmx` downloads it from the registry.

    **C.** A local `CL_SEX` is written instead.

    **D.** The reuse is skipped with a warning.

    ??? success "Answer"
        **A.** The target must be in the built-in SDMX common set or in a
        file given with `--reuse-from`. `ddi2sdmx` never swaps an artefact it
        cannot check.

???+ question "Question 6 (O4): In a data file, `Age` differs on every row, and so do `Sex` and `Region` together. Which dimensions does `--key-from` choose?"
    **A.** `Age`: it is the smallest key.

    **B.** `Sex` and `Region`: only coded variables can be dimensions.

    **C.** `Age`, `Sex` and `Region`.

    **D.** None: there are two keys, so it stops.

    ??? success "Answer"
        **B.** `Age` alone is a key, but it has no codelist. `--key-from`
        takes the smallest key made of coded variables.

???+ question "Question 7 (O4): You give `--dimension SEX` and `--key-from lfs_2020.csv`. What are the dimensions?"
    **A.** `Sex` and `Region`: the data wins.

    **B.** `SEX` only: dimensions you give yourself win.

    **C.** `Sex`, `Region` and `SEX` again.

    **D.** The command stops: the two options disagree.

    ??? success "Answer"
        **B.** `--key-from` is used only when you give no dimensions, by
        `--dimension` or by a rule. A warning says it is not used, and the
        summary has no `Key from data` line.

???+ question "Question 8 (O5): What does `ddi2sdmx prove` show that `--validate` does not?"
    **A.** That one output file is valid SDMX.

    **B.** That every ID and version of the shapes `ddi2sdmx` writes fits
    the SDMX-ML 3.0 patterns, for every possible string.

    **C.** That the dimensions suit the data.

    **D.** That the registry will accept the file.

    ??? success "Answer"
        **B.** `--validate` checks the file you have. A proof covers every
        string, including the ones no test tried.

???+ question "Question 9 (O5): A proof prints `FAILS (too strict: 'a')`. What is wrong with the check?"
    **A.** It accepts an ID the schema refuses.

    **B.** It refuses an ID the schema accepts, such as `a`.

    **C.** Z3 ran out of time.

    **D.** Nothing: too strict is safe, so it counts as proved.

    ??? success "Answer"
        **B.** `too strict` means a valid value is refused; `too loose` means
        an invalid one is accepted. Both fail, and `prove` exits with code 1.

---

## Check yourself

- [ ] I can write a mapping file whose rules choose the dimensions, and
  apply it to two waves with `convert --mapping`. (O1)
- [ ] I can check a mapping file with `ddi2sdmx mapping`, say which rule
  decided each variable, and find the rules that match nothing. (O2)
- [ ] I can reuse a codelist and a concept by rule, with `codelist` and
  `concept`. (O3)
- [ ] I can choose the dimensions from a data file with `--key-from` and
  explain the key it finds. (O4)
- [ ] I can run `ddi2sdmx prove`, read its lines, and say what a proof shows
  that a test does not. (O5)

---

!!! tip "Instructor notes"
    - **Demo one file, two waves.** Run `ddi2sdmx mapping rules.toml` on
      `pi-2024` and `pi-2025` one after the other, then on `LFS.xml`. The
      point to make: the file did not change, the answers did, and each
      answer is right for its wave.
    - **Common mistake:** `[rule]` instead of `[[rule]]`. Symptom:
      `rules.toml: rule: Input should be a valid list`. Double brackets add
      one table to a list of rules.
    - **Common mistake:** a dimension rule whose pattern matches no
      variable, such as `name = "SEXE"` on an English file. Symptom:
      `Rules that match no variable: 1`, then `No dimension rule matches a
      variable, so the default applies (every coded variable is a
      dimension).` The DSD still converts, with the default dimensions.
    - **Discussion:** rules say what the office intends, the data says what
      identifies a row. Ask what to do when they disagree, for example when a
      rule makes `Education Level` a dimension but the table has one row per
      sex and region. Neither `--validate` nor `prove` can catch that.
    - **Extension activity:** fast finishers write a rule file for their own
      office's conventions, and run `ddi2sdmx mapping` on `LFS.xml` and both
      waves of `Survey_series.xml` until every rule matches in at least one
      of them. Or they prove their own upload script's agency check against
      `NestedNCNameIDType`.
