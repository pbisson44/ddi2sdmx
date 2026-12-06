# Provenance

Record where every SDMX element came from, query many conversions with SPARQL, and sign what you publish.

When `output_prov` is set, `ddi2sdmx` also writes a **PROV-O** file: Turtle,
or JSON-LD when the name ends in `.jsonld` or `.json`. It records, down to each element:

- **The inputs:** each source file as a `prov:Entity`, with its file name (never
  its path) and its SHA-256 and BLAKE3 checksums.
- **The conversion:** a `prov:Activity` with its time, the organisation and the
  `ddi2sdmx` version that ran it, and every setting used (`ddi2sdmx:settings`,
  JSON).
- **Every SDMX element:** each codelist, code, concept, dimension, attribute,
  the concept scheme, the DSD and the Dataflow is an entity named by its SDMX
  URN (e.g. `urn:sdmx:org.sdmx.infomodel.codelist.Code=IE:CL_SEX(1.0.0).1`),
  member of the output (`prov:hadMember`).
- **Where each one came from:** `prov:wasDerivedFrom` the DDI item it was made
  from, named by its DDI URN (`urn:ddi:agency:id:version`) when the file gives
  one, with `ddi2sdmx:inFile`, `ddi2sdmx:line` and the element's exact place
  in the file, `ddi2sdmx:byteStart` and `ddi2sdmx:byteEnd` (from the `<` of its
  start tag to just after its end tag). A component merged from several
  variables derives from each of them. A concept whose description is a
  question's text also derives from that `QuestionItem`, in the file it was
  read from (the questionnaire or the DDI file).
- **The lineage root** (`ddi2sdmx:lineageRoot` on the activity): the root of a
  Merkle DAG over the input files, the settings, each artefact and the output
  bytes (see below).

Byte ranges are computed by the Rust reader when it is installed, otherwise by
expat; tests check that both give the same ranges, so the provenance file does
not depend on which reader ran. With the same input, settings and
`SOURCE_DATE_EPOCH`, it is identical byte for byte, like the SDMX output.

For the `SEX` dimension of the course's Labour Force Survey conversion, the
file holds this graph. As in the W3C's PROV-O diagrams, entities are
yellow, the activity blue and the agents orange:

```mermaid
--8<-- "docs/figures/en/lfs-provenance.mmd"
```

## Querying many conversions

`ddi2sdmx prov load --db prov.db *.ttl` keeps
provenance files in an Oxigraph database (extra `ddi2sdmx[sparql]`), each in a
named graph of its own. `ddi2sdmx prov trace --db prov.db URN` answers "which
DDI item, in which file, on which line and bytes, became this SDMX item?";
`ddi2sdmx prov query --db prov.db 'SELECT ...'` runs any SELECT or ASK query
over every graph (prefixes `prov:` and `ddi2sdmx:` are predefined). Queries stay
local: `SERVICE` is refused.

## Lineage

Every node of the lineage DAG is named by the BLAKE3 hash of its
content and its parents, as in Git: one node per input file, one for the
settings, one per artefact, one for the message, one for the output. The input
files are the DDI file and, when they are used, the questionnaire, the mapping
rules, the `reuse_from` files and the `key_from` CSV. A changed input byte or
setting changes the root. The root in the provenance file and the root
`ddi2sdmx store record` prints are the same, for the same conversion.
`ddi2sdmx store record` keeps the DAG with the release and prints its root;
`ddi2sdmx store lineage --db s.db ROOT --check input.xml` shows it and says
whether an input file still matches.

## Signing

`ddi2sdmx sign LFS_DSD.xml LFS_prov.ttl` (extra `ddi2sdmx[sign]`)
signs files with Sigstore, without a key: the signature is tied to an OpenID
Connect identity (`DDI2SDMX_SIGSTORE_TOKEN`, or the CI's own, e.g. GitHub
Actions with `id-token: write`) and logged publicly; each file gets a
`FILE.sigstore.json` bundle. `ddi2sdmx verify-signature LFS_DSD.xml --identity
WHO --issuer https://token.actions.githubusercontent.com` checks one. Sign the
canonical form (`--canonical`) so that the signature covers the content. The
published package itself carries PyPI attestations.

`sign` checks that every file exists before it signs any. Both commands need the
network: signing talks to Sigstore's certificate authority and public log, and
checking fetches Sigstore's trust root, which is then cached under your home
folder. Each failure says what went wrong: no identity to sign with, a trust
root that could not be fetched, a file that is not a Sigstore bundle, or a
signature that does not hold.

The provenance file does not replace DDI-L metadata.
It records how the SDMX artefacts were generated from a DDI source.
