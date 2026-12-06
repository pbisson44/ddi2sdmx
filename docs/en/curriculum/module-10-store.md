---
description: >-
  Module 10 of the ddi2sdmx course: make a conversion give the same bytes
  every time, name structures by their content, and keep every release in a
  store you can query, compare and check.
---

# Module 10: Reproducible releases and the store

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Make a conversion reproducible: fix the header time with
      `--prepared` or `SOURCE_DATE_EPOCH`, and check that two runs give
      identical bytes.
    - **O2.** Write canonical output with `--canonical`, and name a structure
      and each of its artefacts by content ID with `result.content_ids()`.
    - **O3.** Record releases in a store with `ddi2sdmx store record`, and
      read a subject's history with `store history`.
    - **O4.** Compare two releases with `store diff`, and find the release
      valid at a date, as known at another, with `store as-of`.
    - **O5.** Follow a release's lineage with `store lineage`, check input
      files against it, and check the store's integrity with `store verify`.

**Prerequisites:** [Module 9](module-09-provenance.md)

**Time:** 40 min self-paced / 55 min instructor-led.

**New in this module:** `--prepared`, `SOURCE_DATE_EPOCH`, `--canonical`,
`--artefact-version`, `result.content_ids()`, `ddi2sdmx store record`,
`store history`, `store diff`, `store as-of`, `store lineage`,
`store verify`, `Store`

---

## 1. The same input, the same bytes

A published structure is checked by people who did not make it: a
colleague, an auditor, a CI job. They rebuild it and compare. That only
works if the same input and settings give the same bytes every time.

Everything `ddi2sdmx` writes depends on the input and the settings, except
one line of the header. Here is the header of a conversion of `LFS.xml`:

<!-- docs-test: excerpt run1.xml -->

```xml
<mes:Header>
  <mes:ID>DDI2SDMX_63FC1A1C8060F223</mes:ID>
  <mes:Test>false</mes:Test>
  <mes:Prepared>2026-10-27T12:00:00Z</mes:Prepared>
  <mes:Sender id="IE_CSO"/>
</mes:Header>
```

The message `ID` is not a random number: it is a fingerprint (a BLAKE3
hash) of the structures in the message, so the same structures always get
the same ID. `Prepared` is the time the message was written. Run a
conversion twice, a second apart, and the two files differ in that line
only.

`--prepared` fixes the time. Give the same time to two runs:

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --output-sdmx run1.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --output-sdmx run2.xml
...
```

Compare the two files byte for byte:

```python
from pathlib import Path

print(Path("run1.xml").read_bytes() == Path("run2.xml").read_bytes())
```

Expected output:

```text
True
```

The time is in ISO 8601; a time without a time zone is taken as UTC. In a
config file, the same setting is `prepared = 2026-10-27T12:00:00Z`.

A build system can fix the time for every tool at once with the
`SOURCE_DATE_EPOCH` environment variable, the convention of the
reproducible-builds project: a number of seconds since 1 January 1970, UTC.
`ddi2sdmx` uses it when you give no `--prepared`:

```bash
export SOURCE_DATE_EPOCH=1793102400   # Windows: $env:SOURCE_DATE_EPOCH = "1793102400"
ddi2sdmx convert --physical LFS.xml --agency IE_CSO --output-sdmx run3.xml
```

`1793102400` is 2026-10-27T12:00:00Z. The header time comes from
`--prepared` (or `prepared` in a config file) first, then from
`SOURCE_DATE_EPOCH`, then from the clock. The tests that run this course set
`SOURCE_DATE_EPOCH`: that is why the conversions on these pages are dated
27 October 2026. [Config files](../guide/config.md#reproducible) sums it up.

---

## 2. Canonical output and content IDs

A fixed time makes one program's output repeatable. But two programs, or two
versions of one, can write the same structures with another indentation,
attribute order or place for the namespace declarations: the XML means the
same, the bytes differ. `--canonical` writes the one fixed form, so equal
content gives equal bytes whatever wrote it:

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --canonical --output-sdmx LFS_c14n.xml
...
Questions linked: 0
```

For SDMX-ML, the canonical form is Canonical XML 2.0: no XML declaration, no
whitespace between elements, attributes in a fixed order. The file is one
long line:

