---
description: >-
  Module 9 of the ddi2sdmx course: record where each SDMX artefact came from,
  read the PROV-O graph by eye and from Python, and query the provenance of
  many conversions with SPARQL.
---

# Module 9: Provenance: where each part came from

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Write a provenance file with `convert --output-prov`, as Turtle
      or as JSON-LD, and say which questions it answers that the DSD cannot.
    - **O2.** Read a provenance graph: for an SDMX artefact, find the DDI
      object it came from (its URN, line and byte range), the input file's
      hashes, and the conversion's time, settings and agents.
    - **O3.** Load a provenance file with rdflib and answer the same
      questions from Python, including whether an input file is the one the
      conversion read.
    - **O4.** Keep the provenance of many conversions in a store with
      `ddi2sdmx prov load`, and trace an SDMX item back to its DDI source with
      `ddi2sdmx prov trace`.
    - **O5.** Ask a question of every conversion at once with
      `ddi2sdmx prov query`, in SPARQL.

**Prerequisites:** [Module 8](module-08-mapping-rules.md)

**Time:** 40 min self-paced / 55 min instructor-led.

**New in this module:** `--output-prov`, `ddi2sdmx prov load`,
`ddi2sdmx prov trace`, `ddi2sdmx prov query`, `--db`, `--json`,
`rdflib.Graph`, `result.prov_graph`

---

## 1. Why keep provenance

A published structure raises questions that the structure itself cannot
answer:

- A **user** of the Labour Force Survey tables asks where the code `03` of
  `CL_REGION` comes from, and what the survey meant by it.
- An **auditor** asks you to show that the published `CL_EDUCATION_LEVEL` was
  made from the survey's own DDI file, which copy of that file, and with
  which settings.

The DSD cannot tell them. It describes the published table: its codes,
concepts and dimensions. It does not say which DDI object each one came
from, and it has no place for most of what DDI knows about a variable: its
question, who was asked, how it was derived. Even the names change on the
way: there is no `CL_EDUCATION_LEVEL` in `LFS.xml`. The DDI codelist is
`CL_EDLEVEL`, and its SDMX ID is made from its name, "Education Level" (see
[How the mapping works](../concepts/mapping.md)).

A **provenance** file closes the gap. For each SDMX artefact it records the
DDI object it was made from, by DDI URN and by its exact place in the input
file, and it records the conversion itself: when, from which files, with
which settings, by whom. Everything DDI knows about that object is then one
step away, in the DDI file.

---

## 2. Write a provenance file

Give `--output-prov` a file name next to the usual conversion options:

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --output-sdmx LFS_DSD.xml --output-prov LFS_prov.ttl --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

The summary does not change; the provenance goes to `LFS_prov.ttl`.
Without `--output-prov`, no provenance is written.

The file is **PROV-O**, the W3C vocabulary for provenance, written in RDF:
a set of statements, each of the form *subject, property, value* (a
*triple*). The name of the file chooses the RDF syntax:

