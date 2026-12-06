---
description: >-
  Module 11 of the ddi2sdmx course: run many conversions at once, work out
  the next version of a structure by SDMX semantic versioning, and publish
  it to a Fusion Metadata Registry or a .Stat Suite with plan and apply.
---

# Module 11: Many conversions, and publishing to a registry

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Run one conversion per config file with `ddi2sdmx batch`, and
      choose `--workers`, `--executor` and `--cache-dir`.
    - **O2.** Read what `batch` prints, find the config that failed, and say
      what the exit code tells a script.
    - **O3.** Say whether a change to a structure is major, minor or patch,
      and work out the next version from two releases with `snapshot`,
      `compare`, `level_of` and `bump`.
    - **O4.** Preview a publication to FMR or .Stat Suite with
      `ddi2sdmx plan`, and read its report as text or JSON.
    - **O5.** Publish with `ddi2sdmx apply --yes`, with the credentials in
      environment variables, and say what `apply` refuses to do.

**Prerequisites:** [Module 10](module-10-store.md)

**Time:** 45 min self-paced / 60 min instructor-led.

**New in this module:** `ddi2sdmx batch`, `--workers`, `--executor`,
`--cache-dir`, `ddi2sdmx.registry.diff` (`snapshot()`, `compare()`,
`level_of()`, `bump()`), `ddi2sdmx plan`, `ddi2sdmx apply`, `--registry`,
`--registry-type`, `--json`, `--yes`, `--action`, `--create-agency`,
`--submit-url`, `DDI2SDMX_REGISTRY_TOKEN`, `DDI2SDMX_REGISTRY_USER`,
`DDI2SDMX_REGISTRY_PASSWORD`

---

## 1. One command for every config

Since [Module 5](module-05-languages-formats-config.md), each structure you
publish has its own config file: one per survey, one per wave. On release
day you run them all, and you want to know at a glance which ones worked.
`ddi2sdmx batch` takes the config files and runs one conversion for each,
several at a time.

Write three configs: this year's Labour Force Survey release, and the two
waves of `Survey_series.xml`, in English and French.

```toml title="lfs.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "LFS_DSD.xml"
```

```toml title="survey_2024.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2024"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX"]
validate = true
output_sdmx = "survey_2024_DSD.xml"
```

```toml title="survey_2025.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "survey_2025_DSD.xml"
```

Give `batch` the config files:

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml
3 conversions (auto: processes).
ok      ...s  lfs.toml  LFS_DSD.xml
ok      ...s  survey_2024.toml  survey_2024_DSD.xml
ok      ...s  survey_2025.toml  survey_2025_DSD.xml
3 done, 0 failed.
```

- The first line says how many conversions run, and how (section 2).
- Then one line per config, **in the order you gave them**, not the order
  they finished in: `ok`, the time it took (shown as `...s` here, since it
  varies), the config, and the file written.
- The last line counts the successes and failures.

The first and last lines go to standard error, the result lines to standard
output, so `ddi2sdmx batch ... > results.txt` keeps only the results. There
is no conversion summary: each config runs as `convert --config` would, with
its own settings (`validate = true` included), and prints one line.

Each config needs its own `output_sdmx`, in a folder that already exists:
two configs that write to the same file overwrite each other.

---

## 2. Workers, processes and the cache

Three options control how the conversions run:

| Option | What it does | Default |
| --- | --- | --- |
| `--workers N` | How many conversions run at once. | The number of CPUs, and never more than the number of configs. |
| `--executor` | `process`: each conversion in its own process. `thread`: all in one process. `auto`: threads on a Python without the GIL (a free-threaded build), processes otherwise. | `auto` |
| `--cache-dir DIR` | Keep each DDI document read in `DIR`, and reuse it while the input is unchanged. | No cache. |

On the usual Python, `auto` means processes, and the first line says so:
`(auto: processes)`. Python's global lock (the GIL) lets only one thread run
Python code at a time, so separate processes are what make conversions run
side by side. Keep `auto` unless you have measured that another choice is
faster on your files.

Reading the DDI file is most of a conversion's time. With `--cache-dir`,
each document read is kept under a hash of the input bytes, the reading
settings, the input limits and the `ddi2sdmx` version. Changing the
dimensions, the format or the languages after the first reuses it; changing
the first language, or one byte of the input, reads the file again. On the
66 MB demo series, a conversion takes 0.2 s from the cache instead of 1.8 s.

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml \
    --workers 2 --cache-dir cache
3 conversions (auto: processes).
ok      ...s  lfs.toml  LFS_DSD.xml
ok      ...s  survey_2024.toml  survey_2024_DSD.xml
ok      ...s  survey_2025.toml  survey_2025_DSD.xml
3 done, 0 failed.
```

