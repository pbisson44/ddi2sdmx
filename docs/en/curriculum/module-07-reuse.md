---
description: >-
  Module 7 of the ddi2sdmx course: find existing codelists and concepts with
  suggest, refer to them instead of writing copies, and save the choice in a
  config file.
---

# Module 7: Reuse existing codelists and concepts

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Say why an office refers to existing codelists and concepts
      instead of writing its own copies, and name the ones `ddi2sdmx` has
      built in.
    - **O2.** Find candidates with `ddi2sdmx suggest`, and read its output:
      the score, the evidence and the lines to paste.
    - **O3.** Refer to an existing concept with `--reuse-concept` and an
      existing codelist with `--reuse`, and say what changes in the SDMX
      output.
    - **O4.** Reuse a codelist written by another conversion with
      `--reuse-from`, and explain why a reuse is refused.
    - **O5.** Save the reuse choices in a config file with `reuse_from`,
      `reuse_codelists` and `reuse_concepts`.

**Prerequisites:** [Module 6](module-06-waves.md)

**Time:** 30 min self-paced / 45 min instructor-led.

**New in this module:** `ddi2sdmx suggest`, `--reuse`, `--reuse-concept`,
`--reuse-from`, the config keys `reuse_from`, `reuse_codelists` and
`reuse_concepts`, `suggest --ai` (a first look)

---

## 1. Why reuse

Convert ten surveys one by one and the registry holds ten codelists for sex:
one per survey, each with its own agency and version, some with `1` and `2`,
some with `M` and `F`. A user who wants to put two tables side by side must
check by hand that the codes mean the same. When both structures refer to
**one** codelist, every SDMX tool knows they do.

There are two places to reuse from:

- **The SDMX common set.** The SDMX Content-Oriented Guidelines define
  cross-domain concepts (`FREQ`, `OBS_VALUE`, `TIME_PERIOD`...) and codelists
  (`CL_FREQ`, `CL_OBS_STATUS`, `CL_SEX`...), owned by the agency `SDMX`. Data
  users everywhere know them.
- **Your office's own.** One `CL_REGION`, kept in your registry, that every
  survey uses. When a region is added, you change one codelist, not ten.

`ddi2sdmx` has part of the SDMX common set built in, version 1.0:

| Built in | What it holds |
| --- | --- |
| `SDMX:CL_FREQ(1.0)` | Frequency: `A` annual, `Q` quarterly, `M` monthly... |
| `SDMX:CL_OBS_STATUS(1.0)` | Observation status: `E` estimated value, `P` provisional value... |
| `SDMX:CL_CONF_STATUS(1.0)` | Confidentiality status |
| `SDMX:CL_DECIMALS(1.0)`, `SDMX:CL_UNIT_MULT(1.0)` | Decimals, unit multiplier |
| `SDMX:CROSS_DOMAIN_CONCEPTS(1.0)` | 12 concepts, such as `FREQ`, `OBS_VALUE`, `OBS_STATUS`, `TIME_PERIOD`, `UNIT_MEASURE` |

Anything else, such as SDMX's `CL_SEX` or your office's `CL_REGION`, comes
from an SDMX-ML file you give it (section 4).

A reference is written `AGENCY:ID(VERSION)` for a codelist, such as
`SDMX:CL_FREQ(1.0)`, and `AGENCY:SCHEME(VERSION).CONCEPT` for a concept, such
as `SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE`. `ddi2sdmx` never swaps one in
on its own: `suggest` proposes, and you choose.

---

## 2. Find candidates with `suggest`

`suggest` reads a config file, converts with it without writing anything, and
compares the result with the references. Start from the config file of
[Module 5](module-05-languages-formats-config.md), the 2025 wave of
`Survey_series.xml`:

```toml title="series.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_DSD.xml"
```