```python
from pathlib import Path

data = Path("LFS_c14n.xml").read_bytes()
print(data[:14])
print(data.count(b"\n"))
```

Expected output:

```text
b'<mes:Structure'
0
```

For SDMX-JSON, it is compact JSON with sorted keys. Use `--canonical` for a
file you will hash, sign or compare with another tool's output.

Canonical bytes still depend on the format and on the header. A **content
ID** does not: it is the BLAKE3 hash of an artefact's content alone.
`result.content_ids()` gives one for each artefact, and one for the whole
message, its **root**:

```python
from ddi2sdmx import convert

result = convert("LFS.xml", agency_id="IE_CSO")
ids = result.content_ids()
print(ids.root)
for name, digest in ids.artefacts.items():
    print(digest[:16], name)
```

Expected output:

```text
470e16f10b678960a1809f85f1073c21e8617d8844e96c4f8498357acbd4636c
99408bff86e374c5 context
65c7fb9bb91bc27d conceptscheme
94874335f994ba2c datastructure
cae5c02f4e69a19c codelist/CL_EMPLOYMENT_STATUS
5911274bb233f51c codelist/CL_SEX
e389e192b7aad9f7 codelist/CL_REGION
05e8c86f4e626f52 codelist/CL_EDUCATION_LEVEL
```

`context` holds what the artefacts share: the agency, the version, the
languages and the list of codelists. A `dataflow` entry is added only when
the conversion writes a Dataflow (`--dataflow`). Each codelist has its own ID.

The same structures get the same IDs in any format, written at any time:

```python
from datetime import datetime, timezone

later = convert(
    "LFS.xml",
    agency_id="IE_CSO",
    output_format="sdmx-json-2.0",
    prepared=datetime(2030, 1, 1, tzinfo=timezone.utc),
)
print(later.content_ids().root == ids.root)
```

Expected output:

```text
True
```

These IDs are the names the store, next, keeps each artefact under. The
[canonical reference](../reference/api/canonical.md) has the details.

---

## 3. Record a first release

A registry holds the structure in force today. A statistical office must
also answer, years later, "which structure did we publish for 2020, and can
we rebuild it?". `ddi2sdmx store` keeps every release in one SQLite file
and answers those questions.

Every `store` command takes the file with `--db`. There is no default: name
it each time, and keep it with your project, here `releases.db` in the
course folder. Check the name: given a file that does not exist, a `store`
command creates a new, empty store there.

A release is recorded from a config file, so that it can be made again.
Write the config of the first release:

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

`artefact_version` (`--artefact-version` on the command line) is the
version written on every artefact; `1.0.0` is the default. `prepared`
makes the release reproducible. Check that the config converts:

```console
$ ddi2sdmx convert --config lfs_1.0.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Then record it:

```console
$ ddi2sdmx store record --db releases.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01
lineage c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
```

- `--subject` names what the releases are releases of. `AGENCY:ID` is a
  good habit: every release of the Labour Force Survey structure goes under
  `IE_CSO:LFS`.
- `--valid-from` is when the release applies in the real world: the period
  the data cover, here 2020, not today. `--valid-to` ends that period;
  without it, the release is valid until another one replaces it.
- The last line is the release's **root**: its content ID, as in section 2.
  It is not the root you saw there, because this release has other
  dimensions and the question text. Keep it: `store diff` takes it. The
  `lineage` line is for section 7.

`record` converts with the config and keeps the result in the store. It
writes no SDMX file: `output_sdmx` is ignored.

---

## 4. A second release, and the history

A year later, the office adds employment status to the key: a new version,
valid from 2021. Adding a dimension changes the key of every series, so by
SDMX semantic versioning it is a major change, and 1.0.0 becomes 2.0.0
([Module 11](module-11-batch-and-registry.md) teaches the rules):

```toml title="lfs_2.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
artefact_version = "2.0.0"
prepared = 2026-10-27T12:00:00Z
validate = true
output_sdmx = "LFS_2.0.xml"
```

```console
$ ddi2sdmx store record --db releases.db --config lfs_2.0.toml \
    --subject IE_CSO:LFS --valid-from 2021-01-01
lineage 9a46269e979e1cdfafcfe73a18755b79edff48a9dff894f6e64ee9f62a2b6c05
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