Count the documents in the cache:

```python
from pathlib import Path

print(len(list(Path("cache").rglob("*.json"))))
```

Expected output:

```text
2
```

Three conversions, two DDI files: the two waves come from the same
`Survey_series.xml`, so they share one cache entry. The course files are
small, so the times barely change; on a survey of hundreds of megabytes, the
cache saves most of the run. A cache entry is rebuilt through the model's own
constructors, never run as code, so a damaged or tampered cache cannot
execute anything.

Force threads, with the same cache:

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml \
    --executor thread --cache-dir cache
3 conversions (threads).
...
3 done, 0 failed.
```

The cache works for a single conversion too: `convert --cache-dir`, or
`cache_dir` in a config file. [Many conversions](../guide/batch.md) has the
details, including free-threaded Python.

---

## 3. When a config fails

A colleague has already written the config for next year's wave, `pi-2026`.
The survey team has not delivered it yet:

```toml title="survey_2026.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2026"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "survey_2026_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml survey_2026.toml \
    --cache-dir cache
4 conversions (auto: processes).
ok      ...s  lfs.toml  LFS_DSD.xml
ok      ...s  survey_2024.toml  survey_2024_DSD.xml
ok      ...s  survey_2025.toml  survey_2025_DSD.xml
FAIL    ...s  survey_2026.toml  'pi-2026' is not a wave in this file. Use one of these IDs:
        pi-2024  Survey 2024
        pi-2025  Survey 2025
3 done, 1 failed.
```

The other three conversions ran and wrote their files: one failing config
does not stop the others. The `FAIL` line shows the first line of the error;
the rest of the message, here the list of waves, follows it, indented, on
standard error. The exit code is 1, so a script or a CI job sees that
something failed.

Two kinds of mistake stop the batch before any conversion starts. A config
that cannot be read, such as one with a misspelt setting (`language` instead
of `lang`):

```toml title="survey_fr.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
language = ["fr", "en"]
output_sdmx = "survey_fr_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx batch lfs.toml survey_fr.toml
Unknown key(s) in survey_fr.toml: language. Allowed: physical, ...
```

And a mistake on the command line itself, such as a config file that does
not exist:

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx batch lfs.toml survey_2027.toml
Usage: ddi2sdmx batch [OPTIONS] CONFIGS...
Try 'ddi2sdmx batch --help' for help.

Error: Invalid value for 'CONFIGS...': File 'survey_2027.toml' does not exist.
```

| What happened | Which conversions run | Exit code |
| --- | --- | --- |
| Every conversion worked | All | 0 |
| A conversion failed: wrong wave or dimension, failed validation | All the others | 1 |
| A config file cannot be read: a TOML error, an unknown setting | None | 1 |
| A config file is missing, or an option is wrong (`--workers 0`) | None | 2 |

An exit code of 1 does not tell you which case it was: read the output.
[Exit codes](../reference/exit-codes.md) lists the codes of every command.

---

## 4. Which version comes next

Once a structure is in a registry, others build on that exact version: a
data provider's file names the DSD version it follows, and a user's query
names it too. So a published version never changes. Every change gets a new
version number, `MAJOR.MINOR.PATCH`, and SDMX semantic versioning says which
part goes up:

