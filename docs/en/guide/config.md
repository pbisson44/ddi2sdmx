# Config files

Save a conversion's settings in a TOML file, so it runs the same way every time. Every key is listed in the [configuration reference](../reference/configuration.md).

<!-- docs-test: given health_survey.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx inspect health_survey.xml --write-config health.toml
# edit health.toml: pick dimensions, languages, the wave...
ddi2sdmx convert --config health.toml
```

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

convert(**load_config("health.toml"))
```

Paths are relative to the config file. Unknown keys and wrong types are
errors. A flag given on the command line overrides the config.

## Reproducible

The same input and settings give the same output, byte for
byte. The message ID is a fingerprint of the structures, and the header time is
`prepared` (or `--prepared`), else the `SOURCE_DATE_EPOCH` environment variable,
else the current time. Set one of them when the output is committed or compared.
The `prepared` key takes a TOML date-time, e.g. `prepared = 2026-10-27T12:00:00Z`.

## Checked as you type

The package ships `ddi2sdmx/schemas/config.schema.json`,
a JSON Schema for this file. A config written by `inspect --write-config` starts
with a `#:schema` line pointing at it, so editors that understand it (VS Code
with *Even Better TOML*, or any Taplo-based tool) flag unknown keys and wrong
types before you run anything.

## Dimensions from the data

Give the data the DDI file describes, as a CSV
whose columns are named like the variables (ignoring case, accents and
spacing, as `--dimension` does), and the smallest set of coded
variables that identifies every row becomes the dimensions:
`--key-from data.csv` (key `key_from`). The search is exact: it finds every
minimal key of up to four columns, level by level, and the summary prints the
one used (`Key from data  : SEX, REGION`). Dimensions you give yourself win
(`--dimension`, `dimensions` or a mapping rule), and a warning then says
`--key-from` is not used.
