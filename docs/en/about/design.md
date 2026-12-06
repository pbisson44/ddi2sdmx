# Original design

!!! info "Kept for the record"

    This is the specification `ddi2sdmx` was first built from, as written.
    The package has grown well beyond it; for how it works today, see
    [How the mapping works](../concepts/mapping.md). Its code samples are
    kept up to date with the package: they run as shown, or quote its
    files. The text around them is as first written.

<!-- docs-test: given my_survey.xml tests/data/household_survey.xml -->

## Task: build the `ddi2sdmx` Python package

### What this package does

`ddi2sdmx` takes a DDI-L metadata file and turns it into an SDMX Data
Structure Definition (DSD). It can also write a PROV-O provenance file that
records where every piece of metadata came from.

The most important design rule: **it must be dead simple to use.** A new
user should be able to install it and get output in under two minutes,
without reading the docs first. The CLI and the Python API should both feel
obvious.

---

### Guiding principles

1. **One function does the job.** `convert()` is the only thing most users
   will ever need. Every parameter except the input file has a sensible
   default.
2. **Errors say what went wrong in plain language.** No raw Python
   tracebacks for user mistakes. Catch common problems (file not found,
   unrecognised DDI version, missing required field) and print a clear
   one-line message.
3. **PROV-O is opt-in.** Omitting `--output-prov` / `output_prov=None`
   silently skips provenance. No warning, no flag needed.
4. **`sdmx1` is never required.** Validation is a bonus feature for users
   who want it. The core convert path uses only `lxml`, `rdflib`, and
   `click`.
5. **All docstrings are grade 10 reading level.** Short sentences. No
   unexplained acronyms. Every public function has a one-line summary, a
   brief "what it does" paragraph, and a working example.

---

### Package structure

<!-- docs-test: skip the package layout as first planned; the current one is in the developer guide -->

```text
ddi2sdmx/
├── pyproject.toml
├── README.md
├── CHANGELOG.md
├── src/
│   └── ddi2sdmx/
│       ├── __init__.py          # public API: convert(), MetadataIndex
│       ├── _version.py          # single version string, used by pyproject.toml
│       ├── constants.py         # all namespace URIs and SDMX URIs in one place
│       ├── exceptions.py        # Ddi2SdmxError
│       ├── cli.py               # ddi2sdmx convert / ddi2sdmx demo
│       ├── parser/
│       │   ├── __init__.py
│       │   ├── detect.py        # figures out DDI-L version (3.1 / 3.2 / 3.3)
│       │   ├── fragments.py     # streams Fragment elements from XML
│       │   ├── physical.py      # reads PhysicalInstance + DataRelationship
│       │   ├── variable.py      # reads Variable, CodeList, Category
│       │   └── question.py      # reads QuestionItem
│       ├── transform/
│       │   ├── __init__.py
│       │   ├── sdmx_builder.py  # builds the SDMX 3.0 XML output
│       │   └── id_utils.py      # cleans names into valid SDMX IDs
│       ├── provenance/
│       │   ├── __init__.py
│       │   └── prov_builder.py  # builds the PROV-O RDF graph
│       ├── search/
│       │   ├── __init__.py
│       │   ├── index.py         # MetadataIndex: search, diff, codelist ranking
│       │   └── themes.py        # CONCEPT_THEMES dict (importable + extendable)
│       └── examples/
│           ├── __init__.py
│           ├── lfs/
│           │   ├── LFS.xml
│           │   └── Ireland_LabourSurvey.xml
│           └── run_lfs_demo.py  # calls convert() with the bundled LFS files
└── tests/
    ├── conftest.py
    ├── test_detect.py
    ├── test_parser.py
    ├── test_sdmx_builder.py
    ├── test_prov_builder.py
    ├── test_cli.py
    ├── test_search.py
    └── test_errors.py
```

---

### `pyproject.toml`

- Build backend: **`hatchling`**
- Package name: `ddi2sdmx`
- Minimum Python: **3.11**
- Version sourced from `src/ddi2sdmx/_version.py`

<!-- docs-test: excerpt pyproject.toml -->

```toml
[build-system]
...
build-backend = "hatchling.build"

[project]
name = "ddi2sdmx"
dynamic = ["version"]
...
requires-python = ">=3.11"
...
dependencies = [
  "lxml>=4.9",
  "rdflib>=6.0",
  "click>=8.0",
  "pydantic>=2.6",
  "blake3>=0.4",
  "jsonschema>=4.18",
]

[project.optional-dependencies]
validate = ["sdmx1>=2.26"]
...

[project.scripts]
ddi2sdmx = "ddi2sdmx.cli:main"

[tool.hatch.version]
path = "src/ddi2sdmx/_version.py"
```

