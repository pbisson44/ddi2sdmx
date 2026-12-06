# Publish to a registry

Prepare a structure for the Fusion Metadata Registry or the .Stat Suite, see what would change, and publish it.

Registries such as the .Stat Suite or the Fusion Metadata Registry expect:

- **A Dataflow:** add `--dataflow`.
- **Your agency ID:** set `--agency`.
- **A version you control:** set `--artefact-version 1.1.0` when you republish
  a changed structure.
- **Usually a time dimension:** add `--time-dimension` for `TIME_PERIOD`.

Always pass `--validate`: it checks the official schema of the output format,
duplicate IDs, and that every concept, codelist and Dataflow reference resolves.

## Publish with `plan` and `apply`

`ddi2sdmx` can talk to a Fusion Metadata Registry (`fmr`) or a .Stat Suite
(`dotstat`, its NSI web service) directly, from a config file:

<!-- docs-test: given health_survey.xml tests/data/ddi33_instance.xml -->

```toml title="health.toml"
physical = "health_survey.xml"
agency = "CA_STATCAN"
lang = ["en", "fr"]
dimensions = ["PROV", "GENHLTH"]
dataflow = true
validate = true
output_sdmx = "health_DSD.xml"
```

<!-- docs-test: env DDI2SDMX_REGISTRY_USER=publisher -->
<!-- docs-test: env DDI2SDMX_REGISTRY_PASSWORD=example -->

```bash
ddi2sdmx plan  --config health.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
ddi2sdmx apply --config health.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --yes
```

- **`plan`** converts, reads the registry's latest version of the same DSD with
  the codelists and concepts it uses and the Dataflows that use it, and lists every difference with its SDMX
  semantic-versioning level: **major** (something removed, a role,
  representation or position changed, a component pointing at another concept,
  a dimension or time dimension added), **minor** (something
  added), **patch** (names and descriptions only). It proposes the next version
  (`1.2.0` + minor change gives `1.3.0`). It sends nothing. `--json` prints the
  same as JSON.
- **`apply`** converts again with that version, in the format the registry
  accepts (SDMX-ML 3.0 for FMR, 2.1 for .Stat), validates it, runs the checks
  below, and shows what it would send. Only with `--yes` does it send it, and
  write it to the config's `output_sdmx`; without `--yes` it writes nothing.
  Nothing is sent when the registry already has the same content.
- **The checks run with or without `--yes`**, so a run that ends in
  `Nothing sent` will not stop on them once you add `--yes`: there must be
  credentials, the agency must exist, and nothing published is overwritten.
- **Nothing published is overwritten.** Before sending, `apply` asks the
  registry for each artefact at the version it is about to publish. If one is
  already there with other content (left by a manual upload, say), it stops and
  names it; remove or rename it in the registry, then run `apply` again.
- **On FMR**, the import action is chosen for you (`--action auto`): `Append`
  for a DSD the registry does not have yet, `Replace` for a new version of one
  it has. FMR refuses `Append` for any new version of an artefact it holds;
  `Replace` adds the new version and keeps the earlier ones. `--action Append`,
  `Merge` or `Replace` forces one.
- **The agency must exist in FMR.** If it does not, `apply` stops and says so.
  With `--create-agency` it first adds the agency to FMR's agency scheme
  (`SDMX:AGENCIES`, action `Merge`, which keeps the other agencies), and says
  so: `Added agency IE_CSO to the registry's agency scheme (SDMX:AGENCIES).`
  Without `--yes` it says `It would first add agency IE_CSO …` instead.
- **A wrong `--registry` is caught when it answers with a web page.** A 404
  from the registry means "not published yet", but a 404 that is a web page
  means the URL is not an SDMX REST base: `plan` and `apply` stop with
  `... answered 404 with a web page, not an SDMX answer: check --registry`.
  For FMR the base ends in `/sdmxapi/rest`.

Credentials come only from the environment: `DDI2SDMX_REGISTRY_TOKEN` (a bearer
token; .Stat Suite needs one from its Keycloak), or `DDI2SDMX_REGISTRY_USER` and
`DDI2SDMX_REGISTRY_PASSWORD` (FMR). Install the extra first:
`pip install 'ddi2sdmx[registry]'`.