| File name | Syntax | Read by |
| --- | --- | --- |
| `LFS_prov.ttl` | Turtle | people, RDF tools |
| `LFS_prov.jsonld` | JSON-LD | web applications, any JSON reader |

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --output-sdmx LFS_DSD.xml --output-prov LFS_prov.jsonld
...
```

Both files hold the same statements. The JSON-LD is a list of nodes, one per
subject, with full names:

<!-- docs-test: excerpt LFS_prov.jsonld -->

```json
{
  "@id": "urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).SEX",
  "@type": [
    "http://www.w3.org/ns/prov#Entity"
  ],
  "http://www.w3.org/ns/prov#wasDerivedFrom": [
    {
      "@id": "urn:ddi:ie.cso:V_SEX:1.0.0"
    }
  ],
  ...
}
```

The time recorded is the preparation time of the SDMX header: `--prepared`
when you give it, else `SOURCE_DATE_EPOCH` when it is set, else now. With the
same inputs, settings and time, the provenance file is identical byte for
byte, like the SDMX output.

---

## 3. What the graph holds

Open `LFS_prov.ttl` in any text editor. Turtle groups the statements by
subject: `a` means "is a", `;` starts another property of the same subject,
`,` gives another value, and `.` ends the subject.

**Each SDMX artefact, and the DDI object it came from.** Every codelist,
code, concept, dimension and attribute is a `prov:Entity` named by its SDMX
URN. `prov:wasDerivedFrom` points at the DDI object it was made from, named by
its DDI URN when the file gives one:

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
<urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)> a prov:Entity ;
    prov:wasDerivedFrom <urn:ddi:ie.cso:CL_EDLEVEL:1.0.0> ;
    prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
    ddi2sdmx:sdmxType "Codelist" .

<urn:ddi:ie.cso:CL_EDLEVEL:1.0.0> a prov:Entity ;
    ddi2sdmx:byteEnd 15274 ;
    ddi2sdmx:byteStart 13629 ;
    ddi2sdmx:ddiId "CL_EDLEVEL" ;
    ddi2sdmx:ddiType "CodeList" ;
    ddi2sdmx:inFile ddi2sdmx:source_LFS ;
    ddi2sdmx:line 175 .
```

So `CL_EDUCATION_LEVEL` is the DDI codelist `CL_EDLEVEL`, which starts on
line 175 of `LFS.xml`. The byte range is its exact place in the file: from the
`<` of its start tag (byte 13629) to just after its end tag (byte 15274). A
concept, a dimension or an attribute derives from its DDI variable; one
merged from several variables derives from each of them.

The DSD and the concept scheme are made from the file as a whole: they derive
from `ddi2sdmx:source_LFS`, not from one DDI object.

**The input files.** Each input is an entity with its file name (never its
path, which would say where it sat on your computer) and two hashes of its
content:

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
ddi2sdmx:source_LFS a prov:Entity ;
    prov:value "LFS.xml" ;
    ddi2sdmx:blake3 "4ce3af9e60de31dd..." ;
    ddi2sdmx:sha256 "eeb0757212201397..." .
```

The questionnaire, `Ireland_LabourSurvey.xml`, is recorded the same way. A
single changed byte in a file changes its hashes: they let you prove which
copy of a file the conversion read. Two inputs with the same name, from
different folders, stay apart: the second is `source_LFS_2`.

**The questions.** A concept whose description is a question's text also
derives from that question, in the file it was read from:

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
<urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_LFS(1.0.0).AGE> a prov:Entity ;
    prov:wasDerivedFrom ddi2sdmx:ddi_QuestionItem_Q_AGE,
        <urn:ddi:ie.cso:V_AGE:1.0.0> ;
    prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
    ddi2sdmx:sdmxType "Concept" .

ddi2sdmx:ddi_QuestionItem_Q_AGE a prov:Entity ;
    ddi2sdmx:byteEnd 1920 ;
    ddi2sdmx:byteStart 1607 ;
    ddi2sdmx:ddiId "Q_AGE" ;
    ddi2sdmx:ddiType "QuestionItem" ;
    ddi2sdmx:inFile ddi2sdmx:source_Ireland_LabourSurvey .
```

The dimension `AGE` itself derives from the variable only: the question gave
its concept's words, not its codes.

**The conversion and its agents.** The conversion is a `prov:Activity` with
its time, every setting used (as JSON), and the two agents responsible for it:
the agency and the software:

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
ddi2sdmx:conversion_activity a prov:Activity ;
    prov:endedAtTime "2026-10-27T12:00:00+00:00"^^xsd:dateTime ;
    prov:startedAtTime "2026-10-27T12:00:00+00:00"^^xsd:dateTime ;
    prov:wasAssociatedWith ddi2sdmx:agent_IE_CSO,
        ddi2sdmx:software_ddi2sdmx ;
    ddi2sdmx:lineageRoot "c11692b6e1d2a5b3..." ;
    ddi2sdmx:settings "{\"agency\": \"IE_CSO\", ... \"dimensions\": [\"SEX\", \"REGION\"], ...}" ;
    ddi2sdmx:toolVersion "..." .