`store history` lists every fact recorded about the subject, oldest first:

```console
$ ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
0347cc98a0f3d186  valid 2020-01-01T00:00:00+00:00 .. ...  recorded ...  superseded ...
0347cc98a0f3d186  valid 2020-01-01T00:00:00+00:00 .. 2021-01-01T00:00:00+00:00  recorded ...
4b98587c8cf9920e  valid 2021-01-01T00:00:00+00:00 .. ...  recorded ...
```

Each line is a fact: which release (the first 16 characters of its root)
is valid from when to when, and when that was recorded. `..` followed by
`...` means no end yet. Times are in UTC; your recording times are today's,
shown as `...` here.

1. The first recording: 1.0.0, valid from 2020 with no end. Recording 2.0.0
   from 2021 contradicted it, so it was marked **superseded** at that
   moment. It is not erased: the store keeps what was believed, and when.
2. What is still true of 1.0.0: valid from 2020 up to 2021-01-01. The end
   is exclusive.
3. 2.0.0, valid from 2021 with no end.

---

## 5. What changed between two releases

`store diff` takes two roots, the old one first, and lists the artefacts
added, removed and changed:

```console
$ ddi2sdmx store diff --db releases.db \
    0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b \
    4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
changed  context
changed  datastructure
```

- `datastructure` changed: the DSD has a third dimension.
- `context` changed: it holds the version, so a new version always changes
  it.
- The four codelists are not listed. Their content is the same in both
  releases, so their hashes are the same: the store keeps each codelist
  once, shared by both releases, and `diff` compares hashes without reading
  them.

The 16 characters that `history` shows are enough, as long as no other
object in the store starts with them: `diff` and `lineage` look up the rest.

```console
$ ddi2sdmx store diff --db releases.db 0347cc98a0f3d186 4b98587c8cf9920e
changed  context
changed  datastructure
```

---

## 6. What was valid when

`store as-of` answers "which release was valid on this date?". It prints
the release's full root and, with `--output-sdmx`, writes the release back
as SDMX-ML 3.0:

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2020-06-30 --output-sdmx lfs_2020.xml
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2021-06-30
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

Before 2020, nothing was valid:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2019-06-30
No release of IE_CSO:LFS is valid then.
```

The file holds the release as it was recorded. Only the header's `Prepared`
time can differ: like `convert`, `as-of` writes the time given with
`--prepared`, else `SOURCE_DATE_EPOCH`, else the time you run it. Compare the
file with `LFS_1.0.xml`, written by the conversion in section 3, leaving that
line out:

```python
from pathlib import Path


def body(name):
    lines = Path(name).read_text(encoding="utf-8").splitlines()
    return [line for line in lines if "<mes:Prepared>" not in line]


print(body("LFS_1.0.xml") == body("lfs_2020.xml"))
```

Expected output:

```text
True
```

The store also keeps **when** each fact was recorded, so it can answer "what
did we believe at that time?". `--known-at` asks it. Your store was filled
today, so as known in 2021 it held nothing:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2020-06-30 --known-at 2021-06-30
No release of IE_CSO:LFS is valid then.
```

`store record` records at the current time unless you give
`--recorded-at`. Replay a history in a new store, `history.db`, with the time
each fact was recorded. In March 2022 the office finds that version 2.0.0 was
in use from July 2020, not January 2021, and records the correction:

```console
$ ddi2sdmx store record --db history.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01 --recorded-at 2020-02-03
lineage c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
$ ddi2sdmx store record --db history.db --config lfs_2.0.toml \
    --subject IE_CSO:LFS --valid-from 2021-01-01 --recorded-at 2021-02-01
lineage 9a46269e979e1cdfafcfe73a18755b79edff48a9dff894f6e64ee9f62a2b6c05
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
$ ddi2sdmx store record --db history.db --config lfs_2.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-07-01 --recorded-at 2022-03-15
lineage 9a46269e979e1cdfafcfe73a18755b79edff48a9dff894f6e64ee9f62a2b6c05
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

Now ask what was valid in September 2020, as known in June 2021 and as known today:

```console
$ ddi2sdmx store as-of --db history.db --subject IE_CSO:LFS \
    --valid-at 2020-09-30 --known-at 2021-06-30
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
$ ddi2sdmx store as-of --db history.db --subject IE_CSO:LFS \
    --valid-at 2020-09-30
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