## Publish the reference metadata too

With `--metadata`, `plan` and `apply` also publish the conversion's
[reference metadata](reference-metadata.md): the metadata structure
`DDI_C_MSD` and its concepts, then the report of the study. Each registry
takes them in its own form, so `ddi2sdmx` writes them for it:

| | Fusion Metadata Registry | .Stat Suite |
| --- | --- | --- |
| Metadata structure | SDMX-ML 3.0, with the metadataflow `MDF_<ID>` | SDMX-ML 2.1, with a metadata target on the Dataflow's key |
| How it finds the structure | The metadataflow | A `METADATA` annotation on the DSD, whose title is the structure's URN |
| Report | SDMX-JSON 2.0, to `/ws/secure/sdmx/v2/metadata` | SDMX-CSV, one row for the whole Dataflow, action `R`, to the Transfer service |
| Needs | The DSD's agency | A Dataflow (`dataflow = true`), the Transfer service, a token |

`plan --metadata` adds what would be sent. For the travel survey from
[Write reference metadata](reference-metadata.md):

<!-- docs-test: given travel.xml tests/data/ddi_codebook25_study.xml -->

```toml title="travel.toml"
physical = "travel.xml"
agency = "IE_CSO"
lang = ["en", "fr"]
dataflow = true
```

```console
$ ddi2sdmx plan --config travel.toml --registry-type fmr --metadata \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Warning: The metadata structure has no attribute for 2 kinds of study text, left out of the metadata report: stdyDscr/citation/prodStmt/software, stdyDscr/method/notes.
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:TRAVEL (not in the registry yet)
Changes  : new DSD; publish as 1.0.0.
Concepts : IE_CSO:CS_DDI_C_MSD(1.0.0) - not in the registry yet; will be added
MSD      : IE_CSO:DDI_C_MSD(1.0.0) - not in the registry yet; will be added
Flow     : IE_CSO:MDF_DF_TRAVEL(1.0.0) - not in the registry yet; will be added
Report   : IE_CSO:MDS_DF_TRAVEL(1.0.0), 51 values from codeBook, for Dataflow IE_CSO:DF_TRAVEL(1.0.0)
Unmapped : 2 kinds of DDI text (see the warning)
```

`--json` adds the same under `metadata`. Without `--metadata`, the plan and
its JSON are what they were.

`apply --metadata` sends a sequence of requests and stops at the first the
registry refuses, naming it: `The registry did not accept the report (HTTP 400).`
Without `--yes` it lists them, with their size and address, and sends
nothing:

<!-- docs-test: env DDI2SDMX_REGISTRY_TOKEN=example -->

```console
$ ddi2sdmx apply --config travel.toml --registry-type dotstat --metadata \
    --registry https://nsi.example.org/rest \
    --transfer-url https://transfer.example.org --dataspace design
...
DSD link : the new DSD version names DDI_C_MSD (METADATA annotation)
Report   : IE_CSO:MDS_DF_TRAVEL(1.0.0), 51 values from codeBook, for Dataflow IE_CSO:DF_TRAVEL(1.0.0), as SDMX-CSV (action R)
Unmapped : 2 kinds of DDI text (see the warning)
Joined   : CITATION.AUTH_ENTY, STDY_INFO.KEYWORD, STDY_INFO.TIME_PRD (the .Stat Suite holds one value per attribute)

Nothing sent. Run again with --yes to send, in order:
  1. metadata structures: 60971 bytes to https://nsi.example.org/rest/structure
  2. structures: 4891 bytes to https://nsi.example.org/rest/structure
  3. initialisation: https://transfer.example.org/3/init/dataflow
  4. report: 2799 bytes to https://transfer.example.org/3/import/sdmxFile
```

- **On FMR**, the order is: the DSD and what it uses (when it changed, as
  without `--metadata`), then `CS_DDI_C_MSD`, `DDI_C_MSD` and the
  metadataflow with the action `Append`, then the report. `--metadata-url`
  gives the report's address when the registry URL has no `/ws/` in it.
