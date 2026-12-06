---
description: >-
  Every ddi2sdmx command and Python call the course uses, grouped by task,
  on one page.
---

# Cheat sheet

Every command and Python call the course uses, by task. The examples run on
the course files that `ddi2sdmx demo --with-inputs` writes; the module in
brackets teaches each one.

## Set up (Module 2)

<!-- docs-test: skip installs a package -->

```bash
pip install ddi2sdmx                          # the basic install
pip install "ddi2sdmx[fast,sparql,proofs]"    # with extras
```

```bash
ddi2sdmx --version
ddi2sdmx convert --help                       # every option of a command
ddi2sdmx demo --with-inputs                   # write the course files
```

## Look inside a file (Module 3)

```bash
ddi2sdmx inspect LFS.xml                      # waves and components
ddi2sdmx inspect Survey_series.xml --lang fr  # labels in French
ddi2sdmx inspect LFS.xml --json               # the same, as JSON
```

```python
from ddi2sdmx.inspection import inspect_file

info = inspect_file("LFS.xml")
waves = [w.id for w in info.waves]
candidates = [c.name for c in info.components if c.role == "dimension"]
```

| Column | Meaning |
| --- | --- |
| ROLE | `dim`, `attr` or `time` in a default conversion |
| NAME | What `--dimension` takes |
| TYPE | `Code`, `Numeric`, `Text` or `DateTime` |
| CODES | Codes in its codelist |
| MERGED | DDI variables folded into it |

## Convert (Module 4)

```bash
ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION \
    --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml --validate
```

| Option | Does |
| --- | --- |
| `--physical FILE` | The DDI-L (or DDI-Codebook) file |
| `--output-sdmx FILE` | Where to write; without it, standard output |
| `--dimension NAME` | A dimension; repeat for each. Default: every coded variable |
| `--agency ID` | The SDMX agency that owns the output |
| `--questionnaire FILE` | A DDI-L file with the question text |
| `--validate` | Check the schema, the IDs and every reference |
| `--dsd-id ID` | The DSD's ID; default: the file name |
| `--output-msd FILE`, `--output-metadata FILE` | Also write the study documentation, from DDI-Codebook or DDI-L, as reference metadata ([guide](../guide/reference-metadata.md)) |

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
counts = (result.stats.n_dimensions, result.stats.n_attributes)
```

## Languages, formats and config files (Module 5)

```bash
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --lang en --lang fr --agency EXAMPLE \
    --format sdmx-json-2.0 --output-sdmx series.json --validate
ddi2sdmx inspect Survey_series.xml --write-config series.toml
```

| `--format` | Writes |
| --- | --- |
| `sdmx-ml-3.0` | SDMX-ML 3.0 (default) |
| `sdmx-ml-2.1` | SDMX-ML 2.1 |
| `sdmx-json-2.0` | SDMX-JSON 2.0 |

A config file, with paths relative to the file:

```toml title="series.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "series_DSD.xml"
```

```bash
ddi2sdmx convert --config series.toml
ddi2sdmx convert --config series.toml --format sdmx-ml-2.1   # the command line wins
```

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

result = convert(**load_config("series.toml"))
```

## Waves and series (Module 6)

```bash
ddi2sdmx inspect Survey_series.xml --physical-instance pi-2025
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --dataflow --output-sdmx survey_2025.xml --validate
ddi2sdmx convert --physical Survey_series.xml --physical-instance "enquête 2025" \
    --agency EXAMPLE --dataflow-id DF_SVY_2025 --output-sdmx survey_2025.xml
```

| Option | Does |
| --- | --- |
| `--physical-instance WAVE` | One wave, by its ID or its label. Without it, every wave goes into one DSD, with a warning |
| `--dataflow` | Also write a Dataflow, `DF_` followed by the DSD ID |
| `--dataflow-id ID` | The Dataflow's ID; on the command line, it writes the Dataflow too |

Every wave, from Python:

```python
from ddi2sdmx import convert
from ddi2sdmx.inspection import inspect_file

for wave in inspect_file("Survey_series.xml").waves:
    convert(
        "Survey_series.xml",
        physical_instance=wave.id,
        agency_id="EXAMPLE",
        lang=["en", "fr"],
        dataflow=True,
        output_sdmx=f"{wave.id}_DSD.xml",
        validate=True,
    )
```

## Reuse codelists and concepts (Module 7)

`LFS_DSD.xml`, written above, holds the codelists to reuse:

```bash
ddi2sdmx suggest --config series.toml --reuse-from LFS_DSD.xml
ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)" \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
```

| Option | Config key | Does |
| --- | --- | --- |
| `--reuse-from FILE` | `reuse_from` | An SDMX file whose codelists and concepts can be reused |
| `--reuse LOCAL=URN` | `reuse_codelists` | Refer to that codelist instead of writing one |
| `--reuse-concept ID=URN` | `reuse_concepts` | Refer to that concept instead of writing one |

The same in a config file:

```toml title="reuse.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "reuse_DSD.xml"
reuse_from = ["LFS_DSD.xml"]
reuse_codelists = { CL_SEX = "IE_CSO:CL_SEX(1.0.0)" }
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

```bash
ddi2sdmx convert --config reuse.toml
```

## Mapping rules and keys from data (Module 8)

```toml title="rules.toml"
[[rule]]
when = { name = "sex" }
role = "dimension"

[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

```bash
ddi2sdmx mapping rules.toml --physical LFS.xml       # which rule each variable matches
ddi2sdmx convert --physical LFS.xml --agency IE_CSO --mapping rules.toml \
    --output-sdmx LFS_rules.xml --validate
```

| In `when` | Holds when |
| --- | --- |
| `name` | The variable name matches a pattern, such as `"AGE*"` |
| `label` | The variable label matches a pattern |
| `coded` | The variable has a codelist (`true`) or none (`false`) |
| `representation` | `"Code"`, `"Numeric"`, `"Text"` or `"DateTime"` |

A rule can also set `codelist` and `concept`, to reuse them (Module 7).
The dimensions can come from a data file instead: the smallest set of coded
columns that tells the rows apart.

```csv title="lfs_2020.csv"
Sex,Region,Employment Status,OBS_VALUE
1,01,1,96.4
2,01,1,81.7
1,02,1,382.0
2,02,1,355.9
1,08,1,113.5
2,08,1,98.2
```

```bash
ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_2020.csv --output-sdmx LFS_key.xml --validate
```

The proofs need the `proofs` extra:

<!-- docs-test: needs z3 -->

```bash
ddi2sdmx prove
```

## Provenance (Module 9)

```bash
ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --output-sdmx LFS_DSD.xml --output-prov LFS_prov.ttl
```

A file name ending in `.ttl` gives Turtle; `.jsonld` gives JSON-LD. Where a
codelist came from, in Python:

```python
from rdflib import Graph, Namespace, URIRef

PROV = Namespace("http://www.w3.org/ns/prov#")
DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

graph = Graph()
graph.parse("LFS_prov.ttl")
codelist = URIRef(
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
)
ddi = graph.value(codelist, PROV.wasDerivedFrom)
where = (graph.value(ddi, DDI2SDMX.ddiId), graph.value(ddi, DDI2SDMX.line))
```

Many conversions in one database need the `sparql` extra:

<!-- docs-test: needs pyoxigraph -->

```bash
ddi2sdmx prov load --db prov_db LFS_prov.ttl
ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
ddi2sdmx prov query --db prov_db \
    "ASK { ?source prov:value 'LFS.xml' ; ddi2sdmx:sha256 ?hash }"
```

## Reproducible releases and the store (Module 10)

```bash
ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --canonical --output-sdmx LFS_c14n.xml
```

| Option | Does |
| --- | --- |
| `--prepared TIME` | The time in the header; the same input and time give the same bytes |
| `SOURCE_DATE_EPOCH` | The same, from the environment, in seconds since 1970 |
| `--canonical` | Canonical XML (C14N 2.0), or sorted compact JSON |
| `--artefact-version VERSION` | The version of every artefact; default 1.0.0 |

The content ID ignores the format and the header time:

```python
from ddi2sdmx import convert

root = convert("LFS.xml", agency_id="IE_CSO").content_ids().root
```

Keep each release in a store:

```toml title="lfs_1.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.0"
prepared = 2026-10-27T12:00:00Z
validate = true
output_sdmx = "LFS_1.0.xml"
```

```bash
ddi2sdmx store record --db releases.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01
ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2020-06-30 --output-sdmx lfs_2020.xml
ddi2sdmx store verify --db releases.db
```

`diff` and `lineage` take the full roots that `record` prints:

<!-- docs-test: skip OLD_ROOT, NEW_ROOT and LINEAGE_ROOT stand for the roots that store record prints -->

```bash
ddi2sdmx store diff --db releases.db OLD_ROOT NEW_ROOT
ddi2sdmx store lineage --db releases.db LINEAGE_ROOT --check LFS.xml
```

## Many conversions and registries (Module 11)

```bash
ddi2sdmx batch series.toml reuse.toml lfs_1.0.toml --workers 2 --cache-dir cache
```

| Option | Does |
| --- | --- |
| `--workers N` | How many conversions run at once |
| `--executor MODE` | How they run: `thread`, `process`, or `auto` to let it choose |
| `--cache-dir DIR` | Keep each file read, for the next run |

`batch` carries on after a failed config and exits with 1 if any failed.
The next version, worked out offline:

```python
from ddi2sdmx import convert
from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

published = snapshot(convert("LFS.xml", agency_id="IE_CSO", dimensions=["SEX"]).sdmx_bytes)
upcoming = snapshot(
    convert("LFS.xml", agency_id="IE_CSO", dimensions=["SEX", "REGION"]).sdmx_bytes
)
next_version = bump("1.0.0", level_of(compare(published, upcoming)))
```

| Level | When | 1.0.0 becomes |
| --- | --- | --- |
| major | Something is removed or changes meaning; a dimension is added | 2.0.0 |
| minor | Something is added: a code, a concept, an attribute, an artefact | 1.1.0 |
| patch | Only names or descriptions change | 1.0.1 |

Publishing needs a registry and the `registry` extra. The credentials come
only from `DDI2SDMX_REGISTRY_TOKEN`, or `DDI2SDMX_REGISTRY_USER` and
`DDI2SDMX_REGISTRY_PASSWORD`:

<!-- docs-test: env DDI2SDMX_REGISTRY_USER=publisher -->
<!-- docs-test: env DDI2SDMX_REGISTRY_PASSWORD=example -->

```bash
ddi2sdmx plan --config lfs_1.0.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
ddi2sdmx apply --config lfs_1.0.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --yes
```

Add `--metadata` to publish the reference metadata too; on a .Stat Suite,
`apply --metadata` also needs `--transfer-url` and `--dataspace`.

## Search (Module 13, optional)

```bash
ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --db catalog.db
ddi2sdmx search sexe --db catalog.db --kind variable --limit 3
ddi2sdmx search --db catalog.db --related LFS.xml:variable:V_SEX
```

| Option | Does |
| --- | --- |
| `--file FILE` | Add a DDI file to the index; repeat for each |
| `--db FILE` | Keep the index in this file, and reuse it |
| `--kind KIND` | Only `variable`, `codelist`, `code`, `concept` or `question` |
| `--related KEY` | What the item links to; add `--dot` for a Graphviz graph |
| `--chose KEY`, `--train` | Record the right result, then fit the ranking to the choices |

```python
from ddi2sdmx.search.engine import Catalog

with Catalog("catalog.db") as catalog:
    hits = catalog.search("sexe", limit=4, kinds=["variable", "codelist"])
```

## Files you did not write (Module 14, optional)

```bash
ddi2sdmx convert --physical LFS.xml --sandbox --max-input-mb 50 \
    --output-sdmx LFS_safe.xml
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --validate-input --output-sdmx series_checked.xml
```

| Config key | Option | Does |
| --- | --- | --- |
| `max_input_mb` | `--max-input-mb N` | Refuse a file over N MB |
| `max_objects` | `--max-objects N` | Refuse a file with more than N DDI objects |
| `sandbox` | `--sandbox` | Read the file in a separate process, with no network |
| `sandbox_memory_mb`, `sandbox_cpu_seconds` | `--sandbox-memory-mb N`, `--sandbox-cpu-seconds N` | That process's memory and CPU time |
| `validate_input` | `--validate-input` | Check the file and the questionnaire against the official DDI schema first |

| Exit code | Means |
| --- | --- |
| 0 | Done; warnings may be printed |
| 1 | The input was refused or a check failed: the message says why |
| 2 | The command itself is wrong |

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

try:
    convert("LFS.xml", sandbox=True, limits=InputLimits(max_bytes=50 * 1024 * 1024))
except Ddi2SdmxError as exc:
    reason = exc.message
```

## Signing (Module 15, optional)

Signing needs Sigstore and the network, and an identity from the CI system
or `DDI2SDMX_SIGSTORE_TOKEN`. Each file gets a bundle, `FILE.sigstore.json`:

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```bash
ddi2sdmx sign LFS_1.0.xml
ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
```