ddi2sdmx:agent_IE_CSO a prov:Agent,
        prov:Organization .

ddi2sdmx:software_ddi2sdmx a prov:SoftwareAgent ;
    prov:value "ddi2sdmx ..." .
```

`ddi2sdmx:lineageRoot` is one hash over the inputs, the settings, each
artefact and the output: two conversions with the same root had the same
inputs, settings and output.

The file also holds `ddi2sdmx:sdmx_output`, the SDMX message, with one
`prov:hadMember` per artefact, and one summary entity per DDI variable and
codelist (`ddi2sdmx:variable_V_SEX`, `ddi2sdmx:codelist_CL_SEX`...).

The properties to remember:

| Property | On | Says |
| --- | --- | --- |
| `prov:wasDerivedFrom` | an SDMX artefact | the DDI object it was made from |
| `ddi2sdmx:sdmxType` | an SDMX artefact | `Codelist`, `Code`, `Concept`, `Dimension`, `DataAttribute`... |
| `ddi2sdmx:ddiType`, `ddi2sdmx:ddiId` | a DDI object | its kind and its ID in the file |
| `ddi2sdmx:inFile`, `ddi2sdmx:line` | a DDI object | the file and line it is on |
| `ddi2sdmx:byteStart`, `ddi2sdmx:byteEnd` | a DDI object | its exact place in the file, in bytes |
| `ddi2sdmx:sha256`, `ddi2sdmx:blake3` | an input file | the hashes of its content |
| `prov:startedAtTime`, `ddi2sdmx:settings` | the conversion | when, and with which settings |
| `prov:wasAssociatedWith` | the conversion | the agency and the software |

The same statements for `SEX`, as a picture. Entities are yellow, the
conversion is blue and its agents are orange, the colours the PROV standard
uses:

```mermaid
--8<-- "docs/figures/en/lfs-provenance.mmd"
```

[Provenance](../guide/provenance.md) describes every part.

---

## 4. Read it from Python

`rdflib`, which `ddi2sdmx` installs, reads Turtle and JSON-LD into a
`Graph`. `graph.value(subject, property)` returns the value of one statement.
Find where `CL_EDUCATION_LEVEL` came from:

```python
from rdflib import Graph, Namespace, URIRef

PROV = Namespace("http://www.w3.org/ns/prov#")
DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

graph = Graph()
graph.parse("LFS_prov.ttl")

codelist = URIRef(
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
)
ddi = graph.value(codelist, PROV.wasDerivedFrom)
source = graph.value(ddi, DDI2SDMX.inFile)
print(ddi)
print(graph.value(ddi, DDI2SDMX.ddiId), "in", graph.value(source, PROV.value),
      "line", graph.value(ddi, DDI2SDMX.line))
```

Expected output:

```text
urn:ddi:ie.cso:CL_EDLEVEL:1.0.0
CL_EDLEVEL in LFS.xml line 175
```

The byte range cuts the DDI element out of the file. It counts bytes, not
characters, so open the file in binary mode (`"rb"`):

```python
start = graph.value(ddi, DDI2SDMX.byteStart).toPython()
end = graph.value(ddi, DDI2SDMX.byteEnd).toPython()
with open("LFS.xml", "rb") as file:
    element = file.read()[start:end].decode("utf-8")
lines = element.splitlines()
print(lines[0])
print(lines[1].strip())
print(lines[-1].strip())
```

Expected output:

```text
<l:CodeList>
<r:Agency>ie.cso</r:Agency><r:ID>CL_EDLEVEL</r:ID><r:Version>1.0.0</r:Version>
</l:CodeList>
```

Check that the `LFS.xml` in your folder is the copy the conversion read, by
comparing its SHA-256 with the one recorded:

```python
import hashlib

