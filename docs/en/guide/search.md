# Search your metadata

Find variables, codes, concepts and questions across many DDI files, in English and French.

<!-- docs-test: given Health.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx search "sexe" --file LFS.xml --file Health.xml --db catalog.db
ddi2sdmx search "employmnet" --db catalog.db --kind variable   # typos are fine
ddi2sdmx search --db catalog.db --related "LFS.xml:variable:V_SEX" --dot
```

The catalog (`ddi2sdmx.search.Catalog`) indexes the variables, codes,
concepts and questions of many files. It matches English and French with or
without accents, forgives typos, learns which words translate each other from
your bilingual labels, can rank with vectors (`--vectors`), links each variable
to its codelist, concept, question and waves, and learns from the results you
pick (`--chose KEY`, then `--train`; each training starts from the default
weights and stays close to them, so training again on the same choices
changes nothing). A search with nothing to search (no
`--file`, and no index at `--db`) and a key that is not in the index stop with
an error. `--related` prints `-> codelist KEY` for what the item has, and
`<- codelist of KEY` for what it is the codelist of. From Python:

```python
from ddi2sdmx.search import Catalog

with Catalog("catalog.db") as cat:
    cat.add_file("LFS.xml")
    hits = cat.search("sexe", limit=3)
    links = cat.neighbours(hits[0].key)   # (direction, kind, other key)
```

The older in-memory index stays available:

```python
from ddi2sdmx import MetadataIndex

idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
idx.search("employment status")          # free-text search
idx.concept_discovery("unemployment")    # theme-based search
idx.quarter_diff("Q1 2020", "Q4 2020")   # what changed between quarters
idx.codelist_reuse_ranking()             # most-used codelists first
```