| Level | When | Example | 1.0.0 becomes |
| --- | --- | --- | --- |
| **major** | Something users rely on goes away or changes meaning: a code, concept or component is removed; a component's role, representation or position changes; a component points at another concept; a dimension or the time dimension is added; a Dataflow points at another DSD. | A variable moves from attribute to dimension. | 2.0.0 |
| **minor** | Something is added without breaking anything: a code, a concept, an attribute, a whole new artefact; a code moves in the hierarchy. | A Dataflow is added. | 1.1.0 |
| **patch** | Only names or descriptions change. | French names are added. | 1.0.1 |

The most serious change sets the level. `ddi2sdmx.registry.diff` applies
these rules to two structure messages. Try it on two real releases.

Say the office published the Labour Force Survey structure last year as
1.0.0, without the question text. Its config was kept, so that release can be
made again:

```toml title="lfs_published.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "LFS_published.xml"
```

```console
$ ddi2sdmx convert --config lfs_published.toml
SDMX validation passed.
...
Questions linked: 0
```

This year's release is `lfs.toml`, which adds the question text, and which
`batch` wrote to `LFS_DSD.xml`. `snapshot()` reads each file, in SDMX-ML 3.0
or 2.1, into its artefacts:

```python
from pathlib import Path

from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

published = snapshot(Path("LFS_published.xml").read_bytes())
upcoming = snapshot(Path("LFS_DSD.xml").read_bytes())
for artefact in upcoming.artefacts.values():
    print(artefact)
```

Expected output:

```text
Codelist IE_CSO:CL_EMPLOYMENT_STATUS(1.0.0)
Codelist IE_CSO:CL_SEX(1.0.0)
Codelist IE_CSO:CL_REGION(1.0.0)
Codelist IE_CSO:CL_EDUCATION_LEVEL(1.0.0)
ConceptScheme IE_CSO:CS_LFS(1.0.0)
DataStructure IE_CSO:LFS(1.0.0)
Dataflow IE_CSO:DF_LFS(1.0.0)
```

`compare()` lists what changed from the old release to the new one, most
serious first; `level_of()` gives the highest level, and `bump()` raises the
old version by it:

```python
changes = compare(published, upcoming)
for change in changes:
    print(change)
level = level_of(changes)
print(level, bump("1.0.0", level))
```

Expected output:

```text
patch  ConceptScheme IE_CSO:CS_LFS: concept 'AGE': name or description changed
patch  ConceptScheme IE_CSO:CS_LFS: concept 'EMPLOYMENT_STATUS': name or description changed
patch  ConceptScheme IE_CSO:CS_LFS: concept 'SEX': name or description changed
patch 1.0.1
```

The question text went into the descriptions of three concepts
([Module 4](module-04-first-conversion.md)): descriptions only, so a patch,
and the next version is 1.0.1. Both files say version 1.0.0, and that does
not matter: artefacts are matched by type, agency and ID, ignoring the
version. `compare()` only looks at what is in the new release: `ddi2sdmx`
publishes, it never deletes.

Now suppose the office also adds employment status to the key:

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("lfs.toml")
settings["dimensions"] = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
settings["output_sdmx"] = None  # keep it in memory
wider = snapshot(convert(**settings).sdmx_bytes)
changes = compare(published, wider)
for change in changes:
    print(change)