with open("LFS.xml", "rb") as file:
    actual = hashlib.sha256(file.read()).hexdigest()
print(actual == str(graph.value(source, DDI2SDMX.sha256)))
```

Expected output:

```text
True
```

The conversion's time, settings and agents are on the one `prov:Activity`:

```python
import json

from rdflib.namespace import RDF

activity = graph.value(predicate=RDF.type, object=PROV.Activity)
print(graph.value(activity, PROV.startedAtTime))
settings = json.loads(graph.value(activity, DDI2SDMX.settings))
print(settings["dimensions"], settings["questionnaire"])
for agent in sorted(graph.objects(activity, PROV.wasAssociatedWith)):
    print(agent)
```

Expected output:

```text
2026-10-27T12:00:00+00:00
['SEX', 'REGION'] Ireland_LabourSurvey.xml
https://ddi2sdmx.example.org/prov#agent_IE_CSO
https://ddi2sdmx.example.org/prov#software_ddi2sdmx
```

From `convert()`, give `output_prov=` and the graph is also in
`result.prov_graph`, already loaded:

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",
    agency_id="IE_CSO",
    dimensions=["SEX", "REGION"],
    output_sdmx="LFS_DSD.xml",
    output_prov="LFS_prov.ttl",
)
print(len(result.prov_graph) == len(graph))
```

Expected output:

```text
True
```

The [provenance reference](../reference/api/provenance.md) documents the
functions that build the graph.

---

## 5. Many conversions: `prov load` and `prov trace`

One provenance file answers questions about one conversion. An office runs
many: every survey, every wave, every year. `ddi2sdmx prov` keeps their
provenance in one store, an Oxigraph database in a folder you name with
`--db`, so that you can ask about all of them at once. It needs the `sparql`
extra ([Module 2](module-02-install.md)).

`prov load` adds provenance files, Turtle or JSON-LD, to the store. The
folder is created if it does not exist:

<!-- docs-test: needs pyoxigraph -->

```console
$ ddi2sdmx prov load --db prov_db LFS_prov.ttl
file:///LFS_prov.ttl
```

Each file is kept as a *named graph* of its own, named after the file:
`file:///LFS_prov.ttl`. Load a file of the same name again and it replaces
the old graph, so give each conversion's provenance file its own name.

`prov trace` answers the user's question: which DDI item became this SDMX
item, in which file, on which line and bytes?

```console
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
CodeList CL_EDLEVEL  LFS.xml:175 bytes 13629-15274  in file:///LFS_prov.ttl
```

Each line gives the DDI item's kind and ID, its file and line, its byte range,
and the provenance file (the conversion) that says so. Now the code `03` of
`CL_REGION`:

```console
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Code=IE_CSO:CL_REGION(1.0.0).03"
Code CL_REGION/03  LFS.xml:166 bytes 11852-12134  in file:///LFS_prov.ttl
```

The DDI ID of a code is its codelist's ID and its value, as SDMX names it.
The code's own ID, `C_REGION_03`, is in its DDI URN, and the byte range is
its `<l:Code>` element on line 166.

The URN must match exactly, agency and version included. A URN that no
conversion made exits with code 1:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(2.0.0)"
No provenance for urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(2.0.0).
```

The store becomes useful with more than one conversion. Convert the two waves
of `Survey_series.xml`, each with its own provenance file, and load both:

```bash
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --output-sdmx series_2024.xml \
    --output-prov series_2024_prov.ttl
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --output-sdmx series_2025.xml \
    --output-prov series_2025_prov.ttl
