# Mapping rules and proofs

State once, in a rule file, what each kind of variable becomes, and prove that the IDs written fit the SDMX schema.

## Rules instead of lists: `--mapping`

A mapping file states once what kinds of variables become, for every survey
that follows the same conventions:

```toml title="rules.toml"
[[rule]]
when = { name = "FREQ" }               # shell patterns, any case
role = "dimension"
concept = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"   # optional reuse

[[rule]]
when = { label = "province*", coded = true }
role = "dimension"

[[rule]]
when = { representation = "Numeric" }  # Code, Numeric, Text, DateTime, any case
role = "attribute"
```

Each variable takes the first rule it meets (every condition in `when` must
hold); a rule may also reuse a `codelist` (`AGENCY:ID(VERSION)`) for a coded
variable. Once a dimension rule matches a variable, the variables no rule
matches become attributes. When no dimension rule matches any variable, or
the file has none, the default applies (every coded variable a dimension),
and `mapping` and `convert` say so. The file is type-checked before anything
runs, and errors name the rule. `ddi2sdmx mapping` shows what the file makes of
each variable and which rules match nothing:

<!-- docs-test: given survey.xml tests/data/ddi33_instance.xml -->

```console
$ ddi2sdmx mapping rules.toml --physical survey.xml
PROV                 dimension  rule 2
GENHLTH              attribute  no rule
AGE                  attribute  rule 3
Rules that match no variable: 1
```

Here `PROV`, labelled "Province of residence", meets rule 2, so the coded
`GENHLTH`, which no rule matches, becomes an attribute, and rule 1 (`FREQ`)
matches nothing. `ddi2sdmx convert --mapping rules.toml ...` (config key
`mapping`) applies the file. `--dimension`, `--reuse` and `--reuse-concept`
given as well win over it.

## Proofs: `ddi2sdmx prove`

`ddi2sdmx prove` (extra `ddi2sdmx[proofs]`) uses the Z3 solver to prove, for
every possible string and not only for tested ones, that the IDs ddi2sdmx
writes and the IDs and versions its checks accept match the patterns of the
official SDMX-ML 3.0 schema, read from the bundled XSD files. A check that is
too loose or too strict fails with a counterexample. The first run found one:
the version check accepted `1.2.3.4`, which the schema refuses; it now accepts
exactly the schema's versions.