The first root is version 1.0.0, the second 2.0.0. Both answers are
right: the first is what the office believed was valid for September 2020 at
the time, the second what it believes now. Recording times must go forward:
for a subject, a time earlier than the last one is refused:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store record --db history.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2019-01-01 --recorded-at 2021-01-01
Facts about IE_CSO:LFS were recorded up to 2022-03-15T00:00:00+00:00; recording time cannot go backwards.
```

From Python, `Store.record()` takes the same time as `recorded_at`. The
[store guide](../guide/store.md) and the
[store reference](../reference/api/store.md) have more.

---

## 7. Lineage and integrity

A root says what was published. The **lineage** says where it came from: the
input files and the settings. `store record` keeps it with the release and
prints its root on the `lineage` line. Give that root to `store lineage`:

```console
$ ddi2sdmx store lineage --db releases.db \
    c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7
c11692b6e1d2a5b3  output    {"blake3": "4692793fd4ee68f15573ba72e0b4b58e3c42007e8873d713e34f8ff2c93fa980", "format"...
6d42d8bcbcaf610e  message   {"id": "0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b"}
043c68c0d5b49354  artefact  {"name": "codelist/CL_EDUCATION_LEVEL", "id": "05e8c86f4e626f52baa24e2e1a61b012bfbd4efa...
...
080a98396119f3c9  input     {"name": "LFS.xml", "blake3": "4ce3af9e60de31ddfbd23ce2b26f9d4b2733c7f9dfb92c29a8191ee6...
72ccdaa80b7b434c  settings  {"settings": {"agency": "IE_CSO", "artefact_version": "1.0.0", "canonical": false, "dat...
d608e5f2472b07b2  input     {"name": "Ireland_LabourSurvey.xml", "blake3": "00e947ac8b887119a9cfbeb312975d01fe37a91...
```

Read it from the top down. The `output` node holds the format and the hash
of the SDMX bytes; the `message` node, the release's root; one `artefact`
node per artefact; then the `settings` and one `input` node per file, with
the hash of its bytes. A node's name, when it has one, comes first, and long
contents are cut at 90 characters. Each node is
named by the hash of its content and of the names of the nodes below it, as
in Git: change one input byte or one setting, and every name above it
changes.

Because the config fixes the time, the SDMX bytes are those of
`LFS_1.0.xml`, which the same config wrote in section 3. A published file
can be traced back to its release by its hash:

```python
from pathlib import Path

from ddi2sdmx.lineage import file_hash

print(file_hash(Path("LFS_1.0.xml")))
```

Expected output:

```text
4692793fd4ee68f15573ba72e0b4b58e3c42007e8873d713e34f8ff2c93fa980
```

`--check` compares files on disk with the inputs recorded, by file name.
When two inputs had the same name (from different folders), a file matches if
it is either of them:

```console
$ ddi2sdmx store lineage --db releases.db \
    c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7 \
    --check LFS.xml --check Ireland_LabourSurvey.xml
...
matches       LFS.xml
matches       Ireland_LabourSurvey.xml
```

Both files are the ones the release was made from. Now make a copy of
`LFS.xml` in another folder, with one word changed: region 01, `Border`,
becomes `Borders`.

```python
from pathlib import Path

Path("edited").mkdir(exist_ok=True)
text = Path("LFS.xml").read_text(encoding="utf-8")
Path("edited/LFS.xml").write_text(text.replace("Border", "Borders"), encoding="utf-8")
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store lineage --db releases.db \
    c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7 \
    --check edited/LFS.xml
...
changed       LFS.xml
```

`changed` and an exit code of 1: this file would not give release 1.0.0. A
file that was not an input is reported as `not an input`, and fails too.

Last, `store verify` re-hashes every object in the store and compares each
hash with the name it is kept under:

```console
$ ddi2sdmx store verify --db releases.db
All objects match their hashes.
```

To see it fail, damage a copy of the store on purpose. The store is an
SQLite file; this changes the stored codelist `CL_SEX` (content ID
`5911274b...`, as in section 2) without changing its name:

```python
import shutil
import sqlite3

shutil.copy("releases.db", "damaged.db")
db = sqlite3.connect("damaged.db")
(data,) = db.execute(
    "SELECT data FROM objects WHERE hash LIKE '5911274b%'"
).fetchone()
db.execute(
    "UPDATE objects SET data = ? WHERE hash LIKE '5911274b%'",
    (data.replace(b"Female", b"Woman"),),
)
db.commit()
db.close()
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store verify --db damaged.db
changed: 5911274bb233f51cdc7824ac89f9b92c9981c68f1baef0f6f3d66cbce00bc9cb
```

Run `store verify` on a schedule: a non-zero exit code stops a CI job. The
[provenance guide](../guide/provenance.md#lineage) puts the lineage
alongside the PROV-O provenance of [Module 9](module-09-provenance.md).

---

## Exercises

!!! example "Scenario"
    Your office publishes the structure of Survey 2025 (agency `EXAMPLE`).
    Version 1.0.0, in English, applies from 1 January 2025. In April the
    translators deliver the French labels, and version 1.0.1, in English and
    French, applies from 1 April 2025. Two years later, an auditor asks
    which structure was in force in February 2025, and whether it can still
    be rebuilt from the DDI file.

**Exercise 1 (O1, O2).** Convert the 2025 wave of `Survey_series.xml`,
owned by `EXAMPLE`, to canonical SDMX-JSON twice, with the time fixed at
2025-01-02T09:00:00Z: `survey_a.json` and `survey_b.json`. Check from Python
that the two files are identical, and that the conversion has the same
content ID root in SDMX-JSON as in SDMX-ML.

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
        --agency EXAMPLE --format sdmx-json-2.0 --canonical \
        --prepared 2025-01-02T09:00:00Z --output-sdmx survey_a.json
    ...
    $ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
        --agency EXAMPLE --format sdmx-json-2.0 --canonical \
        --prepared 2025-01-02T09:00:00Z --output-sdmx survey_b.json
    ...
    ```

    ```python
    from pathlib import Path

    from ddi2sdmx import convert

    print(Path("survey_a.json").read_bytes() == Path("survey_b.json").read_bytes())
    as_json = convert(
        "Survey_series.xml",
        physical_instance="pi-2025",
        agency_id="EXAMPLE",
        output_format="sdmx-json-2.0",
    )
    as_xml = convert("Survey_series.xml", physical_instance="pi-2025", agency_id="EXAMPLE")
    print(as_json.content_ids().root == as_xml.content_ids().root)
    ```

    Expected output:

    ```text
    True
    True
    ```

    The fixed time makes the bytes repeatable; the content ID ignores the
    format and the header, so it is the same for both formats.

**Exercise 2 (O3).** Write `series_1.0.toml` (the 2025 wave, `EXAMPLE`,
English, dimensions `SEX` and `REGION`, version 1.0.0, prepared on
2025-01-02 at 09:00 UTC) and `series_1.0.1.toml` (the same in English and
French, version 1.0.1, prepared on 2025-04-01 at 09:00 UTC). Record them in
`survey.db` under the subject `EXAMPLE:SURVEY`, valid from 2025-01-01 and
2025-04-01, and show the history. Which line says that 1.0.0 is no longer valid from
April?

??? success "Answer"
    ```toml title="series_1.0.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    lang = ["en"]
    dimensions = ["SEX", "REGION"]
    artefact_version = "1.0.0"
    prepared = 2025-01-02T09:00:00Z
    validate = true
    ```

    ```toml title="series_1.0.1.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    lang = ["en", "fr"]
    dimensions = ["SEX", "REGION"]
    artefact_version = "1.0.1"
    prepared = 2025-04-01T09:00:00Z
    validate = true
    ```

    ```console
    $ ddi2sdmx store record --db survey.db --config series_1.0.toml \
        --subject EXAMPLE:SURVEY --valid-from 2025-01-01
    lineage 048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d
    517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
    $ ddi2sdmx store record --db survey.db --config series_1.0.1.toml \
        --subject EXAMPLE:SURVEY --valid-from 2025-04-01
    lineage aabf7fcfaa94da8449a0ef2a5e7b26abbd1722bd49d08c6df777db135ca0ec29
    ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
    $ ddi2sdmx store history --db survey.db --subject EXAMPLE:SURVEY
    517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. ...  recorded ...  superseded ...
    517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. 2025-04-01T00:00:00+00:00  recorded ...
    ff18de3ed8da9cd3  valid 2025-04-01T00:00:00+00:00 .. ...  recorded ...
    ```

    The second line: 1.0.0 (`517067746324ffb0`) is valid from 2025-01-01
    up to 2025-04-01. The first line, with no end, was superseded when
    1.0.1 was recorded.

**Exercise 3 (O4).** Which artefacts changed between the two releases, and
why? Then answer the auditor: write the release in force on 15 February
2025 to `audit.xml`, and check from Python that it has no French.

??? success "Answer"
    ```console
    $ ddi2sdmx store diff --db survey.db \
        517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891 \
        ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
    changed  codelist/CL_REGION
    changed  codelist/CL_SEX
    changed  conceptscheme
    changed  context
    changed  datastructure
    ```

    The two codelists, the concept scheme and the DSD gained French names;
    `context` holds the languages and the version. Nothing was added or
    removed. Only names changed, so by SDMX semantic versioning it is a
    patch: 1.0.0 becomes 1.0.1
    ([Module 11](module-11-batch-and-registry.md) teaches the rules).

    ```console
    $ ddi2sdmx store as-of --db survey.db --subject EXAMPLE:SURVEY \
        --valid-at 2025-02-15 --output-sdmx audit.xml
    517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
    ```

    ```python
    from pathlib import Path

    print(b'xml:lang="fr"' in Path("audit.xml").read_bytes())
    ```

    Expected output:

    ```text
    False
    ```

    The root is that of 1.0.0, the English-only release.

**Exercise 4 (O5).** Can release 1.0.0 still be rebuilt from today's
`Survey_series.xml`? Check it against the release's lineage, then check
the whole store.

??? success "Answer"
    Use the `lineage` line that `record` printed for 1.0.0:

    ```console
    $ ddi2sdmx store lineage --db survey.db \
        048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d \
        --check Survey_series.xml
    048e4f4e16527bf0  output    ...
    a6bdf85959df00d4  message   {"id": "517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891"}
    ...
    matches       Survey_series.xml
    $ ddi2sdmx store verify --db survey.db
    All objects match their hashes.
    ```

    `matches`: the file is the one 1.0.0 was made from, and
    `series_1.0.toml` holds the settings, so the release can be rebuilt.
    `verify` shows nothing in the store has changed since it was recorded.

---

## Quiz

???+ question "Question 1 (O1): You run the same conversion twice, a minute apart, with no `--prepared` and no `SOURCE_DATE_EPOCH`. What differs between the two files?"
    **A.** The message ID.

    **B.** The `Prepared` time in the header.

    **C.** The order of the codelists.

    **D.** Nothing.

    ??? success "Answer"
        **B.** The message ID is a fingerprint of the structures, so it is
        the same. Only the time of writing differs; `--prepared` fixes it.

???+ question "Question 2 (O1): `SOURCE_DATE_EPOCH` is set, and you also give `--prepared 2027-01-01T00:00:00Z`. Which time is written?"
    **A.** The time in `SOURCE_DATE_EPOCH`.

    **B.** 2027-01-01T00:00:00Z.

    **C.** The current time.

    **D.** None: the command fails because the two disagree.

    ??? success "Answer"
        **B.** `--prepared` (or `prepared` in a config file) comes first,
        then `SOURCE_DATE_EPOCH`, then the clock.

???+ question "Question 3 (O2): Which of these changes a structure's content ID root?"
    **A.** Writing SDMX-JSON instead of SDMX-ML.

    **B.** Another `--prepared` time.

    **C.** Adding `--canonical`.

    **D.** Adding French labels.

    ??? success "Answer"
        **D.** A content ID hashes the content of the artefacts only: not
        the format, the header or the layout of the file. French labels
        change the content.

???+ question "Question 4 (O3): A line of `store history` ends in `superseded` and a time. What does it mean?"
    **A.** The release was deleted from the store.

    **B.** A later recording replaced that belief; the line stays as a
    record of what was believed until then.

    **C.** The release failed `store verify`.

    **D.** The release's SDMX file was overwritten.

    ??? success "Answer"
        **B.** The store never erases a fact. A recording that contradicts
        it marks it superseded, and records again whatever part of it still
        holds.

???+ question "Question 5 (O4): A new release changes only `artefact_version`, from 1.0.0 to 1.1.0. What does `store diff` list?"
    **A.** Nothing.

    **B.** `changed  context`

    **C.** Every artefact: each one carries the version.

    **D.** `added` for every codelist.

    ??? success "Answer"
        **B.** The version is kept in `context`. The codelists, concept
        scheme and DSD have the same content, so the same hashes, and are
        not listed.

???+ question "Question 6 (O4): An auditor asks which structure you published as valid for June 2020, as you knew it in January 2021. Which options answer?"
    **A.** `--valid-at 2021-01-15 --known-at 2020-06-30`

    **B.** `--valid-at 2020-06-30 --known-at 2021-01-15`

    **C.** `--valid-from 2020-06-30`

    **D.** `--valid-at 2020-06-30` alone.

    ??? success "Answer"
        **B.** `--valid-at` is the time in the real world the release
        applies to; `--known-at` is the time of what you believed. Without
        `--known-at`, `as-of` answers with what you believe today, which
        may include later corrections.

???+ question "Question 7 (O5): `store lineage ... --check LFS.xml` prints `changed LFS.xml` and exits with 1. What does it tell you?"
    **A.** The store is damaged.

    **B.** `LFS.xml` is not the file the release was made from: its bytes
    have changed.

    **C.** `LFS.xml` was not an input of the release.

    **D.** The release has been superseded.

    ??? success "Answer"
        **B.** The lineage keeps the hash of each input file. A file that
        was not an input is reported as `not an input`; a damaged store is
        what `store verify` finds.

???+ question "Question 8 (O5): What does `store verify` check?"
    **A.** Every release against the SDMX schema.

    **B.** That every object in the store still matches the hash it is
    kept under.

    **C.** That the input files have not changed.

    **D.** That the store matches the registry.

    ??? success "Answer"
        **B.** It re-hashes every object. A change on disk shows as
        `changed:` and the hash, with exit code 1.

---

## Check yourself

- [ ] I can make a conversion reproducible with `--prepared` or
  `SOURCE_DATE_EPOCH`, and check that two runs give identical bytes. (O1)
- [ ] I can write canonical output with `--canonical`, and get content IDs
  with `result.content_ids()`. (O2)
- [ ] I can record releases with `store record` and read the history with
  `store history`. (O3)
- [ ] I can compare two releases with `store diff`, and find the release
  valid at a date, as known at another, with `store as-of`. (O4)
- [ ] I can follow a lineage with `store lineage`, check inputs with
  `--check`, and check the store with `store verify`. (O5)

---

!!! tip "Instructor notes"
    - **Show the one line that differs.** Before section 1, make sure
      `SOURCE_DATE_EPOCH` is not set, convert `LFS.xml` twice without
      `--prepared`, and compare the files (`diff` on Linux and macOS,
      `fc` on Windows). Learners see that only `Prepared` differs, and that
      the message ID does not.
    - **Common mistake:** learners give the release root to
      `store lineage`. Symptom: `... is not a lineage node.` The lineage
      root is on the `lineage` line that `record` prints.
    - **Common mistake:** a typo in `--db`. Only `record` creates a store;
      the other commands stop with
      `Error: Invalid value for '--db': File 'releses.db' does not exist.`
    - **Common mistake:** `--valid-from` set to the day of recording. The
      store keeps that time itself; `--valid-from` is the period the
      structure describes.
    - **Discussion:** `CL_SEX` has the same content ID in the Labour Force
      Survey and in the English-only release of Survey 2025 (`5911274b...`),
      so one store keeps it once. The bilingual release 1.0.1 adds French
      names, so its `CL_SEX` has another ID. In SDMX they are still two
      codelists, of two agencies. Ask when
      sharing content is what you want, and when the agency and version
      matter more.
    - **Extension activity:** fast finishers record the 2024 wave of
      `Survey_series.xml` under its own subject, valid from 2024-01-01 to
      2025-01-01 with `--valid-to`, and ask `as-of` about a date in 2024
      and one in 2025.