```

```console
$ ddi2sdmx prov load --db prov_db series_2024_prov.ttl series_2025_prov.ttl
file:///series_2024_prov.ttl
file:///series_2025_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_SEX(1.0.0)"
CodeList cl-sex  Survey_series.xml:34 bytes 3799-4528  in file:///series_2024_prov.ttl
CodeList cl-sex  Survey_series.xml:34 bytes 3799-4528  in file:///series_2025_prov.ttl
```

Both waves' conversions wrote `CL_SEX`, from the same DDI codelist at the same
bytes: one line per conversion.

---

## 6. Any question: `prov query`

`prov trace` goes one way, from an SDMX item to its DDI source. For any other
question, `prov query` runs a SPARQL query, the query language of RDF, over
every graph in the store. The prefixes `prov:` and `ddi2sdmx:` are already
defined. A SELECT query prints one line per answer, its values separated by
tabs.

Which input files did each conversion read? `GRAPH ?graph { ... }` matches
inside each graph, and says which one:

```console
$ ddi2sdmx prov query --db prov_db \
    "SELECT ?graph ?file WHERE { \
       GRAPH ?graph { ?source prov:value ?file ; ddi2sdmx:sha256 ?hash } \
     } ORDER BY ?graph ?file"
file:///LFS_prov.ttl            Ireland_LabourSurvey.xml
file:///LFS_prov.ttl            LFS.xml
file:///series_2024_prov.ttl    Survey_series.xml
file:///series_2025_prov.ttl    Survey_series.xml
```

A query can also go the other way, from DDI to SDMX. The survey team plans to
correct the codelist `cl-sex` in `Survey_series.xml`: which published items,
in which conversions, came from it or from its codes?

```console
$ ddi2sdmx prov query --db prov_db \
    "SELECT ?graph ?sdmx WHERE { \
       GRAPH ?graph { ?sdmx prov:wasDerivedFrom/ddi2sdmx:ddiId ?id } \
       FILTER(STRSTARTS(?id, 'cl-sex')) \
     } ORDER BY ?graph ?sdmx"
file:///series_2024_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).1
file:///series_2024_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).2
file:///series_2024_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_SEX(1.0.0)
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).1
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).2
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_SEX(1.0.0)
```

`prov:wasDerivedFrom/ddi2sdmx:ddiId` follows two properties in a row: from
the SDMX item to its DDI source, then to that source's ID. The `LFS.xml`
codelist is `CL_SEX`, in capitals and with an underscore, so it does not
match.

An ASK query answers yes or no. Did any conversion read a file named
`Ireland_LabourSurvey.xml`?

```console
$ ddi2sdmx prov query --db prov_db \
    "ASK { ?source prov:value 'Ireland_LabourSurvey.xml' ; ddi2sdmx:sha256 ?hash }"
yes
```

`--json` prints the answer as JSON instead, for a script:

```console
$ ddi2sdmx prov query --db prov_db --json \
    "ASK { ?source prov:value 'Ireland_LabourSurvey.xml' ; ddi2sdmx:sha256 ?hash }"
