# Keep every release

Canonical output, content IDs and a store that keeps every published structure, with its history.

## Canonical output and content IDs

`--canonical` writes the output in one fixed form, so files with the same
content are equal byte for byte whatever produced them: Canonical XML 2.0 (no
XML declaration, no whitespace between elements) for SDMX-ML, compact JSON with
sorted keys for SDMX-JSON. Use it before hashing, signing or diffing outputs.

In Python, `result.content_ids()` names the message and each of its artefacts
(codelists, concept scheme, data structure, Dataflow) by the BLAKE3 hash of
their content: the same hashes `ddi2sdmx store` files them under. The header is
left out, so the same structures get the same IDs in every format and at any
time.

Two more writers serve checks and large messages:
`ddi2sdmx.backends.sdmx_ml30.render_stream(message, file)` writes SDMX-ML 3.0
one artefact at a time; `ddi2sdmx.backends.generated.cross_check(message)`
(extra `ddi2sdmx[crosscheck]`) writes the message a second time from the
official XSD with `xmlschema` and lists any difference with the main writer.

## Keep every release: `ddi2sdmx store`

`store record` converts with a config and keeps the release in a store file.
Here, a first release of the Labour Force Survey structure, valid from 2024,
then a correction of it, recorded a year later, that adds the question texts:

```toml title="lfs_2024.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
```

```toml title="lfs_2024_fix.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.1"
```

```console
$ ddi2sdmx store record --db releases.db --config lfs_2024.toml \
    --subject IE_CSO:LFS --valid-from 2024-01-01 --recorded-at 2024-02-01
lineage e0fccb31c7861a663f227abc3263bb482c0f877c11c5a286535d13cc6f06c80d
fe6d75c3ff4a0d8fd9b6b659963b61cb5e8cc4a98707e86988946d8c5a5c1697
$ ddi2sdmx store record --db releases.db --config lfs_2024_fix.toml \
    --subject IE_CSO:LFS --valid-from 2024-01-01 --recorded-at 2025-03-01
lineage 1c2fd190828b44fa23546c654d5e73ab8584b2e7115267b574b6132dce11580e
f6d409c9e02c584ae2ae8cebd103194ab756f9ddc059f9031631945877e385bf
```

Each `record` prints the lineage root (see [Provenance](provenance.md#lineage)),
then the release's root. The other commands read the store:

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2024-06-30 --known-at 2025-01-15 --output-sdmx then.xml
fe6d75c3ff4a0d8fd9b6b659963b61cb5e8cc4a98707e86988946d8c5a5c1697
$ ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
fe6d75c3ff4a0d8f  valid 2024-01-01T00:00:00+00:00 .. ...  recorded 2024-02-01T00:00:00+00:00  superseded 2025-03-01T00:00:00+00:00
f6d409c9e02c584a  valid 2024-01-01T00:00:00+00:00 .. ...  recorded 2025-03-01T00:00:00+00:00
$ ddi2sdmx store diff --db releases.db fe6d75c3ff4a0d8f f6d409c9e02c584a
changed  conceptscheme
changed  context
$ ddi2sdmx store verify --db releases.db
All objects match their hashes.
```

- **Content-addressed.** Each codelist, the concept scheme, the DSD and the
  Dataflow are stored once under the BLAKE3 hash of their content. A release is
  a tree of those hashes, named by its own hash (its *root*): releases that
  share a codelist share it on disk, `diff` compares hashes, and `verify`
  re-hashes everything to catch any change on disk. Here only the concept
  scheme, which now has the question texts, and the `context`, which holds
  the version, changed.
- **Bitemporal.** Each fact says which release is *valid* from when to when (the
  periods the waves describe) and *when it was recorded*. A correction of the
  past is recorded, it does not overwrite: `as-of --known-at` answers "what did
  we publish as valid for June 2024, as we knew it in January 2025?", here the
  first release, as the correction came in March 2025. Without `--known-at`,
  `as-of` answers as known now: the correction. `history` shows the first
  fact as *superseded* when the correction was recorded.
  `record` records at the current time; `--recorded-at` gives another, to
  replay a history, as here. For a subject, recording times must go forward.
- **Short roots.** `diff` accepts the start of a root, such as the 16
  characters `history` prints, and `lineage` the start of a lineage root,
  when no other object starts the same way.
- **Read, never create.** Only `record` creates the store file; the other
  commands stop if it does not exist. `as-of --output-sdmx` writes the header
  time given with `--prepared`, else `SOURCE_DATE_EPOCH`, else now.

## Editing settings together

`ddi2sdmx.coedit.SharedSettings` (extra
`ddi2sdmx[coedit]`) keeps a conversion's settings in a CRDT document: several
people edit their own copy, even offline, exchange updates in any order, and
every copy ends with the same settings. `to_toml()` writes them as a config
file; `save()` keeps the state in the store.