```console
$ ddi2sdmx suggest --config series.toml
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)

# Paste into the config, keeping the ones you agree with:
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

Each proposal is one line: the **score** (1.00 is the surest), the kind, your
local ID, the reference to use instead, and in brackets the **evidence**.
After the proposals come the lines to paste into the config file (section 6).

What `suggest` compares:

- **A codelist** is proposed when every code ID it uses is in the reference
  codelist, and at least half of those codes have the same name there (names
  are compared without case, accents or punctuation). It is also proposed
  when the code IDs are exactly the same. The evidence says how many codes
  are in it and how many names agree. The score is the share of names that
  agree; when the code IDs are exactly the same, they count for half of it.
- **A concept** is proposed when a reference concept has the same ID (score
  1.00) or, failing that, the same name (score 0.80).

You get the best proposal for each local codelist and each component. Here
the measure, `OBS_VALUE`, has the ID of the SDMX concept. No codelist is
proposed, and the name check is why. `SDMX:CL_DECIMALS(1.0)` has codes `1`
and `2`, but they are named One and Two, not Male and Female.
`SDMX:CL_FREQ(1.0)` has codes `N` and `S`, but they mean Minutely and Half
yearly, not North and South.

A score is evidence, not a decision. Two codelists can share their codes and
mean different things; read the names before you accept one.

---

## 3. Refer to a concept with `--reuse-concept`

Accept the proposal. `--reuse-concept` takes `LOCAL=REF`: the component ID,
then the reference. Put it in double quotes, because the brackets mean
something to the shell:

```console
$ ddi2sdmx convert --config series.toml \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
SDMX validation passed.

--- Conversion summary ---
...
```

Two things changed in `series_DSD.xml`. The concept scheme no longer holds
`OBS_VALUE`, and the measure refers to the SDMX concept instead:

<!-- docs-test: excerpt series_DSD.xml -->

```xml
<str:ConceptScheme id="CS_SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  ...
  <str:Concept id="SEX">...</str:Concept>
  <str:Concept id="REGION">...</str:Concept>
</str:ConceptScheme>
...
<str:Measure id="OBS_VALUE">
  <str:ConceptIdentity>urn:sdmx:...Concept=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE</str:ConceptIdentity>
</str:Measure>
```

Validation still passes: it accepts a reference to an artefact outside the
file when you asked to reuse it. `--reuse` works the same way for a codelist,
with `LOCAL` the local codelist ID, such as `CL_SEX`. Repeat either option
for several.

---

## 4. Reuse a codelist from another structure

None of the built-in codelists fits sex coded `1` and `2`. But the Labour
Force Survey codes sex the same way. Convert it first:

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
```

`LFS_DSD.xml` holds `IE_CSO:CL_SEX(1.0.0)`: `1` Male, `2` Female, the same
codes and names as the series. `--reuse-from` adds the codelists and concepts
of an SDMX-ML structure file to the references: the output of an earlier
conversion, as here, or an export from your registry.

```console
$ ddi2sdmx suggest --config series.toml --reuse-from LFS_DSD.xml
1.00  codelist  CL_SEX -> IE_CSO:CL_SEX(1.0.0)  (all 2 codes are in it, exactly; 2 of 2 names agree)
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)
1.00  concept   REGION -> IE_CSO:CS_LFS(1.0.0).REGION  (same ID)
1.00  concept   SEX -> IE_CSO:CS_LFS(1.0.0).SEX  (same ID)
...
```

Read it line by line:

- **`CL_SEX`**: both codes are in the LFS codelist, it has no others
  ("exactly"), and both names agree. A safe reuse.
- **`REGION` and `SEX` concepts**: proposed because the IDs are the same.
  That is weak evidence: does "Region" mean the same in an Irish survey and
  in yours? You decide.
- **No `CL_REGION`**: the series codes `N` and `S` are not in the LFS
  codelist (`01` to `08`). The same name does not make the same codelist.

Reuse `CL_SEX` and the `OBS_VALUE` concept. `--reuse-from` must come too, so
the conversion can check the codelist:

```console
$ ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)" \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

The summary counts the codelists written: one, since `CL_SEX` is now a
reference. To see which one was written, list the codelists in the output,
and what each component refers to. The end of each reference URN, after the `=`, is the
`AGENCY:ID(VERSION)` of the target:

```python
import xml.etree.ElementTree as ET

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"


def show(path):
    """Print the codelists a structure holds, then what each component uses."""
    root = ET.parse(path).getroot()
    print("Codelists:", [cl.get("id") for cl in root.iter(STR + "Codelist")])
    for part in root.iter():
        concept = part.find(STR + "ConceptIdentity")
        if concept is None:
            continue
        line = f"{part.get('id')}: concept {concept.text.split('=')[1]}"
        codelist = part.find(f"{STR}LocalRepresentation/{STR}Enumeration")
        if codelist is not None:
            line += f", codelist {codelist.text.split('=')[1]}"
        print(line)