---

### Public API (`__init__.py`)

#### `convert()` — the main function

This is the one function most users will call. **Every parameter except
`physical_path` has a default.**

```python
from ddi2sdmx import convert

# Minimal — just give it a file, get SDMX bytes back
result = convert("my_survey.xml")

# Save to a file
result = convert("my_survey.xml", output_sdmx="my_survey_DSD.xml")

# With provenance
result = convert(
    "my_survey.xml",
    output_sdmx="my_survey_DSD.xml",
    output_prov="my_survey_prov.ttl",
)

# More options (the API reference lists them all)
result = convert(
    physical_path="LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",  # optional second file
    agency_id="IE_CSO",          # default: the agency the DDI file names
    dsd_id="DSD_LFS_2020",       # default: the wave title, or the file name
    output_sdmx="LFS_DSD.xml",   # None → return bytes only, no file written
    output_prov="LFS_prov.ttl",  # None (default) → skip PROV-O entirely
    lang="en",                   # default "en"; a list for several
    study_urn=None,              # optional URN embedded as annotation
    validate=False,              # True → check against the official schema
)

# What you get back
result.sdmx_bytes   # bytes  — the SDMX XML, always present
result.prov_graph   # rdflib.Graph | None
result.stats        # ConversionStats dataclass
print(result.stats) # prints a human-readable summary
```

`ConversionStats` fields: `n_variables`, `n_codelists`, `n_dimensions`,
`n_attributes`, `n_questions_linked`, `ddi_version`, `quarters`.

#### `MetadataIndex` — search and discovery

```python
from ddi2sdmx import MetadataIndex

idx = MetadataIndex("LFS.xml")
idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")

idx.search("employment status")          # free-text search → scored list
idx.concept_discovery("unemployment")   # keyword-theme search
idx.quarter_diff("Q1 2020", "Q4 2020")  # what variables changed between quarters
idx.codelist_reuse_ranking()            # which codelists are used most
```

Both `convert` and `MetadataIndex` must accept `str` or `pathlib.Path` for
all file arguments. Coerce internally with `Path(x)`.

---

### CLI (`cli.py`)

Use **Click**. Two sub-commands: `convert` and `demo`.

#### `ddi2sdmx convert`

The only required flag is `--physical`.

```bash
# Simplest — prints SDMX XML to stdout
ddi2sdmx convert --physical my_survey.xml

# Save to a file
ddi2sdmx convert --physical my_survey.xml --output-sdmx my_survey_DSD.xml

# With provenance
ddi2sdmx convert --physical my_survey.xml \
    --output-sdmx my_survey_DSD.xml \
    --output-prov my_survey_prov.ttl

# More options
ddi2sdmx convert \
    --physical      LFS.xml \
    --questionnaire Ireland_LabourSurvey.xml \
    --agency        IE_CSO \
    --dsd-id        DSD_LFS_2020 \
    --output-sdmx   LFS_DSD.xml \
    --output-prov   LFS_provenance.ttl \
    --lang          en \
    --study-urn     "urn:ddi:ie.cso:PI_LFS_2020:1" \
    --validate
```

Rules:
- If `--output-sdmx` is omitted, write SDMX XML to **stdout**.
- If `--output-prov` is omitted, skip PROV-O with no message.
- Print a short stats summary to **stderr** so it does not pollute piped
  output. Match the style of the existing demo script console output.
- If `--validate` is passed and `sdmx1` is not installed, print one
  warning line to stderr and continue without failing.

#### `ddi2sdmx demo`

Runs the bundled Ireland LFS example. Writes output to the current
working directory. No flags needed.

```bash
ddi2sdmx demo
# Writes: LFS_DSD.xml, LFS_provenance.ttl
# Prints where it wrote them and a summary of the conversion
```

This is the "try it in 30 seconds" command. It must work immediately after
`pip install ddi2sdmx` with no other setup.

---

### Error handling

Define `Ddi2SdmxError(message: str)` in `ddi2sdmx.exceptions`. Export it
from `ddi2sdmx.__init__`.

Catch these situations and raise `Ddi2SdmxError` with the exact messages
below. Never let a raw `lxml` exception or `KeyError` reach the user for a
user-caused problem.