true
```

Write the query in double quotes and the SPARQL strings in single quotes, as
here: the shell then joins the lines that end in `\`. Queries stay on your
computer: a query with `SERVICE`, which would fetch data from elsewhere, is
refused. The [command-line reference](../reference/cli.md#ddi2sdmx-prov)
lists the options.

---

## Exercises

!!! example "Scenario"
    The Central Statistics Office publishes the Labour Force Survey
    structures, owned by `IE_CSO`. Its quality unit audits the release: it
    asks where each published codelist and dimension came from, and whether
    the `LFS.xml` in the archive is the copy that was converted. Later, the
    team that runs the survey series asks which published items a correction
    to its DDI file will touch.

**Exercise 1 (O1, O2).** Convert `LFS.xml` with `EMPLOYMENT_STATUS` and `SEX`
as dimensions, owned by `IE_CSO`, with the questions, to `LFS_EMP.xml`, and
write its provenance to `LFS_EMP_prov.ttl`. In the provenance file, find the
DDI variable the `EMPLOYMENT_STATUS` dimension came from: its URN, its line
and its byte range.

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
        --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
        --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.ttl --validate
    SDMX validation passed.

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 5
    Codelists      : 4
    Dimensions     : 2
    Attributes     : 3
    Questions linked: 3
    ```

    In `LFS_EMP_prov.ttl`, the dimension points at its DDI variable, and the
    variable's entity gives its place in `LFS.xml`:

    <!-- docs-test: excerpt LFS_EMP_prov.ttl -->

    ```turtle
    <urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).EMPLOYMENT_STATUS> a prov:Entity ;
        prov:wasDerivedFrom <urn:ddi:ie.cso:V_EMPSTAT:1.0.0> ;
        prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
        ddi2sdmx:sdmxType "Dimension" .

    <urn:ddi:ie.cso:V_EMPSTAT:1.0.0> a prov:Entity ;
        ddi2sdmx:byteEnd 3186 ;
        ddi2sdmx:byteStart 2525 ;
        ddi2sdmx:ddiId "V_EMPSTAT" ;
        ddi2sdmx:ddiType "Variable" ;
        ddi2sdmx:inFile ddi2sdmx:source_LFS ;
        ddi2sdmx:line 38 .
    ```

    The variable is `urn:ddi:ie.cso:V_EMPSTAT:1.0.0`, on line 38 of `LFS.xml`,
    bytes 2525 to 3186. The DSD is still called `LFS`: its ID comes from the
    input file's name, not the output's.

**Exercise 2 (O1, O3).** Write the provenance of Exercise 1 again, as JSON-LD
in `LFS_EMP_prov.jsonld`. From Python, load both files and check that they
hold the same graph (`rdflib.compare.isomorphic`).

??? success "Answer"
    ```console
    $ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
        --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
        --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.jsonld
    ...
    ```

    ```python
    from rdflib import Graph
    from rdflib.compare import isomorphic

    turtle = Graph().parse("LFS_EMP_prov.ttl")
    jsonld = Graph().parse("LFS_EMP_prov.jsonld")
    print(len(turtle) == len(jsonld), isomorphic(turtle, jsonld))
    ```

    Expected output:

    ```text
    True True
    ```

    The two files are two spellings of the same statements: the `.jsonld`
    name is the only difference.

**Exercise 3 (O2, O3).** The quality unit sends you the `LFS.xml` from its
archive and asks two things about `LFS_EMP_prov.ttl`: is this the copy that
was converted, and on which line of it is each code of `CL_SEX`? Answer from
Python.

??? success "Answer"
    ```python
    import hashlib

    from rdflib import Graph, Literal, Namespace

    PROV = Namespace("http://www.w3.org/ns/prov#")
    DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

    graph = Graph().parse("LFS_EMP_prov.ttl")
    source = graph.value(predicate=PROV.value, object=Literal("LFS.xml"))
    with open("LFS.xml", "rb") as file:
        archived = hashlib.sha256(file.read()).hexdigest()
    print(archived == str(graph.value(source, DDI2SDMX.sha256)))

    for code in sorted(graph.subjects(DDI2SDMX.sdmxType, Literal("Code"))):
        if "CL_SEX(1.0.0)." in code:
            ddi = graph.value(code, PROV.wasDerivedFrom)
            print(code.split(".")[-1], graph.value(ddi, DDI2SDMX.ddiId),
                  "line", graph.value(ddi, DDI2SDMX.line))
    ```

    Expected output:

    ```text
    True
    1 CL_SEX/1 line 156
    2 CL_SEX/2 line 157
    ```

    The SHA-256 matches, so it is the same file, to the byte. Codes `1` and
    `2` are on lines 156 and 157.

**Exercise 4 (O4).** Load `LFS_EMP_prov.ttl` into the store `prov_db`. Then
trace `IE_CSO`'s `CL_SEX` and the code `N` of `EXAMPLE`'s `CL_REGION`. Why
does the first give two lines and the second only one?