show("series_DSD.xml")
```

Expected output:

```text
Codelists: ['CL_REGION']
SEX: concept EXAMPLE:CS_SURVEY_2025(1.0.0).SEX, codelist IE_CSO:CL_SEX(1.0.0)
REGION: concept EXAMPLE:CS_SURVEY_2025(1.0.0).REGION, codelist EXAMPLE:CL_REGION(1.0.0)
OBS_VALUE: concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE
```

The file has no `CL_SEX` of its own any more: the `SEX` dimension points at
the Labour Force Survey's. Two things follow:

- **The registry must hold the target first.** Load `LFS_DSD.xml` before
  `series_DSD.xml`, or the registry refuses a reference it cannot resolve.
- **The names come with the codelist.** `IE_CSO:CL_SEX(1.0.0)` is in English
  only, so the French names Homme and Femme are no longer in your structure.
  Check that a codelist has every language you publish in before you reuse
  it.

---

## 5. When a reuse is refused

The conversion checks every reuse before it writes anything. Forget
`--reuse-from`, and the codelist is not among the references:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config series.toml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)"
Cannot reuse codelist IE_CSO:CL_SEX(1.0.0) for CL_SEX: it is not in the references. Add a file that defines it to reuse_from (--reuse-from on the command line).
```

The message names the config key and its command-line option. The version
must match too: `IE_CSO:CL_SEX(1.0)` is not `IE_CSO:CL_SEX(1.0.0)`, and the
message then says which version the references have.

A reused codelist must hold every code the variable uses. Otherwise a data
file coded with the missing codes could not be checked against it:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_REGION=IE_CSO:CL_REGION(1.0.0)"
Cannot reuse codelist IE_CSO:CL_REGION(1.0.0) for CL_REGION: it lacks codes N, S that CL_REGION uses.
```

`suggest` would not have proposed it. The other refusals name what is wrong
in the same way: a local codelist or component that does not exist, or a
reference not written `AGENCY:ID(VERSION)`.

---

## 6. Save the choice in the config file

Next quarter, the same reuse must happen again. Put it in the config file,
with the lines `suggest` printed. Three keys:

- `reuse_from`: a list of SDMX-ML files, like `--reuse-from`;
- `reuse_codelists`: local codelist ID to reference, like `--reuse`;
- `reuse_concepts`: component ID to reference, like `--reuse-concept`.

```toml title="series.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_DSD.xml"
reuse_from = ["LFS_DSD.xml"]
reuse_codelists = { CL_SEX = "IE_CSO:CL_SEX(1.0.0)" }
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

```console
$ ddi2sdmx convert --config series.toml
SDMX validation passed.

--- Conversion summary ---
...
```

```python
show("series_DSD.xml")
```

Expected output:

```text
Codelists: ['CL_REGION']
SEX: concept EXAMPLE:CS_SURVEY_2025(1.0.0).SEX, codelist IE_CSO:CL_SEX(1.0.0)
...
OBS_VALUE: concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE
```

The same structure as in section 4, from the file alone. As for every path in
a config file, `reuse_from` is relative to the file itself. `suggest` reads
`reuse_from` from the config too, so you no longer need to repeat it there.

An option on the command line replaces the whole table from the file, as
`--dimension` does: with `--reuse-concept "SEX=..."` on the command line,
`SEX` is the only reused concept, and `OBS_VALUE` is local again. From Python,
`convert()` takes the same three settings: see the
[`convert` reference](../reference/api/convert.md).

!!! note "Proposals from Claude"
    `suggest --ai` also asks Claude which variables should be dimensions, and
    which codelists and concepts mean the same as a reference, even where IDs
    and names differ. Only metadata is sent (names, labels and codes), never
    data, and nothing is sent without `--ai`. Each proposal is checked like
    yours (a codelist must hold every code) and printed as config lines to
    review; nothing is applied. It needs `pip install 'ddi2sdmx[ai]'` and an
    Anthropic API key in `ANTHROPIC_API_KEY`.

    <!-- docs-test: skip needs an Anthropic API key and the network -->

    ```bash
    ddi2sdmx suggest --config series.toml --ai
    ```