| Situation | Message |
|-----------|---------|
| Input file not found | `"File not found: {path}"` |
| File is not valid XML | `"Could not parse {path} — is it a valid XML file?"` |
| DDI version not recognised | `"Unrecognised DDI-L version in {path}. ddi2sdmx reads DDI-Lifecycle 3.1, 3.2 and 3.3, and DDI-Codebook 2.5 and 2.6."` |
| Another standard (SDMX-ML, DDI-L 3.0, …) | `"{path} is SDMX-ML, not a DDI file ddi2sdmx reads. It reads …"` |
| No PhysicalInstance found | `"No PhysicalInstance elements found in {path}. Is this a DDI-L FragmentInstance file?"` |
| `sdmx1` not installed but `--validate` used | `"Validation skipped — install sdmx1 with: pip install 'ddi2sdmx[validate]'"` |

The CLI must catch `Ddi2SdmxError`, print the message to stderr, and exit
with code 1. It must not print a Python traceback.

---

### DDI-L version detection (`parser/detect.py`)

Write `detect_ddi_version(path: Path) -> str`:

1. Open the file with `iterparse`, stop after the first `Fragment` element.
2. Read namespace URIs from child element tags.
3. Return `"3.1"`, `"3.2"`, or `"3.3"`.
4. Raise `Ddi2SdmxError` with the plain-language message above if
   unrecognised.

Build `NS_MAP: dict[str, dict[str, str]]` keyed by version string so all
downstream code can do `NS_MAP[version]["lp"]` instead of hard-coding `3_3`.

| Version | `r:` namespace |
|---------|---------------|
| 3.1 | `ddi:reusable:3_1` |
| 3.2 | `ddi:reusable:3_2` |
| 3.3 | `ddi:reusable:3_3` |

All other sub-namespaces (`lp`, `pi`, `dc`, `inst`) follow the same
version-suffix pattern.

---

### Parser layer (`parser/`)

Generalise the existing parsing logic so it works with any DDI-L file.

- All parse functions accept `ns: dict[str, str]` built from the detected
  version. No hard-coded `_NS` module-level dicts.
- `parse_physical_instance(path, ns)` — replaces `parse_lfs()`
- `parse_questionnaire(path, ns, needed_q_ids)` — replaces
  `parse_ireland_survey()`
- Each returns the same plain dataclasses as in the demo scripts.

`fragments.py` exposes (now named `iter_objects`, as it reads both the
`FragmentInstance` and the nested `DDIInstance` layouts):

<!-- docs-test: excerpt src/ddi2sdmx/parser/fragments.py -->

```python
def iter_objects(
    path: Path,
    ns: dict[str, str],
    types: Iterable[str],
) -> Iterator[tuple[str, etree._Element]]:
    """Yield every DDI-L object of the given types, wherever it sits.
    ...
    """
```

---

### Transform layer (`transform/sdmx_builder.py`)

Lift `build_sdmx_xml()` and make it generic:

- Accept `agency_id`, `dsd_id`, `cs_id`, `artefact_version`, `lang` as
  parameters with sensible defaults (see Migration notes).
- Accept `study_urn: str | None = None`.
- SDMX namespace URIs stay as module-level constants in `constants.py`.
- Return `bytes` (UTF-8 XML).

---

### Provenance layer (`provenance/prov_builder.py`)

Lift `build_provenance()` and make it generic:

- Accept `agency_id` and `base_uri` (default:
  `https://ddi2sdmx.example.org/prov#`).
- Accept `source_paths: list[Path]` instead of two named path arguments,
  so files with more than two source files work.
- Return `rdflib.Graph`.

---

### Search layer (`search/`)

Rename `LFSMetadataIndex` → `MetadataIndex`. Constructor:

<!-- docs-test: excerpt src/ddi2sdmx/search/index.py -->

```python
class MetadataIndex:
    ...
    def __init__(
        self,
        physical_path: Path | str,
        questionnaire_path: Path | str | None = None,
    ) -> None:
```

Keep all four methods unchanged: `search`, `concept_discovery`,
`quarter_diff`, `codelist_reuse_ranking`.

Move `CONCEPT_THEMES` to `ddi2sdmx.search.themes` so users can import
and extend it:

```python
from ddi2sdmx.search.themes import CONCEPT_THEMES
CONCEPT_THEMES["my_topic"] = ["keyword1", "keyword2"]
```

---

### Validation flag behaviour

When `validate=True` / `--validate`:

1. Try `import sdmx`. If it fails, emit the plain-language warning and
   return without error.
2. If available, call `sdmx.read_sdmx(output_path)` and report success or
   the first error line.

Never import `sdmx1` at module load time. Always gate behind
`try/except ImportError`.

---

### Docstring standard

Every public function, class, and method needs a docstring. Use this format:

<!-- docs-test: excerpt src/ddi2sdmx/__init__.py -->

