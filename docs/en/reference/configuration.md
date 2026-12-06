# Configuration file

Every key a TOML config file can hold. `ddi2sdmx inspect FILE --write-config
NAME.toml` writes a starter file; the [Config files](../guide/config.md) guide
shows how to use one.

<!-- docs-test: given my_survey.xml tests/data/household_survey.xml -->

```toml title="my_survey.toml"
#:schema https://raw.githubusercontent.com/pbisson44/ddi2sdmx/main/src/ddi2sdmx/schemas/config.schema.json
physical = "my_survey.xml"     # paths are relative to this file
agency = "CA_STATCAN"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
time_dimension = true
dataflow = true
validate = true
output_sdmx = "my_survey_DSD.xml"
```

Run it with:

```bash
ddi2sdmx convert --config my_survey.toml
```

## Keys

| Key | Type | Same as |
| --- | --- | --- |
| `physical` | path | `--physical` |
| `questionnaire` | path | `--questionnaire` |
| `agency` | string | `--agency` |
| `dsd_id` | string | `--dsd-id` |
| `lang` | string or list | `--lang` |
| `dimensions` | list | `--dimension` (an empty list means automatic) |
| `time_dimension` | true/false | `--time-dimension` |
| `physical_instance` | string | `--physical-instance` |
| `ncube` | string | `--ncube` |
| `dataflow` | true/false | `--dataflow` |
| `dataflow_id` | string | `--dataflow-id` |
| `artefact_version` | string | `--artefact-version` |
| `study_urn` | string | `--study-urn` |
| `output_sdmx` | path | `--output-sdmx` |
| `output_prov` | path | `--output-prov` |
| `output_msd` | path | `--output-msd` |
| `output_metadata` | path | `--output-metadata` |
| `validate` | true/false | `--validate` |
| `prepared` | TOML date-time, e.g. `2026-10-27T12:00:00Z` | `--prepared` |
| `format` | `"sdmx-ml-3.0"`, `"sdmx-ml-2.1"` or `"sdmx-json-2.0"` | `--format` |
| `sandbox` | true/false | `--sandbox` |
| `validate_input` | true/false | `--validate-input` |
| `key_from` | path | `--key-from` |
| `cache_dir` | path | `--cache-dir` |
| `canonical` | true/false | `--canonical` |
| `mapping` | path | `--mapping` |
| `reuse_codelists` | table, e.g. `{ CL_FREQUENCY = "SDMX:CL_FREQ(1.0)" }` | `--reuse` |
| `reuse_concepts` | table, e.g. `{ FREQ = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ" }` | `--reuse-concept` |
| `reuse_from` | list of paths | `--reuse-from` |
| `max_input_mb` | whole number (default 2048) | `--max-input-mb` |
| `max_objects` | whole number (default 10,000,000) | `--max-objects` |
| `sandbox_memory_mb` | whole number (default 4096) | `--sandbox-memory-mb` |
| `sandbox_cpu_seconds` | whole number (default 600) | `--sandbox-cpu-seconds` |

Paths are relative to the config file. Unknown keys and wrong types are errors.
A flag given on the command line overrides the config.

## Schema

The package ships `ddi2sdmx/schemas/config.schema.json`, a JSON Schema for this
file. Editors that understand the `#:schema` line (VS Code with *Even Better
TOML*, or any Taplo-based tool) flag unknown keys and wrong types as you type.
