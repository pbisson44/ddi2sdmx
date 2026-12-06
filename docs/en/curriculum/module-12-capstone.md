---
description: >-
  Module 12 of the ddi2sdmx course, the capstone: make three releases from
  start to finish, a bilingual survey structure, a republished wave with
  its next version, and a traced, stored release, each marked by a rubric.
---

# Module 12: Capstone: three releases, start to finish

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Turn a survey's DDI-L files and a publication brief into a
      release: inspect the file, choose the dimensions from the table to be
      published, keep every choice in a config file, and write validated
      SDMX-ML 3.0 and SDMX-JSON 2.0.
    - **O2.** Republish one wave of a series so that it refers, by rule, to
      the codelist and concept another wave already published.
    - **O3.** Work out the next version of a changed structure offline with
      `ddi2sdmx.registry.diff`, and explain the level of each change.
    - **O4.** Make a release reproducible and traced: fix its version and
      time, write its provenance, and trace a published item to its DDI
      source.
    - **O5.** Record a release in a store, check files against its lineage
      and the store against its hashes, and tell a changed file from a
      changed release.

**Prerequisites:** [Module 11](module-11-batch-and-registry.md)

**Time:** 90 min self-paced / 120 min instructor-led.

**New in this module:** no new commands. The projects put together what
Modules 3 to 11 taught: `inspect`, `convert --config`, `--key-from`, mapping
files and `ddi2sdmx mapping`, `reuse_from`, `snapshot()`, `compare()`,
`level_of()` and `bump()`, `--output-prov`, `prov trace`, `store record`,
`store lineage --check` and `store verify`.

---

## 1. How the capstone works

The capstone is the course's final assessment. It has three projects. Each
is a release that a statistical office makes, from the DDI files the survey
team sends to a checked output:

| Project | The release | Skills |
| --- | --- | --- |
| 1 | The Labour Force Survey, in English and French, for a partner's portal and the office's registry | O1 |
| 2 | Survey 2025, republished to share the 2024 sex codelist and concept, at its next version | O2, O3 |
| 3 | The Labour Force Survey as version 1.0.0, traced, stored and checked for an audit | O4, O5 |