[Reuse codelists and concepts](../guide/reuse.md) has more, and the
[configuration reference](../reference/configuration.md) lists the keys.

---

## Exercises

!!! example "Scenario"
    Your office publishes the 2024 wave of the survey as well. The registry
    already holds the Labour Force Survey structure, and the registry team
    wants every survey coded `1` and `2` for sex to use its codelist,
    `IE_CSO:CL_SEX(1.0.0)`, and the SDMX concept for the observation value.
    They want it in a config file the team can run again.

**Exercise 1 (O1, O2).** Write `series_2024.toml` for the 2024 wave
(`pi-2024`, agency `EXAMPLE`, English and French, validated, output
`series_2024_DSD.xml`). Run `suggest` on it, then again with
`--reuse-from LFS_DSD.xml`. Why does the first run propose no codelist?

??? success "Answer"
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

**Exercise 2 (O3, O4).** Convert the 2024 wave with `CL_SEX` reused from the
Labour Force Survey and `OBS_VALUE` from SDMX. How many codelists does
`series_2024_DSD.xml` hold?

??? success "Answer"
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

**Exercise 3 (O4).** A colleague wants one region codelist for every survey
too, and runs the 2025 wave with
`--reuse "CL_REGION=IE_CSO:CL_REGION(1.0.0)" --reuse-from LFS_DSD.xml`. What
happens, and what would have warned them before they tried?

??? success "Answer"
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

**Exercise 4 (O5).** Put the choices of Exercise 2 in `series_2024.toml` and
run it with `convert --config` alone.

??? success "Answer"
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

---

## Quiz

???+ question "Question 1 (O1): Why refer to `SDMX:CL_FREQ(1.0)` instead of writing your own frequency codelist?"
    **A.** The file is smaller, which registries require.

    **B.** Users and tools know the codes mean the same as in every other
    structure that uses it, so data can be combined.

    **C.** SDMX forbids local frequency codelists.

    **D.** `--validate` fails on a local codelist.

    ??? success "Answer"
        **B.** Reuse is about meaning: one shared codelist, not ten copies
        that must be compared by hand. A local codelist is still valid SDMX.

???+ question "Question 2 (O1): Which of these does `ddi2sdmx` not have built in?"
    **A.** `SDMX:CL_FREQ(1.0)`

    **B.** `SDMX:CL_OBS_STATUS(1.0)`

    **C.** The `OBS_VALUE` concept of `SDMX:CROSS_DOMAIN_CONCEPTS(1.0)`

    **D.** A sex codelist

    ??? success "Answer"
        **D.** No sex codelist is built in. The built-in set is
        `CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`, `CL_OBS_STATUS`,
        `CL_UNIT_MULT` and the cross-domain concepts. Any other codelist comes
        from a file given with `--reuse-from`.

???+ question "Question 3 (O2): `suggest` prints `0.50 codelist CL_STATUS -> ...` with the evidence `all 4 codes are in it, exactly; 0 of 4 names agree`. What does it mean?"
    **A.** Half of the codes are missing from the reference.

    **B.** The code IDs are the same, but none of the names: check what the
    codes mean before you reuse it.

    **C.** The codelist has been reused already.

    **D.** It is a safe reuse: the IDs match exactly.

    ??? success "Answer"
        **B.** The code IDs are the same, but no name agrees. Identical code
        IDs count for half the score, matching names for the rest. `1` can
        mean Male in one list and Employed in another.

???+ question "Question 4 (O3): You convert with `--reuse` set to `CL_SEX=IE_CSO:CL_SEX(1.0.0)`. What is in the output?"
    **A.** A local `CL_SEX` and a reference to `IE_CSO:CL_SEX(1.0.0)`.

    **B.** A copy of the LFS codelist under your own agency.

    **C.** No local `CL_SEX`; the `SEX` dimension refers to
    `IE_CSO:CL_SEX(1.0.0)`.

    **D.** Nothing changes until you publish to a registry.

    ??? success "Answer"
        **C.** The reused codelist is left out of the message, and the
        component's codelist reference points at the target.