??? success "Answer"
    ```console
    $ ddi2sdmx prov load --db prov_db LFS_EMP_prov.ttl
    file:///LFS_EMP_prov.ttl
    $ ddi2sdmx prov trace --db prov_db \
        "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)"
    CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_EMP_prov.ttl
    CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_prov.ttl
    $ ddi2sdmx prov trace --db prov_db \
        "urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N"
    Code cl-region/N  Survey_series.xml:37 bytes 4755-5020  in file:///series_2025_prov.ttl
    ```

    Two conversions of `LFS.xml` are in the store, and both wrote `CL_SEX`.
    Only the 2025 wave of `Survey_series.xml` has a region, so only its
    conversion wrote `CL_REGION`. The codes in `Survey_series.xml` have IDs
    of their own, so they get a byte range.

**Exercise 5 (O5).** The survey team will correct the codelist `cl-region` in
`Survey_series.xml`. Write a query that lists the published items, with
their conversion, that came from it or from its codes. Does the 2024 release
need to change?

??? success "Answer"
    ```console
    $ ddi2sdmx prov query --db prov_db \
        "SELECT ?graph ?sdmx WHERE { \
           GRAPH ?graph { ?sdmx prov:wasDerivedFrom/ddi2sdmx:ddiId ?id } \
           FILTER(STRSTARTS(?id, 'cl-region')) \
         } ORDER BY ?graph ?sdmx"
    file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N
    file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).S
    file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_REGION(1.0.0)
    ```

    Three items, all in the 2025 conversion: the codelist and its two codes.
    The 2024 release has no region and does not change.

---

## Quiz

???+ question "Question 1 (O1): A user asks which DDI codelist the published `CL_EDUCATION_LEVEL` came from. Where is the answer?"
    **A.** In the DSD: each codelist keeps its DDI ID.

    **B.** In the provenance file, written with `--output-prov`.

    **C.** In the conversion summary.

    **D.** Nowhere: the DDI ID is lost in the conversion.

    ??? success "Answer"
        **B.** The DSD has only SDMX IDs. The provenance file links
        `CL_EDUCATION_LEVEL` to the DDI codelist `CL_EDLEVEL`, with its line
        and bytes in `LFS.xml`.

???+ question "Question 2 (O1): You run `convert` with `--output-prov LFS_prov.jsonld`. What is written?"
    **A.** Turtle, whatever the name.

    **B.** SDMX-JSON.

    **C.** JSON-LD: the `.jsonld` name chooses it.

    **D.** Nothing: JSON-LD needs `--format`.

    ??? success "Answer"
        **C.** A name ending in `.jsonld` gives JSON-LD; a name ending in
        `.ttl` gives Turtle. `--format` chooses the SDMX output's format, not
        the provenance's.

???+ question "Question 3 (O2): In the provenance graph, what does `prov:wasDerivedFrom` link an SDMX dimension to?"
    **A.** The DDI variable it was made from, named by its DDI URN.

    **B.** The registry it will be published to.

    **C.** The SDMX codelist it uses.

    **D.** The next version of the DSD.

    ??? success "Answer"
        **A.** Every SDMX artefact points at the DDI object it was made from.
        A dimension or an attribute points at its variable (or at each
        variable, when several were merged).

???+ question "Question 4 (O2): Why does the provenance record two hashes of each input file, but not its path?"
    **A.** The path is in the settings instead.

    **B.** The hashes prove which copy of the file was read, wherever it is;
    a path would only say where it sat on one computer.

    **C.** Paths cannot be written in RDF.

    **D.** The hashes let `ddi2sdmx` download the file again.

    ??? success "Answer"
        **B.** A changed byte changes the hashes, so they identify the
        content. The provenance records the file's name only, never its
        path.