```python
def convert(
    physical_path: Path | str,
    questionnaire_path: Path | str | None = None,
    agency_id: str = "AGENCY",
    ...
) -> ConversionResult:
    """Turn a DDI-L file into an SDMX Data Structure Definition.

    Reads the DDI-L PhysicalInstance file you give it, figures out
    which variables and codelists it contains, and writes an SDMX 3.0
    DSD (Data Structure Definition). You can also get a PROV-O
    provenance file that records where every piece of metadata came
    from.

    Args:
        physical_path: Path to the DDI-L XML file (FragmentInstance or
            DDIInstance, DDI-L 3.1, 3.2 or 3.3).
        questionnaire_path: Optional second file with QuestionItems.
            Adds question text to the SDMX concept descriptions.
        ...

    Returns:
        A :class:`ConversionResult` with ``sdmx_bytes``,
        ``prov_graph``, and ``stats``.

    Raises:
        Ddi2SdmxError: If the file is missing, not valid XML, uses an
            unsupported DDI-L version, names an unknown dimension or
            wave, or fails validation.

    Examples:
        >>> from ddi2sdmx import convert
        ...

    ---

    Transforme un fichier DDI-L en définition de structure de données
    SDMX.
    ...
    """
```

Rules for all docstrings:
- First line: one sentence, plain English, under 15 words.
- No unexplained acronyms. Write "SDMX (a standard for sharing statistical
  data)" the first time it appears in a docstring.
- Sentences should be 20 words or fewer.
- Args: one or two sentences each. Include a concrete example where helpful.

---

### Tests

Use **pytest**. Reference the bundled LFS files via `importlib.resources`.

| Test file | What to cover |
|-----------|--------------|
| `test_detect.py` | Returns correct version string from LFS.xml; raises `Ddi2SdmxError` on garbage input |
| `test_parser.py` | PhysicalInstance / Variable / CodeList counts match known values from the demo output |
| `test_sdmx_builder.py` | Output is well-formed XML; contains `<str:Codelist`, `<str:DataStructure`, `<str:ConceptScheme`; roundtrip with sdmx1 if installed |
| `test_prov_builder.py` | Graph has > 0 triples; contains `prov:wasGeneratedBy` predicates |
| `test_cli.py` | `ddi2sdmx convert --physical ... --output-sdmx /tmp/out.xml` exits 0 and writes a non-empty file; `ddi2sdmx demo` exits 0 |
| `test_search.py` | `search("employment")` returns hits; `quarter_diff` returns dict with `only_in_q1`, `only_in_q2`, `in_both` keys |
| `test_errors.py` | Each row in the error table above triggers `Ddi2SdmxError` with the correct message |

---

### Code style

- Format with **ruff** (`ruff format`) and lint with `ruff check`.
- Type-annotate all public functions and method signatures.
- No module-level mutable state. Pass all config via function arguments.
- `_sdmx_id`, `_cl_id`, `_code_id` helpers live in `transform/id_utils.py`.
- All namespace URIs and SDMX URIs live in `ddi2sdmx.constants`.

---

### README.md

Write the README at grade 10 reading level. Short paragraphs. No walls of
text. A user who has never heard of DDI-L or SDMX should be able to run
the demo command after reading the first three sections.

Sections, in order:

1. **What it does** — two sentences. "ddi2sdmx reads a DDI-L metadata file
   and turns it into an SDMX Data Structure Definition (DSD). It can also
   record where every piece of metadata came from."
2. **Install** — `pip install ddi2sdmx`. One line.
3. **Try it now** — the `ddi2sdmx demo` command and its expected output.
4. **Convert your own file** — minimal CLI example first, then minimal
   Python example.
5. **All CLI options** — table with flag name and one-line description.
6. **Python API** — the `convert()` signature with a short annotated
   example.
7. **Search your metadata** — three-line `MetadataIndex` example.
8. **DDI-L version support** — table of 3.1 / 3.2 / 3.3.
9. **Optional validation** — `pip install 'ddi2sdmx[validate]'` and one
   sentence of explanation.
10. **Contributing** — `git clone`, `pip install -e '.[dev]'`, `pytest`.
    Four lines max.

---

### Migration notes (internal reference — do not include in package)

Module-level constants from the demo scripts become function parameters:

| Old constant | New parameter | Default |
|---|---|---|
| `AGENCY_ID` | `agency_id` | `"AGENCY"` |
| `DSD_ID` | `dsd_id` | stem of `physical_path` |
| `CS_ID` | `cs_id` | `f"CS_{dsd_id}"` |
| `VERSION` | `artefact_version` | `"1.0.0"` |
| `LANG` | `lang` | `"en"` |
| `STUDY_URN` | `study_urn` | `None` |