???+ question "Question 5 (O3): You type `--reuse-concept OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE` in bash without quotes. What happens?"
    **A.** It works the same as with quotes.

    **B.** The shell stops at the brackets with a syntax error.

    **C.** `ddi2sdmx` reuses the whole concept scheme.

    **D.** The version is read as `1`.

    ??? success "Answer"
        **B.** Bash stops with a syntax error: brackets mean something to
        the shell, so `ddi2sdmx` never runs. Put the whole `LOCAL=REF` in
        double quotes.

???+ question "Question 6 (O4): `--reuse` set to `CL_SEX=IE_CSO:CL_SEX(1.0.0)` stops with `is not in the references`. What is missing?"
    **A.** `--validate`

    **B.** `--reuse-from` with the file that defines `IE_CSO:CL_SEX(1.0.0)`

    **C.** `--agency IE_CSO`

    **D.** `--reuse-concept SEX=...`

    ??? success "Answer"
        **B.** `--reuse-from` with the file that defines it. Only the SDMX
        common set is built in; any other codelist must come from an SDMX-ML
        file, such as the output of the LFS conversion.

???+ question "Question 7 (O4): Why does `ddi2sdmx` refuse to reuse a codelist that lacks a code the variable uses?"
    **A.** Data with that code could not be checked against the codelist.

    **B.** The registry would merge the two codelists.

    **C.** SDMX limits the number of codes.

    **D.** It does not refuse: it adds the missing code.

    ??? success "Answer"
        **A.** Data with that code could not be checked against the
        codelist. A reused codelist must hold every code the variable uses,
        or the structure would not fit the survey's own data.

???+ question "Question 8 (O5): `series.toml` sets `reuse_concepts` for `OBS_VALUE`. You run it with `--reuse-concept` for `SEX` on the command line. Which concepts are reused?"
    **A.** `OBS_VALUE` and `SEX`.

    **B.** `SEX` only: the command line replaces the whole table.

    **C.** `OBS_VALUE` only: the file wins.

    **D.** None: the two disagree, so the command fails.

    ??? success "Answer"
        **B.** As for `--dimension`, an option on the command line replaces
        the setting from the file. Put every reuse on the command line, or
        none.

---

## Check yourself

- [ ] I can say why an office reuses codelists and concepts, and name the
  ones built into `ddi2sdmx`. (O1)
- [ ] I can run `ddi2sdmx suggest` and read its score, evidence and lines to
  paste. (O2)
- [ ] I can reuse a concept with `--reuse-concept` and a codelist with
  `--reuse`, and say what changes in the output. (O3)
- [ ] I can reuse a codelist from another structure with `--reuse-from`, and
  explain why a reuse is refused. (O4)
- [ ] I can save the reuse in a config file with `reuse_from`,
  `reuse_codelists` and `reuse_concepts`. (O5)

---

!!! tip "Instructor notes"
    - **Show the change.** Open `series_DSD.xml` before and after section 4
      side by side: `CL_SEX` disappears from the codelists, and the `SEX`
      dimension's `Enumeration` URN changes agency. That one line is what
      reuse means.
    - **Common mistake:** no quotes around `LOCAL=REF`. Bash stops with a
      syntax error near the opening bracket, before `ddi2sdmx` even runs.
      Use double quotes; they also work in PowerShell.
    - **Common mistake:** the version. The SDMX common set is version `1.0`;
      `ddi2sdmx` writes `1.0.0`. `IE_CSO:CL_SEX(1.0)` is refused: "the
      references have version 1.0.0 only". Copy the reference from the
      `suggest` output.
    - **Common mistake:** learners add one `--reuse` on the command line to a
      config that already has `reuse_codelists`, and lose the others. The
      command line replaces the table.
    - **Discussion:** `suggest` proposed the LFS `REGION` concept for the
      series because the IDs match. Is a region in Ireland the same concept
      as a region in a Canadian survey? When should an office share a concept
      but keep its own codelist?
    - **Extension activity:** fast finishers can add
      `time_dimension = true` to `series.toml` and run `suggest` again: a
      second SDMX concept, `TIME_PERIOD`, is proposed. Module 8 shows mapping
      rules that make the same reuse choice for every survey at once.