???+ question "Question 5 (O3): You cut a DDI element out of `Survey_series.xml` with its `byteStart` and `byteEnd`, but the text is shifted by a few characters. What went wrong?"
    **A.** The byte range counts lines, not bytes.

    **B.** You opened the file in text mode: the range counts bytes, so open
    it with `rb`.

    **C.** rdflib rounds the numbers.

    **D.** The range is only right in JSON-LD files.

    ??? success "Answer"
        **B.** In text mode, Python counts characters, and a character such
        as the `ê` of `Enquête` takes two bytes in UTF-8. Read the file in
        binary mode, slice, then decode.

???+ question "Question 6 (O4): `prov trace` prints two lines for the same SDMX URN. Why?"
    **A.** The URN is wrong.

    **B.** The item came from two DDI files at once.

    **C.** Two provenance files in the store, so two conversions, made that
    item; each line names its graph.

    **D.** The store holds the same file twice; load it again to fix it.

    ??? success "Answer"
        **C.** One line per graph that mentions the item. Loading a file of
        the same name replaces its graph, so the store never holds one file
        twice.

???+ question "Question 7 (O5): You want each answer of a `prov query` to say which conversion it came from. What do you add to the query?"
    **A.** `--json`

    **B.** `GRAPH ?graph { ... }` around the pattern, and `?graph` in the
    SELECT.

    **C.** `SERVICE`

    **D.** Nothing: every answer already names its file.

    ??? success "Answer"
        **B.** Each provenance file is a named graph; `GRAPH ?graph` binds its
        name. `SERVICE` is refused: queries stay local.

---

## Check yourself

- [ ] I can write a provenance file with `convert --output-prov`, as Turtle
  or JSON-LD, and say what it answers that the DSD cannot. (O1)
- [ ] I can find, in a provenance graph, the DDI object an SDMX artefact came
  from, the input file's hashes, and the conversion's time, settings and
  agents. (O2)
- [ ] I can load a provenance file with rdflib and answer the same questions
  from Python. (O3)
- [ ] I can keep many conversions' provenance with `prov load` and trace an
  SDMX item with `prov trace`. (O4)
- [ ] I can ask a question of every conversion at once with `prov query`.
  (O5)

---

!!! tip "Instructor notes"
    - **Start from the question.** Before any command, ask the room where the
      published `CL_EDUCATION_LEVEL` came from, and let them search `LFS.xml`
      for it. They will not find it. Then run section 2 and trace it.
    - **Show the bytes.** After section 4, open `LFS.xml` in an editor that
      shows the cursor's byte offset, or run the Python slice, so learners
      see that the range is the whole `<l:CodeList>` element.
    - **Common mistake:** a URN typed by hand, with the wrong agency or
      version, gives `No provenance for ...` and exit code 1. Copy URNs from
      the provenance file or the SDMX output.
    - **Common mistake:** learners write a multi-line query in single
      quotes, with `\` at the end of each line. The shell keeps the
      backslashes inside single quotes, and the command stops with
      `Not a valid SPARQL query`. Use double quotes around the query and
      single quotes for SPARQL strings.
    - **Common mistake:** two conversions write `prov.ttl` in different
      folders, and loading the second replaces the first in the store: the
      graph is named after the file name. Name each provenance file after its
      conversion.
    - **Common mistake:** without the `sparql` extra, `prov` commands stop
      with `The SPARQL store needs pyoxigraph: pip install
      'ddi2sdmx[sparql]'.` The provenance file itself needs no extra.
    - **Discussion:** what would your own auditors ask? Collect the
      questions and sort them into those `prov trace` answers and those that
      need `prov query`.
    - **Extension activity:** `LFS_prov.ttl` and `LFS_EMP_prov.ttl` both
      describe a DSD named `IE_CSO:LFS(1.0.0)`, with different dimensions.
      Fast finishers can write a query that lists the dimensions of each
      conversion (`ddi2sdmx:sdmxType 'Dimension'`) and spot the clash: two
      different structures under one URN, which a registry cannot hold side
      by side. [Module 10](module-10-store.md) keeps each release in a store,
      with its history.