print(level_of(changes), bump("1.0.0", level_of(changes)))
```

Expected output:

```text
major  DataStructure IE_CSO:LFS: 'EMPLOYMENT_STATUS' became a dimension (was an attribute)
major  DataStructure IE_CSO:LFS: dimension 'REGION' moved to position 3 (was 2)
major  DataStructure IE_CSO:LFS: dimension 'SEX' moved to position 2 (was 1)
...
major 2.0.0
```

`EMPLOYMENT_STATUS` was an attribute and is now a dimension: the key of every
series changes, and every data file must change with it. Dimensions keep the
order of the variables in the DDI file, so the new one comes first and moves
the other two. The three patches follow, cut here. The next version is
2.0.0, the number Module 10 gave the same change. Let the program work the
number out: it reads every change, so one that is easy to miss by hand, such
as a dimension moving, still counts.

`bump()` on its own:

```python
print(bump("1.2.3", "major"), bump("1.2.3", "minor"), bump("1.2.3", "patch"))
print(bump("1.0", "patch"), bump("1.2.3", "none"))
```

Expected output:

```text
2.0.0 1.3.0 1.2.4
1.0.1 1.2.3
```

A two-part SDMX 2.1 version such as `1.0` is read as `1.0.0`, and `none`
keeps the version. The [registry reference](../reference/api/registry.md)
documents these functions.

---

## 5. Preview a publication with `plan`

`plan` does what section 4 did, against the registry itself. It converts with
the config (writing no file), asks the registry for its latest version of the
same DSD, with the codelists and concepts it uses and the Dataflows that use
it, compares the two and proposes the next version. It only reads: it sends
nothing.

It talks to two kinds of registry:

| `--registry-type` | Registry | `--registry`: its SDMX REST base URL |
| --- | --- | --- |
| `fmr` | Fusion Metadata Registry | `https://host/ws/public/sdmxapi/rest` |
| `dotstat` | .Stat Suite, through its NSI web service | `https://host/rest` |

`plan` and `apply` need the `registry` extra:

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[registry]"
```

The commands in sections 5 to 7 need a registry. The tests that check this
course run them against a test registry, with `fmr.example.org` and
`nsi.example.org` as its addresses; use your own office's. First, a registry that does not have the Labour Force
Survey yet:

```console
$ ddi2sdmx plan --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (not in the registry yet)
Changes  : new DSD; publish as 1.0.0.
```

A first publication takes the config's `artefact_version`, 1.0.0 by default.
Now a registry that holds release 1.0.0 of section 4:

<!-- docs-test: registry LFS_published.xml -->

```console
$ ddi2sdmx plan --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
Changes  : 3 (patch)
  patch  ConceptScheme IE_CSO:CS_LFS: concept 'AGE': name or description changed
  patch  ConceptScheme IE_CSO:CS_LFS: concept 'EMPLOYMENT_STATUS': name or description changed
  patch  ConceptScheme IE_CSO:CS_LFS: concept 'SEX': name or description changed
Version  : 1.0.0 -> 1.0.1
```

The same three changes as in section 4. `plan` asks for SDMX-ML 2.1, which
both kinds of registry serve, and compares the content, not the format. The
proposed version is the registry's version raised by the level:
`artefact_version` in the config only counts for a first publication, so you
do not edit the config before each release. When the registry already has
the same content, `plan` prints `Changes  : none; nothing to publish.`

For a script, `--json` prints the same plan as JSON:

```console
$ ddi2sdmx plan --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --json
{
  "registry": "fmr https://fmr.example.org/ws/public/sdmxapi/rest",
  "dsd": "IE_CSO:LFS",
  "remote_version": "1.0.0",
  "level": "patch",
  "proposed_version": "1.0.1",
  "changes": [
    {
      "level": "patch",
      "artefact": "ConceptScheme IE_CSO:CS_LFS",
      "what": "concept 'AGE': name or description changed"
    },
    ...
  ]
}
```

`remote_version` is `null` for a first publication, and `level` is then
`new`. A release pipeline can stop on `major` and ask a person to review it.

For a .Stat Suite, change the type and the URL; the report is the same:

```console
$ ddi2sdmx plan --config lfs.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest
Registry : dotstat https://nsi.example.org/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
Changes  : 3 (patch)
...
Version  : 1.0.0 -> 1.0.1
```

A registry answers "not found" when it does not have the DSD. A wrong URL
usually gets "not found" too, but as a web page: `plan` and `apply` then stop
with `... answered 404 with a web page, not an SDMX answer: check --registry`.
A URL that reaches an SDMX service, just not the right one, gives a plain
`not in the registry yet`. If `plan` says that about a structure you know is
published, check `--registry` first.
[Publish to a registry](../guide/registries.md) has more.

---

## 6. Credentials come from the environment

Reading a registry is often open to anyone; publishing needs an account.
`ddi2sdmx` reads credentials from environment variables, and from nowhere
else:

| Variable | What it holds | For |
| --- | --- | --- |
| `DDI2SDMX_REGISTRY_TOKEN` | A bearer token. When it is set, it wins over a user and password. | .Stat Suite (a token from its Keycloak), or FMR |
| `DDI2SDMX_REGISTRY_USER` and `DDI2SDMX_REGISTRY_PASSWORD` | A user name and a password. | FMR |

Why not in the config file, or on the command line?

- A config file is made to be shared and kept in version control (Modules 5
  and 10). A token in it goes wherever the file goes, and stays in the Git
  history after you delete it.
- A command line is saved in your shell history, and while the command runs,
  other users of the machine can read it in the list of processes.
- An environment variable lives in your session only, and a CI system can
  fill it from its store of secrets.

So there is no option for them, and no setting:

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx apply --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --password secret
Usage: ddi2sdmx apply [OPTIONS]
Try 'ddi2sdmx apply --help' for help.

Error: No such option '--password'.
```