Sections 2 to 4 give each project's brief: the situation, the files, and the
rules of the game. The work itself is under [Exercises](#exercises): one
exercise per project, with its **rubric** (what is assessed) and a
reference solution. The quiz at the end covers the whole course.

**How to work.** Start from a new, empty folder, so that nothing from earlier
modules gets in the way, and write the course files there:

```bash
mkdir capstone
cd capstone
```

```console
$ ddi2sdmx demo --with-inputs
Wrote LFS.xml
Wrote Ireland_LabourSurvey.xml
Wrote Survey_series.xml
Demo complete!
...
```

Work in pairs if you can: one types, the other reads the brief and checks
the rubric; swap at each project. Use the [cheat sheet](cheat-sheet.md), the
modules and the guide as much as you like. Open a reference solution only
once you have handed in the project: it is one correct solution among
others. Suggested times, working alone: 25 minutes for Project 1, 30 for
Project 2, 30 for Project 3, and 5 for the quiz.

**What is assessed.** Each rubric is a table: the criterion, what meets it,
and how to check it. Each criterion is met or not yet; a project passes when
every criterion is met. Check your own work with the last column before you
hand in: it is what the marker runs.

**What to hand in.** The folder, with the files each brief names (config
files, rules, outputs, the stores), and a short note, a few lines per
project, that answers the brief's questions. Anyone must be able to make
your releases again from the folder alone.

---

## 2. Project 1 brief: the Labour Force Survey release

The Central Statistics Office (`IE_CSO`) sends its Labour Force Survey 2020
structure to an international partner. The partner's portal shows every
table in English and French, reads SDMX-JSON 2.0 and loads data by Dataflow.
The office's own registry reads SDMX-ML 3.0. Both want the question text.

**The files.** `LFS.xml` describes the survey; `Ireland_LabourSurvey.xml`
holds its questions. The dissemination team sends an extract of the table it
will publish: persons, in thousands, for three of the eight regions. Write
it to your folder:

```csv title="lfs_table.csv"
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

**The rules of the game.**

- The dimensions are the columns that identify one row of this table, no
  more and no fewer.
- Every choice is in one config file, `lfs_release.toml`: anyone can run it
  next year and get the same structure.
- Two outputs, both validated: `lfs_release.xml` (SDMX-ML 3.0) and
  `lfs_release.json` (SDMX-JSON 2.0), from that one config file. The JSON
  run adds only `--format` and `--output-sdmx` on the command line.

**Questions for your note.** Which variables are dimensions, and why? Which
names will the partner see in French, and what would it take to have the
others in French?

---

## 3. Project 2 brief: the survey series, republished

Last year the office published the two waves of its household survey,
owned by `EXAMPLE`, in English and French, as version 1.0.0. Each message
carries a copy of the sex codelist, and its own sex concept in its own
concept scheme. The registry team now wants every survey to refer to the
ones published with Survey 2024, `EXAMPLE:CL_SEX(1.0.0)` and
`EXAMPLE:CS_SURVEY_2024(1.0.0).SEX`, and to do it by rule, so that next
year's surveys follow without anyone retyping a list. Survey 2025 is the
first to be republished.

**The files.** `Survey_series.xml` holds both waves. Make the two structures
the registry holds now, as they were published last year:

```bash
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --lang en --lang fr --dataflow \
    --output-sdmx series_2024.xml --validate
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --lang en --lang fr --dataflow \
    --output-sdmx published_2025.xml --validate
```

`series_2024.xml` is Survey 2024; `published_2025.xml` is Survey 2025 as the
registry holds it, version 1.0.0, with `SEX` and `REGION` as dimensions.

**The version rules.** A structure the registry holds is never changed in
place: changed content goes out under a new version, and SDMX 3.0 semantic
versioning says which. `ddi2sdmx.registry.diff` rates each change:

| Level | When | From 1.2.3 |
| --- | --- | --- |
| major | Something users rely on goes away or changes meaning: a code, concept or component removed; a component's role, representation or position changed; a component pointing at another concept; a dimension or the time dimension added | 2.0.0 |
| minor | Something added without breaking anything: a code, a concept, an attribute, a new artefact | 1.3.0 |
| patch | Only names or descriptions changed | 1.2.4 |

Four functions do the work, with no registry:

- `snapshot(data)` reads the bytes of an SDMX-ML 3.0 or 2.1 structure
  message; its `find(kind, agency, id)` gives one artefact, with its
  `version`;
- `compare(old, new)` lists the changes from `old`, what the registry holds,
  to `new`, each with its level;
- `level_of(changes)` gives the highest level, or `none`;
- `bump(version, level)` gives the next version.

`ddi2sdmx plan` does the same against a live registry
([Module 11](module-11-batch-and-registry.md),
[Publish to a registry](../guide/registries.md)). The
[registry reference](../reference/api/registry.md) documents the functions.

**The rules of the game.**

- The reuse is in a mapping file, `rules.toml`, not in `--reuse` options or
  `reuse_codelists`.
- The republished Survey 2025 is in English and French, with a Dataflow,
  validated, and every setting is in `series_2025.toml`. It writes
  `series_2025.xml`.
- Work offline: compare with the files above.
- The release goes out at the version the comparison gives.

**Questions for your note.** Which version does the republished Survey 2025
get, and why that level?

---

## 4. Project 3 brief: a release you can audit

On 2 November 2026 the office publishes the Labour Force Survey release of
Project 1 as version 1.0.0. From now on, its quality rules ask four things
of every release:

1. **Reproducible:** the version and the header time are fixed in the config
   file, so the release can be rebuilt byte for byte.
2. **Traced:** its provenance is kept, so the office can tell a user which
   DDI variable each dimension came from.
3. **Stored:** it is recorded in the office's store, `releases.db`, under the
   subject `IE_CSO:LFS`, valid from 1 January 2020, the year the data cover.
4. **Checked:** before it is archived, the input files are checked against
   the release's lineage, and the store against its hashes.

**The files.** The inputs and the config of Project 1. An auditor also brings
a copy of the two input files from the office's archive. Make it now: one of
the files was saved by an editor on Windows on its way into the archive.

```python
from pathlib import Path

Path("archive").mkdir(exist_ok=True)
for name in ("LFS.xml", "Ireland_LabourSurvey.xml"):
    data = Path(name).read_bytes()
    if name == "LFS.xml":
        data = data.replace(b"\n", b"\r\n")  # Windows line endings
    Path("archive", name).write_bytes(data)
```

**The rules of the game.**

- One config file, `lfs_1.0.toml`, writes `lfs_1.0.xml` and its provenance,
  `lfs_1.0_prov.ttl`. Keep the provenance in a store of its own, `prov_db`.
- Keep the two roots that `store record` prints: the release's and its
  lineage's.
- Nothing you run to answer the auditor may overwrite the release's files.

**Questions for your note.** Which DDI variable, on which line of which file,
did the `EMPLOYMENT_STATUS` dimension come from? Can release 1.0.0 be rebuilt
from the auditor's copy?

---

## Exercises

!!! example "Scenario"
    You have joined the dissemination unit of a statistical office. Three
    releases are due this month: the Labour Force Survey for an international
    partner, the household survey's 2025 wave with the codelist the registry
    team wants shared, and the Labour Force Survey's official version 1.0.0,
    which the quality unit will audit. Your head of unit will mark each one
    against its rubric before it goes out.

**Exercise 1 (O1).** Project 1: make the Labour Force Survey release of
section 2. Hand in `lfs_release.toml`, `lfs_release.xml`, `lfs_release.json`
and your note.

| Criterion | What meets it | How to check it |
| --- | --- | --- |
| Looked before converting | The note names the file's wave and its five variables, and which are coded | `ddi2sdmx inspect LFS.xml` |
| The key fits the table | `Sex`, `Region` and `Employment Status` are the dimensions; `Age` and `Education Level` are attributes | `--key-from lfs_table.csv` finds the same three |
| Every choice on record | `lfs_release.toml` holds both files, the agency, both languages, the dimensions, the Dataflow, validation and the output | `ddi2sdmx convert --config lfs_release.toml`, with no other option, writes `lfs_release.xml` |
| Both formats, validated | `lfs_release.xml` and `lfs_release.json`, each with `SDMX validation passed.`; the JSON run adds only `--format` and `--output-sdmx` | The output of both runs, and the two commands |
| Owned, linked, loadable | Agency `IE_CSO`, three questions linked, a Dataflow `DF_LFS` | `Questions linked: 3` in the summary; the Dataflow in the file |
| Honest about French | The note names the only French names and says why the others are in English only | Count the names by language in `lfs_release.xml` |

??? success "Answer"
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

**Exercise 2 (O2, O3).** Project 2: republish Survey 2025 as section 3 asks.
Hand in `rules.toml`, `series_2025.toml`, `series_2025.xml` and your note.

| Criterion | What meets it | How to check it |
| --- | --- | --- |
| Reuse by rule | `rules.toml` makes sex and region dimensions by rule, and its sex rule refers to `EXAMPLE:CL_SEX(1.0.0)` and `EXAMPLE:CS_SURVEY_2024(1.0.0).SEX` | `ddi2sdmx mapping rules.toml --physical Survey_series.xml --physical-instance pi-2025` |
| Every setting on record | `series_2025.toml` holds the wave, the agency, both languages, the mapping file, the reuse file, the Dataflow and validation | `ddi2sdmx convert --config series_2025.toml` alone passes validation |
| The reuse happened | `series_2025.xml` defines no `CL_SEX` and no `SEX` concept; its `SEX` dimension refers to the 2024 ones | List the codelists and the dimensions' references |
| The version worked out | `compare()` against `published_2025.xml` gives two major changes, both from the reused `SEX` concept, so 1.0.0 becomes 2.0.0 | The script in the answer |
| Released at that version | Every artefact that `series_2025.xml` defines is at 2.0.0 | `bump()` of the published version equals the new one, and the `version` of each artefact in the file is 2.0.0 |
| The level explained | The note says what made it major, and for whom | Read the note |

??? success "Answer"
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

**Exercise 3 (O4, O5).** Project 3: publish and archive version 1.0.0 of the
Labour Force Survey release as section 4 asks, then answer the auditor. Hand
in `lfs_1.0.toml`, `lfs_1.0.xml`, `lfs_1.0_prov.ttl`, `releases.db` and your
note.

| Criterion | What meets it | How to check it |
| --- | --- | --- |
| Reproducible | `lfs_1.0.toml` fixes `artefact_version` and `prepared` | The header of `lfs_1.0.xml` has the time from the config, and `store record`'s rebuild has the same hash as the file |
| Traced | The provenance file is written, and the note names the variable `V_EMPSTAT`, line 38 of `LFS.xml` | `ddi2sdmx prov trace` on the dimension's URN |
| Stored | One release of `IE_CSO:LFS`, valid from 2020-01-01; both roots in the note | `ddi2sdmx store history --db releases.db --subject IE_CSO:LFS` |
| The published file is the release | The hash of `lfs_1.0.xml` is the one on the lineage's `output` line | `file_hash()` and `store lineage` |
| Inputs and store checked | Both inputs `matches`; the store has no changed object | `store lineage --check` and `store verify` |
| The auditor answered | The note says that the archive's `LFS.xml` has other bytes, and whether release 1.0.0 can be rebuilt from it, with the evidence | `--check` on the copy, and the root of a conversion of the copy |

??? success "Answer"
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

---

## Quiz

???+ question "Question 1 (O1): `LFS.xml` has English labels only. You convert it with `--lang en --lang fr`. What is in French in the output?"
    **A.** Every name, translated by `ddi2sdmx`.

    **B.** Nothing: the conversion stops, because the French is missing.

    **C.** Only the few names `ddi2sdmx` writes itself, such as the concept
    scheme's.

    **D.** The code names, but not the codelist names.

    ??? success "Answer"
        **C.** `ddi2sdmx` never translates: a name with no French is written
        in English only. The fix is a French label in the DDI file.

???+ question "Question 2 (O1): The output of Project 1 passed `--validate`. Which of these does validation not tell you?"
    **A.** That the file follows the official schema of its format.

    **B.** That no two artefacts have the same ID.

    **C.** That every reference points at something that exists.

    **D.** That the dimensions are the right ones for the table.

    ??? success "Answer"
        **D.** Validation checks that the file is correct SDMX. Whether the
        key fits the data is your decision; `--key-from` checks it against a
        data file.

???+ question "Question 3 (O1): Your config file lists `dimensions`, and you add `--key-from lfs_table.csv` on the command line. Which dimensions does the DSD get?"
    **A.** The key found in the data: the command line wins.

    **B.** The list in the config file: dimensions you give win, and
    `--key-from` is not used.

    **C.** Both together.

    **D.** None: the command stops because they disagree.

    ??? success "Answer"
        **B.** `--key-from` is used only when no dimensions are given, by
        `--dimension`, `dimensions` or a mapping rule. The summary then has
        no `Key from data` line: check for it.

???+ question "Question 4 (O2): A script converts `Survey_series.xml` without `--physical-instance`, and exits with code 0. What did it write?"
    **A.** One DSD per wave.

    **B.** The first wave only.

    **C.** One DSD with the variables of both waves, which fits neither
    wave's data, after a warning.

    **D.** Nothing: a series file needs a wave.

    ??? success "Answer"
        **C.** The warning names the waves, and the exit code is 0, so a
        script carries on. Give the wave, as Project 2 does with
        `physical_instance`.

???+ question "Question 5 (O2): A mapping rule refers to `EXAMPLE:CL_SEX(1.0.0)`, and the conversion stops with `is not in the references`. What is missing?"
    **A.** `validate = true`

    **B.** The file that defines `EXAMPLE:CL_SEX(1.0.0)`, in `reuse_from`.

    **C.** A second rule for the codelist.

    **D.** `--dimension SEX`

    ??? success "Answer"
        **B.** A reused artefact must be in the built-in SDMX common set or in
        a file given with `reuse_from` (`--reuse-from`). The message names
        `reuse_codelists` even when a rule asked for the reuse.

???+ question "Question 6 (O3): The registry holds version 1.2.0. `compare()` lists one minor and two patch changes. Which version do you publish?"
    **A.** 1.2.0

    **B.** 1.2.2

    **C.** 1.3.0

    **D.** 2.0.0

    ??? success "Answer"
        **C.** `level_of()` gives the highest level, minor, and
        `bump("1.2.0", "minor")` gives 1.3.0. The patch changes go out with it.

???+ question "Question 7 (O3): Which of these changes is major?"
    **A.** French names added to every code.

    **B.** A code added to `CL_REGION`.

    **C.** A new attribute.

    **D.** A concept removed from a concept scheme.

    ??? success "Answer"
        **D.** Whoever refers to the removed concept loses it. Names alone
        are a patch; an added code or attribute is minor.

???+ question "Question 8 (O3): What does `ddi2sdmx plan` send to the registry?"
    **A.** The new structure, at the next version.

    **B.** Nothing: it reads the registry's latest version, lists the
    differences and proposes the next version.

    **C.** Only the changed artefacts.

    **D.** The credentials, to check them.

    ??? success "Answer"
        **B.** `plan` sends nothing. `apply` sends, and only with `--yes`.
        Project 2 does what `plan` does, offline.

???+ question "Question 9 (O4): The config file says `prepared = 2026-11-02T09:00:00Z`, and `SOURCE_DATE_EPOCH` is set to 27 October 2026. Which time is in the header?"
    **A.** 27 October 2026.

    **B.** 2 November 2026, 09:00 UTC.

    **C.** The time the command ran.

    **D.** None: the command stops because the two disagree.

    ??? success "Answer"
        **B.** `prepared` (or `--prepared`) comes first, then
        `SOURCE_DATE_EPOCH`, then the clock.

???+ question "Question 10 (O4): A user asks which DDI variable the published `EMPLOYMENT_STATUS` dimension came from. Where is the answer?"
    **A.** In the DSD.

    **B.** In the provenance: `prov trace` on the dimension's URN gives the
    variable, its file, line and bytes.

    **C.** In `store history`.

    **D.** In the conversion summary.

    ??? success "Answer"
        **B.** The DSD holds SDMX IDs only. The provenance links each SDMX
        artefact to the DDI object it was made from.

???+ question "Question 11 (O5): `store lineage --check` says `changed` for a copy of `LFS.xml`, but a conversion of the copy gives the release's root. What do you conclude?"
    **A.** The store is damaged.

    **B.** The copy has other bytes, but the same content for `ddi2sdmx`:
    the release can be rebuilt from it.

    **C.** The release cannot be rebuilt.

    **D.** The lineage is wrong and must be recorded again.

    ??? success "Answer"
        **B.** The lineage compares the hash of the file's bytes; the root
        is the content ID of what the conversion made. Line endings change
        the first and not the second. A damaged store is what `store verify`
        finds.

---

## Check yourself

- [ ] I can turn DDI-L files and a brief into a validated release in
  SDMX-ML 3.0 and SDMX-JSON 2.0, with every choice in a config file. (O1)
- [ ] I can republish a wave so that it refers, by rule, to the codelist and
  concept another wave published. (O2)
- [ ] I can work out the next version of a structure with
  `ddi2sdmx.registry.diff`, and explain the level of each change. (O3)
- [ ] I can make a release reproducible and traced, and trace a published
  item to its DDI source. (O4)
- [ ] I can record a release, check files and the store, and tell a changed
  file from a changed release. (O5)

---

!!! tip "Instructor notes"
    - **Before the session:** run this page's commands on a learner's
      machine. Project 3 needs the `sparql` extra for `prov load` and
      `prov trace`; without it they stop with `The SPARQL store needs
      pyoxigraph`.
    - **Timing (120 min):** 10 minutes to read section 1 together and set up
      the folders, 30 for Project 1, 35 for Project 2, 35 for Project 3, and
      10 to go through the quiz. Pairs that finish early take the extension
      activity; pairs that run late hand in what they have, and finish the
      rest as homework.
    - **Pairs:** as in the rest of the course, one types and one checks the
      rubric, and they swap at each project. Ask each pair to hand in one
      folder and one note.
    - **Marking:** mark each rubric line met or not yet, from the folder
      alone. Copy it, run the "How to check it" column in the copy, and read
      the note. A project passes when every line is met; send the lines not
      met back once, and do not take marks off. Accept any correct solution:
      `key_from` instead of `dimensions` in Project 1, other rule patterns
      in Project 2. Reuse given with `--reuse` or `reuse_codelists` does not
      meet "Reuse by rule".
    - **Mark the reasons, not the wording.** In Project 2, "major, because the
      `SEX` concept leaves the 2025 concept scheme" meets the line; "major,
      because the script says so" does not.
    - **Common mistake:** in Project 1, `--key-from` added to the config that
      already lists the dimensions. Symptom: no `Key from data` line, and the
      list's dimensions. Run the check without the config.
    - **Common mistake:** in Project 2, no `reuse_from`. Symptom:
      `reuse_codelists: EXAMPLE:CL_SEX(1.0.0) is not in the references`.
      The message names the config setting even when a rule asked for the
      reuse.
    - **Common mistake:** in Project 2, comparing with `series_2024.xml`
      instead of `published_2025.xml`. Symptom: every line says
      `new artefact`, and the level is minor. Compare with the version the
      registry holds of the same structure.
    - **Common mistake:** in Project 3, the release root given to
      `store lineage`. Symptom: `... is not a lineage node.` The lineage root
      is on the `lineage` line.
    - **Common mistake:** in Project 3, the auditor's copy converted with
      the config as it is. It overwrites `lfs_1.0.xml` and `lfs_1.0_prov.ttl`,
      and the new provenance has the copy's byte ranges. Set `output_sdmx` and
      `output_prov` to `None`, or give other names on the command line.
    - **Discussion:** in Project 2, what level would reusing the codelist
      alone give? None: the 2025 structure already refers to the same
      `EXAMPLE:CL_SEX`, so there is nothing new to publish. Then ask what the
      concept reuse buys (one sex concept for every survey) and who pays for
      it (whoever used `CS_SURVEY_2025(1.0.0).SEX`).
    - **Extension activity:** write a config for the published Survey 2025
      (the command of section 3), record it and `series_2025.toml` as two
      releases of `EXAMPLE:SURVEY` in a store, and compare them with
      `store diff`: it lists `CL_SEX` as removed, which `compare()` leaves
      out, since publishing never deletes from a registry. Or, with a test
      registry, run `ddi2sdmx plan` on `series_2025.toml`
      ([Module 11](module-11-batch-and-registry.md)) and check that it
      proposes 2.0.0. Or sign `lfs_1.0.xml`
      ([Module 15](module-15-signing.md)).
