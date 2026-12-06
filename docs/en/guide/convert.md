# Convert a study

Pick the dimensions, the languages, and the wave of a series file or the aggregate table of a DDI-Codebook file. Every command also works from Python; the equivalent call follows each one.

## A single study

<!-- docs-test: given health_survey.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx inspect health_survey.xml
ddi2sdmx convert --physical health_survey.xml \
    --dimension PROV --dimension GENHLTH \
    --agency CA_STATCAN --output-sdmx health_DSD.xml --validate
```

```python
from ddi2sdmx import convert

convert("health_survey.xml", agency_id="CA_STATCAN",
        dimensions=["PROV", "GENHLTH"],
        output_sdmx="health_DSD.xml", validate=True)
```

`--dimension` takes the DDI-L variable name or the SDMX ID that `inspect` shows,
in any case. Every variable you do not name becomes an attribute; coded
attributes keep their codelist.

If you name no dimensions, every coded variable becomes one, and `ddi2sdmx` warns
when that gives more than 15.

---

## A bilingual DSD

```bash
ddi2sdmx convert --physical health_survey.xml --lang en --lang fr \
    --dimension PROV --dimension GENHLTH \
    --agency CA_STATCAN --output-sdmx health_DSD.xml --validate
```

```python
convert("health_survey.xml", agency_id="CA_STATCAN", lang=["en", "fr"],
        dimensions=["PROV", "GENHLTH"],
        output_sdmx="health_DSD.xml", validate=True)
```

- Every Name and Description is written once per language that the DDI-L file
  has text for, in the order you give.
- `en` matches `en-CA`, `en-IE` and so on.
- An item with no French text gets no French name. Its English name stays tagged
  `en`; it is never relabelled as French.
- IDs do not depend on the language: the same file always gives the same IDs.

Labels are read from `r:Label`, `r:Description`, `r:Title` and question text
(`QuestionText` with `xml:lang` or `audienceLanguage`).

---

## One wave of a series file

A series (Group) file can hold one PhysicalInstance per wave or quarter.

<!-- docs-test: given lfs_series.xml demo/Ireland_LFS_Series.xml -->

```bash
ddi2sdmx inspect lfs_series.xml            # lists every wave with its ID
ddi2sdmx convert --physical lfs_series.xml \
    --physical-instance "Q3 2022 LFS" --dimension Sex --dimension D_ILOSTAT \
    --dataflow --validate --output-sdmx lfs_2022q3.xml
```

```python
convert("lfs_series.xml", physical_instance="Q3 2022 LFS",
        dimensions=["Sex", "D_ILOSTAT"], dataflow=True)
```

- The wave can be given by its DDI-L ID, which must match exactly, or by its
  title in any language, ignoring case.
- Only the variables listed by that wave's DataRelationships are used.
- The DSD takes the wave's title as its name and, unless you set `--dsd-id`, as
  its ID (`Q3_2022_LFS`). The ID comes from the wave's first title in the file,
  whatever `--lang` says, so it is the same in every language.

For the two-wave `Survey_series.xml` of the [course](../curriculum/index.md):

```mermaid
--8<-- "docs/figures/en/series-waves.mmd"
```

Without `--physical-instance`, all waves go into one DSD and a warning says so.
That DSD has no single wave to be named after, so its name is its ID
(`SURVEY SERIES`).
To convert every wave, read the file once with
`ddi2sdmx.parser.document.parse_document` and loop over
`doc.physical_instances`. `demo/demo_lfs_quarterly.py` does exactly this.

---

## One aggregate table (nCube)

A DDI-Codebook file can describe aggregate tables in `dataDscr/nCube`: the
variables that cross the table (`dmns`) and the variable its cells hold
(`measure`). This is the case of table 5 of the
[UNECE report](../concepts/unece-report.md). `--ncube` makes the DSD of one
table:

<!-- docs-test: given population.xml tests/data/ddi_codebook25_ncube.xml -->

```bash
ddi2sdmx inspect population.xml            # lists the tables under "Aggregate tables"
ddi2sdmx convert --physical population.xml --ncube NC_POP \
    --lang en --lang fr --output-sdmx pop_DSD.xml --validate
```

```python
convert("population.xml", ncube="NC_POP", lang=["en", "fr"], validate=True)
```

- The table can be given by its `@ID`, which must match exactly, or by its
  `@name` or its title (`labl`) in any language, ignoring case.
- Its `dmns` become the dimensions, in `@rank` order; a `dmns` without a
  rank comes after the ranked ones. A temporal variable (`@temporal="Y"`)
  becomes `TIME_PERIOD`.
- `OBS_VALUE` takes its name and description from the `measure` variable.
- The measure's unit (`@measUnit`) becomes the `UNIT_MEASURE` attribute,
  its aggregation method (`@aggrMeth`) the `AGGR_METH` attribute and its
  scale (`@scale`) the `UNIT_MULT` attribute. Each holds the one value the
  table gives. `UNIT_MEASURE` and `UNIT_MULT` reuse the SDMX cross-domain
  concepts, and `UNIT_MULT` uses SDMX's own `CL_UNIT_MULT` codes, so the
  scale must be a power of ten (`1000`, `thousands`); any other scale is
  left out, with a warning.
- The DSD takes the table's `@name` as its ID, unless you set `--dsd-id`,
  and its title as its name.

A table gives its own dimensions, so `--ncube` cannot be combined with
`--dimension`, `--key-from` or `--physical-instance`. A
[mapping file](mapping-rules.md) still chooses what to reuse; its dimension
rules are left out, with a warning. Only the first `measure` of a table is
used; a warning names the others.

Without `--ncube`, a file with tables converts variable by variable, as
before, and a warning names the tables. `inspect --ncube NC_POP` shows the
components the table gives, and `inspect --write-config` lists the tables as
commented `ncube` lines.

DDI-Codebook 2.6 files are read like 2.5 ones. No 2.6 schema is bundled
yet, so `--validate-input` refuses a 2.6 file instead of checking it against
the 2.5 schema.