In a config file, `password` is an unknown setting and stops the
conversion, as `language` did in section 3.

Set them in the terminal you publish from. `read -rs` asks for the password
without showing it, and keeps it out of the shell history:

<!-- docs-test: skip reads a password from the keyboard -->
<!-- docs-test: env DDI2SDMX_REGISTRY_USER=publisher -->
<!-- docs-test: env DDI2SDMX_REGISTRY_PASSWORD=example -->

```bash
export DDI2SDMX_REGISTRY_USER=publisher
read -rs DDI2SDMX_REGISTRY_PASSWORD   # type the password, then Enter
export DDI2SDMX_REGISTRY_PASSWORD
```

On Windows, in PowerShell 7.1 or later, set the user with
`$env:DDI2SDMX_REGISTRY_USER = "publisher"` and ask for the password with
`$env:DDI2SDMX_REGISTRY_PASSWORD = Read-Host -MaskInput "Password"`.

The credentials are sent with every request, `plan`'s reads included, so
`plan` also works on a registry whose reads need an account. `ddi2sdmx` never
prints them. When you have finished, remove them with
`unset DDI2SDMX_REGISTRY_PASSWORD`, or close the terminal.

---

## 7. Publish with `apply`

`apply` makes the plan, then converts again with the proposed version, in
the format the registry accepts (SDMX-ML 3.0 for FMR, SDMX-ML 2.1 for .Stat
Suite), and validates the result. Without `--yes`, it stops there and tells
you what it would send:

```console
$ ddi2sdmx apply --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
Changes  : 3 (patch)
...
Version  : 1.0.0 -> 1.0.1

Nothing sent. Run again with --yes to submit 8003 bytes to https://fmr.example.org/ws/secure/sdmxapi/rest.
```

On FMR, structures are sent to the secure address: `/ws/secure/` instead of
`/ws/public/`. If your registry takes them elsewhere, give `--submit-url`.
Without `--yes`, `apply` writes nothing. To read the message before you send
it, convert it yourself with the proposed version:
`ddi2sdmx convert --config lfs.toml --artefact-version 1.0.1`. With `--yes`,
`apply` writes the message it sent to the config's `output_sdmx`.

With the credentials set, add `--yes`:

```console
$ ddi2sdmx apply --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --yes
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
...
Version  : 1.0.0 -> 1.0.1
  Success urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EMPLOYMENT_STATUS(1.0.1)
  ...
  Success urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IE_CSO:DF_LFS(1.0.1)
Published IE_CSO:LFS 1.0.1 to https://fmr.example.org/ws/secure/sdmxapi/rest.
```

The `Success` lines are the registry's own answer, here one per artefact;
their wording depends on the registry. Every artefact is sent at 1.0.1, the
unchanged codelists too: one release, one version. If the registry refuses
something, its `Failure` or `Error` lines are printed, then
`The registry did not accept everything`, and the exit code is 1.

On FMR, `--action` chooses the import action. The default, `auto`, uses
`Append` for a DSD the registry does not have yet, and `Replace` for a new
version of one it has: FMR refuses `Append` for a new version of an artefact
it holds, and `Replace` adds the new version while keeping the earlier ones.
`--action Append`, `Merge` or `Replace` forces one.