- **On the .Stat Suite**, it is the order its Data Lifecycle Manager uses:
  the metadata structure, then the DSD with its `METADATA` annotation, then
  the Dataflow's initialisation, then the report. When the registry already
  has the DSD at that version without the annotation, the DSD alone is sent
  again with it. The report goes through the Transfer service:
  `--transfer-url` is its base URL (without `/3`), `--dataspace` its name
  for this NSI's data space, and the token in `DDI2SDMX_REGISTRY_TOKEN`
  signs in to both. The Transfer service imports in the background: `apply`
  prints the request number, and `--wait 120` follows it for up to two
  minutes and prints how it ended.
- **`DDI_C_MSD` 1.0.0 is sent once.** The structure and its concepts are
  named in English and French whatever `--lang`, so every run writes the
  same version 1.0.0. When the registry has an identical copy, it is not
  sent again (`same in the registry; not sent`). The report and the
  metadataflow are sent at the DSD's version.
- **One value per attribute on the .Stat Suite.** An attribute that occurs
  more than once, such as two authors, gets its texts joined, each language
  apart, with a semicolon and a space: `Ann Lee; Bo Chan`. The plan names it
  on a `Joined` line.
- **The report replaces the last one.** FMR replaces the metadata set of the
  same ID and version; on the .Stat Suite the action `R` replaces every
  value of the Dataflow.
- **`output_sdmx` is the DSD as converted.** On the .Stat Suite the DSD sent
  also carries the `METADATA` annotation; the file, like its provenance,
  does not.

`apply --metadata` stops before sending anything in these cases:

| Case | What `apply` prints |
| --- | --- |
| The registry has a different `DDI_C_MSD` or `CS_DDI_C_MSD` at 1.0.0 | `The registry already has different content at these versions, …: MetadataStructure IE_CSO:DDI_C_MSD(1.0.0). ddi2sdmx never changes DDI_C_MSD or its concepts at version 1.0.0, so the registry's copy was changed by hand. …` |
| On the .Stat Suite, the DSD names another metadata structure | `The registry's DSD IE_CSO:TRAVEL(1.0.0) names another metadata structure, urn:…. Remove that METADATA annotation in the .Stat Data Lifecycle Manager, then run apply again.` |
| On the .Stat Suite, no Dataflow | `The .Stat Suite attaches reference metadata to a Dataflow: convert with --dataflow (dataflow = true).` |
| On the .Stat Suite, no `--transfer-url`, `--dataspace` or token | `… pass --transfer-url …`, `Pass --dataspace …`, `The .Stat Transfer service needs a Bearer token: set DDI2SDMX_REGISTRY_TOKEN.` |
| On FMR, a registry URL without `/ws/` | `Cannot tell where this FMR takes metadata reports: pass --metadata-url …` |
| On the .Stat Suite, another initialisation of the Dataflow is running | `Another initialisation of IE_CSO:DF_TRAVEL(1.0.0) is running in design: run apply again in a minute.` |

`--metadata-url` is for FMR, and `--transfer-url`, `--dataspace` and `--wait`
for the .Stat Suite; each goes with `--metadata`, and is refused otherwise.

!!! warning "Not yet tried on a live registry"
    FMR's metadata endpoint (`POST /ws/secure/sdmx/v2/metadata`, FMR 11.6 and
    later) and the Transfer service's answers are written from their
    documentation, and tested against stand-ins. Whether the .Stat Suite's
    NSI takes the DSD sent again at the same version with only the
    annotation added, as the Data Lifecycle Manager does, is not checked
    either. Two opt-in tests publish to a real FMR and a real .Stat Suite:
    see the [developer guide](../about/contributing.md).

## A registry still on SDMX 2.1, or a JSON API?

Choose the format with
`--format sdmx-ml-2.1` or `--format sdmx-json-2.0` (config key `format`). The
content is the same as the default SDMX-ML 3.0; `--validate` checks the 2.1 XSD
or the SDMX-JSON 2.0 JSON Schema.
