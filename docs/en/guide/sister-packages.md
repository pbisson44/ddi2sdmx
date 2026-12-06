---
description: >-
  ddi2sdmx's sister packages: ddi-l writes and checks the DDI file, ddigraph
  loads it into a graph. Which package does what, and how an SDMX component
  leads back through ddigraph's graph to the question it came from.
---

# Use ddi2sdmx with ddi-l and ddigraph

Write the DDI file with ddi-l, turn it into SDMX with ddi2sdmx, and find the question behind each SDMX component in ddigraph's graph.

ddi2sdmx has two sister packages by the same author. Each one works at a
different step:

- **[ddi-l](https://pbisson44.github.io/ddi-l/latest/) works on the DDI
  file.** It writes DDI Lifecycle 3.3 and edits it. It checks the file
  against the DDI schemas, and its lint finds problems the schemas miss.
- **[ddigraph](https://pbisson44.github.io/ddigraph/) works on the graph.**
  It loads DDI Codebook, DDI-L and DDI-CDI files into Neo4j, RDF, SQL tables,
  NetworkX or pandas, where you query many files and studies at once.
- **ddi2sdmx turns the DDI file into SDMX:** the codelists, concepts, data
  structure and dataflow that a registry loads, with a record of where each
  one came from.

None of them needs the others. They meet at the DDI file, and at the URN
that names each DDI item, `urn:ddi:agency:id:version`. The
[provenance](provenance.md) of ddi2sdmx names every source item by that URN,
and ddigraph names every node by it.

## Which package does what

| You want to | Use |
| --- | --- |
| Write a new DDI-L study, in Python or from spreadsheets | ddi-l |
| Fix or edit a DDI-L file | ddi-l |
| Check a file against the DDI schemas | any of the three: `ddi validate`, `ddigraph validate`, or `ddi2sdmx convert --validate-input` |
| Find what the schemas miss | ddi-l: `ddi lint` |
| Turn a study into SDMX structures | ddi2sdmx |
| Publish them to a registry | ddi2sdmx: [`plan` and `apply`](registries.md) |
| Query many files and studies at once | ddigraph |
| Find the DDI question behind an SDMX component | the provenance of ddi2sdmx, with the RDF of ddigraph |

```mermaid
flowchart LR
    A["ddi-l<br>write and check"] --> B[("DDI-L file")]
    B --> C["ddi2sdmx<br>convert"]
    C --> D["SDMX structures<br>and provenance"]
    D --> E[("SDMX registry")]
    B --> F["ddigraph<br>load or export"]
    F --> G[("Neo4j, RDF, SQL,<br>NetworkX, pandas")]
    D -.-|"same DDI URNs"| G
```

## From ddi-l to SDMX

ddi2sdmx converts the variables of a data file, so the DDI-L file must
describe one in a `PhysicalInstance`. Without one, ddi2sdmx stops with
`No PhysicalInstance elements found`. ddi-l adds one with `add_item()`.

This script builds a small survey with ddi-l: a coded variable, a numeric
one and the data file. It saves the study in both layouts ddi-l writes, a
`DDIInstance` and a `FragmentInstance`:

<!-- docs-test: given pets.xml tests/data/sister/pets.xml -->
<!-- docs-test: given pets.ttl tests/data/sister/pets.ttl -->
<!-- docs-test: given trace.rq tests/data/sister/trace.rq -->

<!-- docs-test: skip needs ddi-l, which ddi2sdmx does not install; tests/data/sister/pets.xml is the pets.xml it saves -->

```python
import ddi_l as ddi
from ddi_l.models.logicalproduct import Category
from ddi_l.models.physical import PhysicalInstance

survey = ddi.new_study(title="Pet survey", agency="example.org")
regions = survey.add_code_list(name="Region codes", label="Region codes")
for value, name in [("1", "North"), ("2", "South")]:
    regions.add_code(value, survey.add_item(Category, name=name, label=name))

q_region = survey.add_question(text="Where do you live?", label="Region question")
q_pets = survey.add_question(
    text="How many pets live in your home?", label="Pet count question"
)
region = survey.add_variable(name="REGION", question=q_region, label="Region")
region.set_coded(regions)
pets = survey.add_variable(name="PET_COUNT", question=q_pets, label="Number of pets")
pets.set_numeric("Integer", low=0, high=50)

# ddi2sdmx converts a data file's variables: describe the file.
data_file = survey.add_item(PhysicalInstance, name="Pet survey 2026")
data_file.set_data_file("https://example.org/pets-2026.csv")

print(survey.validate(), survey.lint())  # [] []: no problems
survey.save("pets.xml")
survey.to_fragment().save("pets-fragment.xml")
```

Then convert the study:

```bash
ddi2sdmx convert --physical pets.xml --agency EXAMPLE \
    --output-sdmx pets_DSD.xml --output-prov pets_prov.ttl
```

<!-- docs-test: output -->

```text
--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 2
```

The coded `REGION` becomes a dimension with the codelist `CL_REGION_CODES`,
and the numeric `PET_COUNT` becomes an attribute: see
[the mapping](../concepts/mapping.md). ddi2sdmx reads both layouts, so
`pets-fragment.xml` gives the same structures. Their IDs come from the file
name unless you pass `--dsd-id`.

## Find the question behind each SDMX component

The provenance file says which DDI item each SDMX component came from, by
its DDI URN. The RDF that ddigraph exports names each node by the same URN,
and links it to the rest of the study: a variable to its question, its
codelist and its concept. Load both files in one store, and a query goes
from one to the other.

ddigraph loads DDI-L only as a `FragmentInstance`, so export the fragment
file. ddi-l kept every agency, ID and version when it wrote it, so its URNs
are the ones in `pets.xml`:

<!-- docs-test: skip needs ddigraph, which ddi2sdmx does not install; tests/data/sister/pets.ttl is the pets.ttl it writes -->

```bash
ddigraph export pets-fragment.xml -o pets.ttl --format turtle
```

Then load the provenance and ddigraph's RDF in one store. `ddi2sdmx prov`
needs the `sparql` extra; see
[Querying many conversions](provenance.md#querying-many-conversions).

<!-- docs-test: needs pyoxigraph -->

```bash
ddi2sdmx prov load --db provdb pets_prov.ttl pets.ttl
```

This query, saved as `trace.rq`, goes from each dimension and attribute to the
DDI variable it came from, then to that variable's question in ddigraph's
graph:

<!-- docs-test: excerpt trace.rq -->

```sparql
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX disco: <http://rdf-vocabulary.ddialliance.org/discovery#>
PREFIX ddigraph: <https://pbisson44.github.io/ddigraph/ns/1.0/>
PREFIX ddi2sdmx: <https://ddi2sdmx.example.org/prov#>
SELECT ?type ?component ?question WHERE {
  ?component prov:wasDerivedFrom ?variable ;
             ddi2sdmx:sdmxType ?type .
  ?variable ddigraph:referencesQuestion/disco:questionText ?question .
  FILTER (?type IN ("Dimension", "DataAttribute"))
}
ORDER BY ?type
```

<!-- docs-test: shell -->

```bash
ddi2sdmx prov query --db provdb "$(cat trace.rq)"
```

<!-- docs-test: output -->

```text
DataAttribute  urn:sdmx:org.sdmx.infomodel.datastructure.DataAttribute=EXAMPLE:PETS(1.0.0).PET_COUNT  How many pets live in your home?
Dimension  urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=EXAMPLE:PETS(1.0.0).REGION  Where do you live?
```

Any RDF store that reads Turtle does the same, rdflib for one.

In Neo4j, `ddigraph load` keeps the same URN in each DDI-L node's `urn`
property. So the provenance can link the SDMX nodes you load to their DDI
variables by URN instead of by name. ddigraph's page
[Match by URN with ddi2sdmx](https://pbisson44.github.io/ddigraph/advanced/interoperability/#match-by-urn-with-ddi2sdmx)
shows how.

## Keep identities stable

The two meet only while the URNs stay the same.

- **Build once, then edit.** `ddi.new_study()` gives new identifiers on each
  run. A script that builds the study again gives every item a new URN, and
  the provenance of an earlier conversion no longer meets the graph. Save
  the study once. Then open it with `ddi.read_ddi()` to edit it.
- **Change the version, not the identifier.** A new version of an item has a
  new URN, and the provenance names the version that ddi2sdmx read. Load the
  new version in ddigraph too, next to the old one.

## Other files

- **Colectica exports** are `FragmentInstance` files: all three packages
  read them as they are. ddi-l can lint them first.
- **DDI-L 3.1 and 3.2 files** go into ddi2sdmx and ddigraph too. ddi-l
  checks and lints them, but writes and converts DDI 3.3 only.
- **DDI-Codebook 2.5 files** go straight into ddi2sdmx and ddigraph; ddi2sdmx
  reads 2.6 too. ddi-l does not read DDI-Codebook, but
  [module 20 of its course](https://pbisson44.github.io/ddi-l/latest/curriculum/module-20-codebook-to-lifecycle/)
  rewrites a DDI-Codebook file in DDI-L.

## Install all three

<!-- docs-test: skip installs packages -->

```bash
pip install "ddi2sdmx[sparql]" ddigraph "ddi-l>=0.2.2"
```

Use Python 3.12 or later, which ddigraph needs. ddi-l and ddi2sdmx run on
3.11 and later. Each package brings its own copy of the DDI schemas, so they
install side by side. The examples on this page were checked with ddi-l
0.2.2, ddigraph 0.6.0 and ddi2sdmx 0.0.1.