A .Stat Suite takes SDMX-ML 2.1 at `{registry}/structure`, with a token:

```console
$ ddi2sdmx apply --config lfs.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest --yes
Registry : dotstat https://nsi.example.org/rest
...
Version  : 1.0.0 -> 1.0.1
...
Published IE_CSO:LFS 1.0.1 to https://nsi.example.org/rest/structure.
```

`apply` refuses to send in four cases. In the first three it prints why and
exits with 1; in the last there is nothing to do, and it exits with 0.

| Case | What `apply` prints |
| --- | --- |
| No credentials in the environment | `No registry credentials: set DDI2SDMX_REGISTRY_TOKEN, or DDI2SDMX_REGISTRY_USER and DDI2SDMX_REGISTRY_PASSWORD.` |
| FMR does not know the agency | `The registry has no agency IE_CSO. Ask its administrator to add it, or pass --create-agency to add it to the registry's agency scheme (SDMX:AGENCIES).` |
| The registry already has other content at the version it would publish, left by a manual upload, say | `The registry already has different content at these versions, and sending would overwrite it: ConceptScheme IE_CSO:CS_LFS(1.0.1). Remove or rename them in the registry, then run apply again.` |
| The registry already has the same content | The plan, ending in `Changes  : none; nothing to publish.` |

For the third case, `apply` asks the registry for each artefact at the
version it is about to publish: a published version is never overwritten.
The first three checks run with or without `--yes`, so a run without `--yes`
that ends in `Nothing sent` will not stop on one of them once you add
`--yes`. `--create-agency` adds a missing agency to FMR's agency scheme
first, keeping the other agencies, and says so:
`Added agency IE_CSO to the registry's agency scheme (SDMX:AGENCIES).`
Without `--yes`, it says `It would first add agency IE_CSO …` instead. Ask
your registry's administrator before you use it.

