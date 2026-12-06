# Command line

Every `ddi2sdmx` command and option. Run `ddi2sdmx COMMAND --help` for the same text in the terminal.

ddi2sdmx — Convert DDI-L metadata to SDMX.

Run 'ddi2sdmx demo' to try the package with a built-in example.
Run 'ddi2sdmx convert --help' for full conversion options.

**Commands:** [`apply`](#ddi2sdmx-apply), [`batch`](#ddi2sdmx-batch), [`convert`](#ddi2sdmx-convert), [`demo`](#ddi2sdmx-demo), [`inspect`](#ddi2sdmx-inspect), [`mapping`](#ddi2sdmx-mapping), [`plan`](#ddi2sdmx-plan), [`prov`](#ddi2sdmx-prov), [`prove`](#ddi2sdmx-prove), [`search`](#ddi2sdmx-search), [`sign`](#ddi2sdmx-sign), [`store`](#ddi2sdmx-store), [`suggest`](#ddi2sdmx-suggest), [`verify-signature`](#ddi2sdmx-verify-signature)

## `ddi2sdmx apply`

Publish a conversion to a registry with the proposed version.

Credentials come from the environment: DDI2SDMX_REGISTRY_TOKEN, or
DDI2SDMX_REGISTRY_USER and DDI2SDMX_REGISTRY_PASSWORD (FMR only).
With --metadata, the reference metadata is published too: on FMR
after the DSD; on the .Stat Suite through its Transfer service, which
needs the token.

```text
ddi2sdmx apply [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--config` | text |  | TOML config of the conversion (see 'convert --config'). |
| `--registry` | text |  | SDMX REST base URL of the registry, e.g. `https://host/ws/public/sdmxapi/rest` (FMR) or `https://host/rest` (.Stat Suite). |
| `--registry-type` | `fmr` \| `dotstat` |  | fmr: Fusion Metadata Registry; dotstat: .Stat Suite. |
| `--submit-url` | text |  | Where to send structures, if not the registry's usual address. |
| `--action` | `auto` \| `Append` \| `Merge` \| `Replace` | `auto` | FMR import action. auto: Append for a new structure, Replace for a new version (earlier versions are kept). Content already published at the same version is never overwritten. |
| `--create-agency` | flag |  | FMR: add a missing agency to the registry's agency scheme. |
| `--yes` | flag |  | Really send. Without it, apply only shows what it would send. |
| `--metadata` | flag |  | Also publish the study documentation as reference metadata: the metadata structure DDI_C_MSD, then the report. |
| `--metadata-url` | text |  | FMR, with --metadata: where to send the report, if not `https://host/ws/secure/sdmx/v2/metadata.` |
| `--transfer-url` | text |  | .Stat Suite, with --metadata: base URL of the Transfer service, without its API version. |
| `--dataspace` | text |  | .Stat Suite, with --metadata: the Transfer service's name for the data space of this NSI, e.g. design. |
| `--wait` | float range | `0.0` | .Stat Suite, with --metadata: follow the report's import for up to this long. 0 (default): stop once it is registered. |

## `ddi2sdmx batch`

Run many conversions at once, one per config file.

Results are printed in the order given; one failing config does not
stop the others, but makes the exit code 1.

```text
ddi2sdmx batch [OPTIONS] CONFIGS...
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--workers` | integer range |  | How many conversions run at once; by default, one per CPU. |
| `--cache-dir` | directory |  | Reuse documents already read (see convert --cache-dir). |
| `--executor` | `auto` \| `thread` \| `process` | `auto` | auto: threads on a free-threaded Python, processes otherwise. |

## `ddi2sdmx convert`

Convert a DDI-L file to an SDMX Data Structure Definition.

Give the file with --physical, or put every setting in a TOML file
and pass --config. Stats are printed to stderr so they do not
pollute piped SDMX output.

```text
ddi2sdmx convert [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--config` | text |  | Read settings from a TOML config file (see 'ddi2sdmx inspect --write-config'). Flags given on the command line win. |
| `--physical` | text |  | Path to the DDI-L XML file. Required unless --config sets it. |
| `--questionnaire` | text |  | Optional DDI-L questionnaire file with question text. |
| `--agency` | text | `AGENCY` | Short code for the organisation that owns the data. Example: IE_CSO. Defaults to the agency the DDI file names, else AGENCY. |
| `--dsd-id` | text |  | ID for the output DSD. Defaults to the chosen wave's first title in the file, whatever --lang is, else the input file name in capitals, without its extension. |
| `--output-sdmx` | text |  | Write SDMX XML to this file. If omitted, write to stdout. |
| `--output-prov` | text |  | Write PROV-O provenance here: Turtle, or JSON-LD for a .jsonld or .json name. If omitted, skip provenance. |
| `--output-msd` | text |  | Write the metadata structure of the study documentation here (SDMX-ML 3.0), from DDI-Codebook or a DDI-L study. |
| `--output-metadata` | text |  | Write the study documentation here as an SDMX metadata report (SDMX-ML 3.0), from DDI-Codebook or a DDI-L study. |
| `--lang` | text … | `('en',)` | Language for labels, e.g. en or fr. Repeat for a bilingual DSD (--lang en --lang fr); the first is the primary language. |
| `--study-urn` | text |  | Optional persistent identifier for the source study. |
| `--validate` | flag |  | Check the output against the official SDMX-ML 3.0 schema and SDMX ID and reference rules (and with sdmx1, if installed). |
| `--dimension` | text … |  | DDI-L variable to use as a dimension. Repeat for several. Default: every coded variable. |
| `--time-dimension` | flag |  | Add a TIME_PERIOD time dimension. |
| `--physical-instance` | text |  | Build the DSD for one wave of a series file, by ID or label. List them with 'ddi2sdmx inspect'. |
| `--ncube` | text |  | Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, name or label: its dimensions in rank order, OBS_VALUE named after its measure, and the measure's unit, method and scale as attributes. List them with 'ddi2sdmx inspect'. |
| `--dataflow` | flag |  | Also write a Dataflow pointing at the DSD. |
| `--dataflow-id` | text |  | ID of the Dataflow. Default: DF_ followed by the DSD ID. |
| `--artefact-version` | text | `1.0.0` | Version of every SDMX artefact written. |
| `--prepared` | text |  | Time to write in the header, e.g. 2026-10-27T12:00:00Z. Default: SOURCE_DATE_EPOCH if set, else now. The same input and time give identical output. |
| `--format` | `sdmx-ml-3.0` \| `sdmx-ml-2.1` \| `sdmx-json-2.0` | `sdmx-ml-3.0` | Output format. --validate checks against its official schema. |
| `--sandbox` | flag |  | Parse the input in a separate process capped in memory and CPU time. Use for files from untrusted sources (Linux, macOS). |
| `--reuse` | text … |  | Refer to an existing codelist instead of writing a local one, e.g. CL_FREQ=SDMX:CL_FREQ(1.0). Repeat for several; see 'ddi2sdmx suggest'. |
| `--reuse-concept` | text … |  | Refer to an existing concept, e.g. FREQ=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ. |
| `--reuse-from` | file … |  | SDMX-ML file with more codelists and concepts to reuse (the SDMX COG set is built in). |
| `--cache-dir` | directory |  | Keep documents read here and reuse them while the input is unchanged. |
| `--mapping` | file |  | Mapping file: rules choosing the dimensions and what to reuse. |
| `--canonical` | flag |  | Write the output in canonical form (C14N 2.0, or sorted compact JSON). |
| `--key-from` | file |  | Data file whose smallest key of coded variables becomes the dimensions. Not used, with a warning, when the dimensions are given. |
| `--validate-input` | flag |  | Check the input and the questionnaire against the official DDI schema of their version first. |
| `--max-input-mb` | integer range |  | Refuse input files larger than this. Default 2048. |
| `--max-objects` | integer range |  | Stop reading a file past this many DDI objects. Default 10000000. |
| `--sandbox-memory-mb` | integer range |  | Memory cap of the --sandbox parser. Default 4096. |
| `--sandbox-cpu-seconds` | integer range |  | CPU-time cap of the --sandbox parser. Default 600. |

## `ddi2sdmx demo`

Run the bundled Labour Force Survey example.

Writes LFS_DSD.xml and LFS_provenance.ttl to the current
directory. No flags needed. This command works immediately
after 'pip install ddi2sdmx'.

```text
ddi2sdmx demo [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--with-inputs` | flag |  | Also write the example DDI files (LFS.xml, Ireland_LabourSurvey.xml, Survey_series.xml), to convert them yourself. |

## `ddi2sdmx inspect`

Show the waves, tables and SDMX components a DDI file would give.

Use it to choose --dimension and --physical-instance, or --ncube,
before converting.

```text
ddi2sdmx inspect [OPTIONS] FILE
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--lang` | text |  | Language for labels. Default: the first found. |
| `--physical-instance` | text |  | Only look at this wave of a series file. |
| `--ncube` | text |  | Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, name or label: its dimensions in rank order, OBS_VALUE named after its measure, and the measure's unit, method and scale as attributes. List them with 'ddi2sdmx inspect'. |
| `--json` | flag |  | Print JSON instead of tables. |
| `--write-config` | text |  | Write a starter TOML config listing the waves, aggregate tables and dimension candidates, for 'ddi2sdmx convert --config'. |
| `--sandbox` | flag |  | Read the file in a separate process capped in memory and CPU time, as convert --sandbox does (Linux, macOS). |
| `--max-input-mb` | integer range |  | Refuse input files larger than this. Default 2048. |
| `--max-objects` | integer range |  | Stop reading a file past this many DDI objects. Default 10000000. |
| `--sandbox-memory-mb` | integer range |  | Memory cap of the --sandbox parser. Default 4096. |
| `--sandbox-cpu-seconds` | integer range |  | CPU-time cap of the --sandbox parser. Default 600. |

## `ddi2sdmx mapping`

Check a mapping file and show what it makes of each variable.

```text
ddi2sdmx mapping [OPTIONS] MAPPING_FILE
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--physical` | file |  | The DDI file to try the rules on. |
| `--physical-instance` | text |  | Only this wave (PhysicalInstance), by ID or label. |
| `--ncube` | text |  | Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, name or label: its dimensions in rank order, OBS_VALUE named after its measure, and the measure's unit, method and scale as attributes. List them with 'ddi2sdmx inspect'. |

## `ddi2sdmx plan`

Show what publishing to a registry would change.

Converts as 'convert --config' would, reads the registry's latest
version of the same DSD, lists the differences and proposes the next
version (major, minor or patch, by SDMX semantic versioning). With
--metadata, also says what publishing the reference metadata would
send. Sends nothing.

```text
ddi2sdmx plan [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--config` | text |  | TOML config of the conversion (see 'convert --config'). |
| `--registry` | text |  | SDMX REST base URL of the registry, e.g. `https://host/ws/public/sdmxapi/rest` (FMR) or `https://host/rest` (.Stat Suite). |
| `--registry-type` | `fmr` \| `dotstat` |  | fmr: Fusion Metadata Registry; dotstat: .Stat Suite. |
| `--json` | flag |  | Print JSON instead of text. |
| `--metadata` | flag |  | Also publish the study documentation as reference metadata: the metadata structure DDI_C_MSD, then the report. |

## `ddi2sdmx prov`

Query the provenance of many conversions with SPARQL.

```text
ddi2sdmx prov [OPTIONS] COMMAND [ARGS]...
```

### `ddi2sdmx prov load`

Add provenance files (Turtle or JSON-LD) to the database.

```text
ddi2sdmx prov load [OPTIONS] FILES...
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | directory |  | The database folder. |

### `ddi2sdmx prov query`

Run a SPARQL SELECT or ASK query over every provenance graph.

The prefixes prov: and ddi2sdmx: are predefined.

```text
ddi2sdmx prov query [OPTIONS] SPARQL
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | directory |  | The database folder. |
| `--json` | flag |  | Print the results as JSON. |

### `ddi2sdmx prov trace`

What an SDMX item (by URN) came from: DDI item, file, line, bytes.

The DSD and the concept scheme come from the input file as a whole;
a Dataflow comes from its DSD.

```text
ddi2sdmx prov trace [OPTIONS] URN
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | directory |  | The database folder. |

## `ddi2sdmx prove`

Prove with Z3 that the IDs and versions written fit the SDMX schema.

```text
ddi2sdmx prove [OPTIONS]
```

## `ddi2sdmx search`

Search DDI metadata: variables, codes, concepts, questions.

Matches English and French, with or without accents, and forgives
typos. Index files with --file (kept with --db). Results show a KEY
for --related and --chose.

```text
ddi2sdmx search [OPTIONS] [QUERY]...
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--file` | file … |  | DDI file to index (repeat). |
| `--db` | file |  | Index file to keep and reuse; in memory without it. |
| `--kind` | `variable` \| `codelist` \| `code` \| `concept` \| `question` … |  | Only results of this kind (repeat). |
| `--limit` | integer range | `10` | How many results to show. |
| `--vectors` | flag |  | Also rank by character n-gram vectors (index and query). |
| `--json` | flag |  | Print the results as JSON: key, kind, name, label, score. |
| `--related` | text |  | Show what KEY links to, and what links to it. |
| `--dot` | flag |  | With --related: a Graphviz graph. |
| `--chose` | text |  | Record that KEY was the right result for QUERY. |
| `--train` | flag |  | Fit the ranking to the recorded choices. |

## `ddi2sdmx sign`

Sign files with Sigstore; write FILE.sigstore.json next to each.

The identity comes from DDI2SDMX_SIGSTORE_TOKEN or the CI environment
(GitHub Actions with id-token: write).

```text
ddi2sdmx sign [OPTIONS] FILES...
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--staging` | flag |  | Use Sigstore's staging instance, for tests. |

## `ddi2sdmx store`

Keep published structures: content-addressed, bitemporal.

```text
ddi2sdmx store [OPTIONS] COMMAND [ARGS]...
```

### `ddi2sdmx store as-of`

The release valid at a time, as known at another (now by default).

```text
ddi2sdmx store as-of [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--subject` | text |  |  |
| `--valid-at` | text |  |  |
| `--known-at` | text |  |  |
| `--output-sdmx` | file |  | Write that release as SDMX-ML 3.0. |
| `--prepared` | text |  | Time to write in the header of --output-sdmx. Default: SOURCE_DATE_EPOCH if set, else now. |

### `ddi2sdmx store diff`

Artefacts added, removed and changed between two releases.

```text
ddi2sdmx store diff [OPTIONS] OLD NEW
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |

### `ddi2sdmx store history`

Every fact recorded about a subject.

```text
ddi2sdmx store history [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--subject` | text |  |  |

### `ddi2sdmx store lineage`

Show the Merkle lineage of an output; check input files against it.

```text
ddi2sdmx store lineage [OPTIONS] ROOT
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--check` | file … |  | An input file to compare with the one recorded (repeatable). |

### `ddi2sdmx store record`

Convert with the config and record the release as valid from a time.

```text
ddi2sdmx store record [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--config` | path |  |  |
| `--subject` | text |  | e.g. CA_STATCAN:LFS |
| `--valid-from` | text |  |  |
| `--valid-to` | text |  |  |
| `--recorded-at` | text |  | When the fact is recorded; now by default. Use it to replay a history. For a subject, recording times must go forward. |

### `ddi2sdmx store verify`

Re-hash every object; fail if any changed.

```text
ddi2sdmx store verify [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |

## `ddi2sdmx suggest`

Propose existing codelists and concepts to reuse.

Converts with the config (writing nothing), compares the result with
the SDMX COG set and any --reuse-from files, and prints the
proposals with their evidence, then the lines to paste into the
config file.

```text
ddi2sdmx suggest [OPTIONS]
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--config` | file |  | Conversion settings (TOML). |
| `--reuse-from` | file … |  | More SDMX-ML references (the SDMX COG set is built in). |
| `--ai` | flag |  | Also ask Claude (sends names, labels and codes, never data, to the Anthropic API; needs ANTHROPIC_API_KEY and ddi2sdmx[ai]). |

## `ddi2sdmx verify-signature`

Check that a file was signed by the expected identity.

```text
ddi2sdmx verify-signature [OPTIONS] FILE
```

Options:

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--identity` | text |  | The identity expected to have signed (an email or a workflow URL). |
| `--issuer` | text |  | The signer's sign-in service, e.g. `https://token.actions.githubusercontent.com` |
| `--bundle` | file |  | The Sigstore bundle; by default FILE.sigstore.json. |
| `--staging` | flag |  | Use Sigstore's staging instance, for tests. |

---

*This page is generated from the code by `scripts/gen_cli_docs.py`.*