With `--metadata`, `plan` and `apply` also publish the study documentation
as reference metadata ([Write reference metadata](../guide/reference-metadata.md)):
the metadata structure `DDI_C_MSD` once, then the report of each release.
`plan --metadata` adds a line for each artefact and one for the report.
`apply --metadata` lists its requests in order, and stops at the first one
the registry refuses. On a .Stat Suite the report goes through its Transfer
service, so `apply` also needs `--transfer-url` and `--dataspace`.
[Publish to a registry](../guide/registries.md#publish-the-reference-metadata-too)
has the details.

---

## Exercises

!!! example "Scenario"
    You publish Survey 2025 (agency `EXAMPLE`) to your office's Fusion
    Metadata Registry and to its .Stat Suite. Version 1.0.0, in English and
    without a Dataflow, is already in both. The translators have delivered
    the French labels, and the .Stat Suite needs a Dataflow. A colleague has
    also prepared a config for the Labour Force Survey's employment table.

**Exercise 1 (O1, O2).** Write `survey_en.toml` (the 2025 wave, `EXAMPLE`,
English, dimensions `SEX` and `REGION`, validated, output `survey_en.xml`)
and `survey_bi.toml` (the same in English and French, with a Dataflow, output
`survey_bi.xml`). Your colleague's config is below. Run the three with two
workers and a cache in `cache`. Which config failed, why, and what exit code
did `batch` return? Fix it and run the three again.

```toml title="lfs_emp.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "EMPLOYMNET_STATUS"]
validate = true
output_sdmx = "lfs_emp.xml"
```

??? success "Answer"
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

**Exercise 2 (O3).** `survey_en.xml` is what the registry holds as 1.0.0, and
`survey_bi.xml` is the new release. From Python, count the changes at each
level, and work out the next version. Which single change makes it more than
a patch?

??? success "Answer"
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

**Exercise 3 (O4).** Write the command that shows, as JSON, what publishing
`survey_bi.toml` to the FMR at
`https://fmr.example.org/ws/public/sdmxapi/rest` would change. Which fields
give the level and the version to publish, and why is it not the version in
`survey_bi.toml`?

??? success "Answer"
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

**Exercise 4 (O5).** Publish `survey_bi.toml` to the .Stat Suite at
`https://nsi.example.org/rest`. You have a token from its Keycloak. Write the
commands, from setting the token to the publication, so that the token is
never written in a file or on a command line. Which format does `apply` send,
to which address?

??? success "Answer"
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

---

## Quiz

???+ question "Question 1 (O1): You run `ddi2sdmx batch` with `--executor auto` on the usual Python, which has the GIL. How do the conversions run?"
    **A.** One after the other, in one thread.

    **B.** In threads, in one process.

    **C.** In separate processes, side by side.

    **D.** It depends on `--cache-dir`.

    ??? success "Answer"
        **C.** `auto` uses threads only on a Python without the GIL. With
        the GIL, only one thread runs Python code at a time, so `batch`
        uses processes.

???+ question "Question 2 (O1): With `--cache-dir cache`, which change makes the next conversion read the DDI file again?"
    **A.** Another `--dimension`.

    **B.** `--lang en --lang fr` instead of `--lang en`.

    **C.** `--format sdmx-json-2.0`.

    **D.** One corrected label in the DDI file.

    ??? success "Answer"
        **D.** The cache key is a hash of the input bytes, with the reading
        settings, the limits and the `ddi2sdmx` version. The dimensions, the
        format and a second language do not change what is read. Changing
        the first language would also read the file again.

???+ question "Question 3 (O2): You run `batch` on four configs, and the second one names a wave that is not in its file. What happens?"
    **A.** The batch stops at the second config; the third and fourth do
    not run.

    **B.** The other three run and write their files; the second line says
    `FAIL`; the exit code is 1.

    **C.** All four run, and the exit code is 0 because three worked.

    **D.** Nothing runs, and the exit code is 2.

    ??? success "Answer"
        **B.** One failing conversion does not stop the others, and the
        results are printed in the order given. Any failure makes the exit
        code 1.

???+ question "Question 4 (O2): `ddi2sdmx batch a.toml b.toml` exits with code 2 and converts nothing. What is the likely cause?"
    **A.** `b.toml` names an unknown dimension.

    **B.** `b.toml` does not exist.

    **C.** `b.toml` has a misspelt setting.

    **D.** Validation failed for `a.toml`.

    ??? success "Answer"
        **B.** Exit code 2 means the command line itself was wrong, such as
        a config file that does not exist. A misspelt setting also stops
        everything, but with code 1; an unknown dimension or a failed
        validation fails one conversion only.

???+ question "Question 5 (O3): The registry has a DSD at 2.3.1. Your new release removes one code from a codelist and adds French names. Which version do you publish?"
    **A.** 2.3.2

    **B.** 2.4.0

    **C.** 3.0.0

    **D.** 2.3.1, the same: no dimension changed.

    ??? success "Answer"
        **C.** Removing a code is major: data that uses it is no longer
        valid. The most serious change sets the level, and a major bump
        gives 3.0.0.

???+ question "Question 6 (O3): What does `compare(old, new)` do with a Dataflow that is in `old` and not in `new`?"
    **A.** It reports it as a major change: removed.

    **B.** It ignores it: only artefacts in `new` are compared.

    **C.** It reports it as a minor change.

    **D.** It raises an error.

    ??? success "Answer"
        **B.** `ddi2sdmx` publishes and never deletes, so only what is in the
        new release is compared with the registry.

???+ question "Question 7 (O4): What does `ddi2sdmx plan` send to the registry?"
    **A.** The new structure, marked as a draft.

    **B.** Nothing: it reads the registry's latest version and compares.

    **C.** The new structure, which the registry stores without publishing.

    **D.** Only the changed artefacts.

    ??? success "Answer"
        **B.** `plan` only reads. `apply` is the command that sends, and
        only with `--yes`.

???+ question "Question 8 (O4): `plan` says `not in the registry yet` for a structure you published last month. What do you check first?"
    **A.** The `--registry` URL.

    **B.** The `artefact_version` in the config.

    **C.** The cache.

    **D.** Your credentials.

    ??? success "Answer"
        **A.** The registry answers "not found" for a DSD it does not have.
        A wrong path that answers with a web page stops `plan` with
        `check --registry`, but one that reaches another SDMX service, or the
        wrong registry, looks just like a DSD it does not have.
        `artefact_version` plays no part in the lookup, which uses the agency
        and the DSD ID.

???+ question "Question 9 (O5): Where do you give `apply` the FMR password?"
    **A.** In the config file, as `password`.

    **B.** On the command line, with `--password`.

    **C.** In the environment variables `DDI2SDMX_REGISTRY_USER` and
    `DDI2SDMX_REGISTRY_PASSWORD`.

    **D.** In the registry URL, as `https://user:password@host/...`.

    ??? success "Answer"
        **C.** Credentials come only from the environment. A config file is
        shared and kept in version control; a command line, URL included, is
        kept in the shell history and visible in the list of processes. There
        is no `password` setting and no `--password` option.

???+ question "Question 10 (O5): `apply --yes` stops with `The registry already has different content at these versions`. What happened?"
    **A.** Your credentials were refused.

    **B.** The registry already holds an artefact at the version `apply`
    proposed, with other content, and `apply` will not overwrite it.

    **C.** The structure has no changes.

    **D.** The registry does not know your agency.

    ??? success "Answer"
        **B.** A published version never changes. Remove or rename the
        artefact the message names in the registry, then run `apply` again.

---

## Check yourself

- [ ] I can run one conversion per config file with `ddi2sdmx batch`, and
  choose `--workers`, `--executor` and `--cache-dir`. (O1)
- [ ] I can read what `batch` prints, find the config that failed, and say
  what the exit code means. (O2)
- [ ] I can say whether a change is major, minor or patch, and work out the
  next version with `snapshot`, `compare`, `level_of` and `bump`. (O3)
- [ ] I can preview a publication to FMR or .Stat Suite with `plan`, as text
  or JSON. (O4)
- [ ] I can publish with `apply --yes`, with the credentials in environment
  variables, and say what `apply` refuses to do. (O5)

---

!!! tip "Instructor notes"
    - **Use a test registry.** Never demonstrate `apply --yes` on the
      production registry. If your office has no test FMR or .Stat Suite,
      run sections 5 to 7 from the recorded output on this page, and spend
      the time on section 4, which runs offline and gives the same versions.
    - **Show the order.** In section 1, point out that the result lines come
      in the order of the configs on the command line, not the order they
      finished. Learners who pipe the output to a file can rely on it.
    - **Common mistake:** two configs with the same `output_sdmx`. Both lines
      say `ok`, and the last one to finish wins. Give each config its own
      output file, in a folder that exists.
    - **Common mistake:** `--registry` set to the address of the registry's
      web page, or without its `/rest` at the end. Symptom: `plan` stops with
      `answered 404 with a web page, not an SDMX answer: check --registry`.
      When the wrong URL still reaches an SDMX service, `plan` says
      `not in the registry yet` instead, and on FMR `apply` then says the
      registry has no agency. Use the SDMX REST base URL from the table in
      section 5.
    - **Common mistake:** `--registry-type FMR` in capitals. Symptom: exit
      code 2 and `'FMR' is not one of 'fmr', 'dotstat'`.
    - **Common mistake:** `export DDI2SDMX_REGISTRY_PASSWORD=...` typed in
      full. It works, but the password is now in the shell history. Show
      `read -rs`, and in CI, the job's secret variables.
    - **Discussion:** Module 10 numbered the new-dimension release 2.0.0,
      and section 4 shows the rules agree. Ask what a data provider who
      sends files against 1.0.0 would see if it had been numbered 1.1.0
      instead, and why a major number warns them.
    - **Extension activity:** fast finishers with a test registry write a
      short Python script that calls `ddi2sdmx.registry.plan()` for each
      config (with `make_registry()` and `load_config()`), and stops with a
      message when any plan's `level` is `major`. The
      [registry reference](../reference/api/registry.md) documents `plan()`
      and `make_registry()`.
