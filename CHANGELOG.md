# Changelog / Journal des modifications

## [0.0.1] - 2026-12-06

### English

<!-- --8<-- [start:en-0-0-1] -->

**The first release on PyPI**, of `ddi2sdmx` and of its fast reader
`ddi2sdmx-core`. A preview, also numbered 0.0.1, was installed from GitHub
from May 2026: the notes below say what changed since, and the last part
lists what that preview did.

#### Fixed

- **The batch cache on Windows.** Two conversions that read the same file at
  once, in `batch` or `convert_many()` with a cache folder, could fail with
  "Could not parse FILE — is it a valid XML file?": Windows will not replace
  a cache entry that another worker has open. The entry already there is now
  kept, and an entry that cannot be opened is read again from the file.
- **The tests and the course pages on Windows.** Git on Windows wrote the
  files with CRLF line ends, which changed the byte ranges, hashes and sizes
  that the provenance and the course pages show: `.gitattributes` now keeps
  every file as it is stored. The tests name the encoding of every text file
  they read or write (a test checks it), skip the sandbox where it cannot
  run, keep Windows paths whole, and read every backslash as `/` when they
  compare a command's output with its page. Module 14 writes its entity
  bomb with `newline="\n"`, so the file has the same size everywhere.
- **Batch workers no longer fork.** On Linux, `batch` and `convert_many()`
  started their worker processes with `fork`, which can deadlock when the
  parent has other threads running (Python 3.12 and later warn about it).
  Workers now start fresh (`spawn`) on every system, as on Windows and
  macOS.
- **Every line of code in the documentation runs.** The tests used to run
  the commands of the course pages only. They now run every code block of
  every page, in English and French: the course, the guide, the concepts,
  the reference, the home page, the README and CONTRIBUTING. Each page runs
  in a folder holding the demo files, and what a page shows as a command's
  output, a Python result or a quoted file must be what ddi2sdmx writes. The
  registry examples run against a test registry. A block that cannot run in
  a test (an installation, a signature, a developer command) says why, and
  is still checked: its Python compiles, its `ddi2sdmx` options exist, its
  shell is valid. The examples in the docstrings run as doctests, on the
  demo files. Pages and docstrings that showed something else are fixed:
  module 9 gave a wrong BLAKE3 hash, `inspect_file()`'s example showed IDs
  where it printed names, the README showed an `inspect` output ddi2sdmx
  does not print, the design page named a function that no longer exists
  (`iter_fragments()`), and the home page's terminal left out a line of the
  demo's output. The examples that stand for your own survey
  (`my_survey.xml`) run on a small survey with one wave, labelled in English
  and French, so `--lang en --lang fr` gives French labels and no warning.
  `ddi2sdmx demo` names the files it writes (`LFS_DSD.xml`), as
  `--with-inputs` already did, rather than their full path, which differs
  from one reader to the next. The contributing guide lists the rules.
- **No warnings left in the tests.** The provenance store (`ddi2sdmx prov`,
  `ProvStore.load`) reads Turtle and JSON-LD with pyoxigraph, which holds
  the store, rather than through rdflib, whose JSON-LD reader uses a class
  rdflib itself has deprecated. The tests that expect a warning now check
  for it, and any other warning fails the test that raises it.
- **Versions missed a concept change.** `plan`, `apply` and `compare()` did
  not see a dimension or attribute that points at another concept, nor an
  added time dimension; both are now major. Concepts are compared without
  their version, so a scheme that only moves to a new version is not a
  change, and SDMX-ML 3.0 and 2.1 snapshots still agree. A role change reads
  `became an attribute (was a dimension)`.
- **One conversion, two lineages.** The provenance file and `store record`
  each built the lineage, with different settings, so their roots differed,
  and neither held the mapping rules, the `reuse_from` files or the
  `key_from` CSV. `convert()` now builds it once, with every input file
  (`ConversionResult.lineage()`), and `store lineage --check rules.toml`
  sees an edited rules file. Lineage roots recorded before this change
  differ from the ones recorded now.
- **Entities.** A DDI file whose DOCTYPE declares entities was read without
  them, so the text they stood for was lost without a warning. It is now
  refused with exit code 1, wherever a DDI file is read: `convert`,
  `inspect`, `search`, `batch`, `--questionnaire`, `--validate-input` and the
  sandbox. A DOCTYPE that only names an external DTD is still read; the DTD
  is never loaded. An entity bomb or loop that the XML library stops first
  (lxml 6.2 and later) gets the same message, not "is it a valid XML file?".
- **`--validate-input`** ended in a traceback when libxml2 failed inside the
  schema check; it is now a one-line error.
- **The sandbox** reported a crash at its memory cap as a bare signal;
  SIGSEGV, SIGABRT and SIGBUS now say the parser most likely hit its memory
  limit.
- **Signing.** A CI job without `id-token: write` got a Python traceback; it
  now gets `No identity to sign with`, with Sigstore's reason.
  `verify-signature` said `does not hold` for every failure, even when it had
  checked nothing; it now tells apart a trust root out of reach (checking
  needs the network), a file that is not a Sigstore bundle, and a signature
  that does not hold. `sign` checks every file before it signs any, so a
  missing file no longer leaves the files before it signed. `--bundle` has
  help, and the help of `--issuer` is in both languages.
- **Outputs.** An `output_sdmx` or `output_prov` that names an input file
  replaced it; it is now refused before anything is read. A missing output
  folder, or a write that fails, is a one-line error instead of a traceback,
  and `ddi2sdmx batch` runs the other conversions when one fails in any way.
  The same file given for two outputs is refused too, instead of the second
  overwriting the first.
- **Search links across files.** A variable's link to a question, codelist
  or concept held in another indexed file, such as a questionnaire kept
  apart, pointed at nothing. `--related` and `--dot` now follow it to that
  file, and show it from both ends.
- **Small fixes found while writing the course.**
  - *Provenance.* `prov trace` finds the DSD, the concept scheme and the
    Dataflow. The variable and codelist entities derive from the file they
    were read from only. The `--output-prov` help says `.json` gives JSON-LD
    too.
  - *Waves.* `convert(dataflow_id=...)` writes a Dataflow, as
    `--dataflow-id` does. The summary's `Codelists` counts the codelists
    written: those of the chosen wave, less the reused ones. A DSD of every
    wave is named after its ID, not after the first wave.
    `inspect --write-config` with `--physical-instance` writes that wave
    uncommented, and its date honours `SOURCE_DATE_EPOCH`. The `--agency`
    and `--dsd-id` help say what they default to.
  - *Reuse.* Reusing every concept no longer writes an empty concept scheme,
    in all three formats. `suggest` prints its header once and skips what is
    already reused. Reuse errors name the command-line option, and say when
    only the version differs.
  - *Mapping.* `mapping` says when no dimension rule matches and the default
    applies, and when attribute rules change nothing without a dimension
    rule. `when.representation` ignores case. `--key-from` matches column
    names as `--dimension` does, and `Key from data` follows the order of
    the DDI file. `mapping` has help for `--physical` and
    `--physical-instance`.
  - *Store.* The read commands take a unique prefix of a root, and refuse a
    `--db` that does not exist. `as-of --output-sdmx` honours
    `SOURCE_DATE_EPOCH` and takes `--prepared`. `lineage` shows a node's
    name first. `content_ids()` lists no Dataflow when none was written, so
    the roots of conversions without `--dataflow` change.
  - *Registry and batch.* `apply` without `--yes` writes nothing and still
    checks the credentials, the agency and overwrites. `--create-agency`
    says which agency it adds, or would add. `batch` names its executor, and
    `--workers` has help. Under an English locale, commands no longer show
    the French half of their help.
  - *Search.* Nothing exits 0 in silence any more: no file and no index, a
    `--db` that does not exist, a key that is not in the index, and `--dot`
    without `--related` are errors. `--chose` checks its key and needs a
    query. `--related` reads `-> codelist KEY` and `<- codelist of KEY`.
    `Catalog` is exported from `ddi2sdmx.search`, with a correct example.
    `--limit` and `--json` have help. Indexing an SDMX file says it is not a
    DDI file.
  - *Untrusted files.* `--validate-input` counts every problem in its
    `... and N more` line, and checks the `--questionnaire` file too.
    Sandbox errors name the file as it was given. The size and object limit
    errors name every way to raise the limit. The docs say the sandbox
    cannot write to files: it could still create an empty one.

- **Design fixes.**
  - *Wave IDs.* A wave's default DSD ID came from its title in the `--lang`
    language, so the same file gave other IDs under `--lang fr`. It now comes
    from the wave's first title in the file, whatever `--lang` is.
  - *Same-named files.* Two inputs with the same name in different folders
    got one provenance entity; the second is now `source_LFS_2`.
    `store lineage --check` matches either input of that name. In `search`,
    a same-named file from another folder replaces the one indexed before,
    with a warning that names both folders, and its feedback goes with it.
    Re-indexing `a_b.xml` no longer touches `axb.xml`.
  - *Questions in the provenance.* A concept whose text came from a question
    now derives from that QuestionItem, with its byte range, in the
    `--questionnaire` file when it came from there.
  - *A wrong `--registry`.* A registry URL that answered 404 with a web page
    was read as "not in the registry yet". `plan` and `apply` now stop with
    `answered 404 with a web page, not an SDMX answer: check --registry`.
  - *Batch errors.* A failed conversion's first line was printed twice, on
    the `FAIL` line and again on standard error. Standard error now shows
    only the rest of the message, indented.
  - *Unused `--key-from`.* With the dimensions given (`--dimension`,
    `dimensions` or a mapping rule), `--key-from` was ignored in silence; a
    warning now says it is not used.
  - *Search training drifted.* Each `--train` started from the weights the
    last one left and ranked with them, and pulled every weight toward
    zero, so training again on the same choices kept changing the order,
    and clues that told no result apart lost weight anyway. Training now
    ranks with the default weights, starts from them and is pulled back
    toward them: the same choices give the same weights.
  - *Limits named no command-line option.* `max_objects` and the sandbox
    caps could be set only in a config file or from Python. Each limit's
    error now names its option, its config key and its `InputLimits` field.

- **The bundled examples are valid DDI-L 3.3.** `LFS.xml` and
  `Ireland_LabourSurvey.xml` gave the ID, agency and version as attributes,
  which the DDI schema does not allow, so `--validate-input` refused them.
  They now give them as `r:Agency`, `r:ID` and `r:Version`, with the agency
  `ie.cso` in the reversed-domain form DDI asks for, categories of their own
  and a data relationship. The SDMX written with `--agency IE_CSO` is
  unchanged; without `--agency`, the agency is now `ie.cso`. The course pages
  show the new line numbers, byte ranges and hashes. Module 14 checks a valid
  file, then a copy with an SDMX agency ID, which the schema refuses.
- **Provenance named reused items by URNs the message does not hold.** With
  `--reuse`, `--reuse-concept` or mapping rules that reuse, the provenance
  gave a reused codelist, its codes and a reused concept local URNs
  (`AGENCY:CL_FREQUENCY(1.0.0)`). It now names them as the message refers to
  them (`SDMX:CL_FREQ(1.0)`).

- **The two readers disagreed on one damaged file.** When an object had no
  `r:Agency` of its own and the enclosing element's `r:Agency` came after it,
  the lxml reader found that agency and the Rust reader did not, so the
  provenance gave different DDI URNs. A streaming reader cannot look ahead:
  the Rust reader now hands such a file to the lxml reader. Found by the
  structural fuzz test; the file is in the replayed corpus.
- **Mutation scores counted hangs as caught.** Mutants whose tests opened an
  on-disk SPARQL store hung (RocksDB's threads do not survive mutmut's fork)
  and were recorded as timeouts, which count as caught. Those tests are now
  left out of mutation runs, so the score is honest.
- **`Store.close()` lost unsaved objects.** Objects stored with `put()` or
  `put_message()` but no release were dropped when the store was closed,
  because closing did not commit. It does now, and `Store` works in a `with`
  block.
- **Python 3.15.** The sandbox lost its error message on Python 3.15 when a
  file hit the memory cap: checking the cap read `/proc/self/status` as text,
  and 3.15 no longer loads the codec for that before the cap, so the import
  itself ran out of memory. It now reads bytes. 3.15 is now a supported
  version, with its classifier: the whole gate passes on 3.15.2, and the
  free-threaded tests on 3.15.2t, and their CI jobs, like those of the other
  versions, must pass for a merge. atheris (fuzzing, dev only) has no 3.15
  build yet and is skipped there.
- **Windows.** The type check failed on Windows (the sandbox's POSIX-only
  signals and `resource` calls), and `tests/test_limits.py` could not even be
  imported there; the sandbox tests now skip on Windows. Tests, scripts and
  demos are now type-checked too, as Linux and as Windows, and `uv run mypy .`
  checks exactly what the gate checks.
- **Free-threaded Python.** ddi2sdmx could not be installed on a free-threaded
  Python: orjson, then a dependency, has no free-threaded build. orjson is now
  in the `fast` extra, and the standard `json` module writes the same bytes
  without it. CI jobs build the Rust reader for Python 3.14t and 3.15t and run
  the relevant tests there, and the release publishes its wheel for each; the
  batch uses processes while lxml turns the GIL back on, threads under
  `-X gil=0`.
- **Found by the new proofs and fuzzer.** The version check (rule
  `IM-VERSION`) accepted versions the SDMX schema refuses, such as `1.2.3.4`
  and `01`; it now accepts exactly the schema's versions (proved with Z3). The
  Rust reader accepted a namespace name with two `#`, which libxml2 refuses, so
  the error depended on the reader. A DDI ID holding a character an IRI cannot
  (`` ` ``, a space) broke the provenance file; it is now percent-encoded. The
  byte-range indexer stopped on unknown or multi-byte encodings instead of
  leaving the file without ranges.
- DDI-L files are parsed safely: no entity expansion, no network access, no
  huge trees. Malformed XML is now an error; before, a broken file could lose
  data silently.
- Every object in a DDI-L scheme now inherits the scheme's agency in its DDI
  URN (provenance). Before, only the first did: releasing parsed objects also
  dropped the scheme's `r:Agency`.
- DDI-L 3.1 really works: `CodeScheme`, `l:Code` with `l:Value` and
  `l:CategoryReference`, `r:CodeSchemeReference`, and `l:`-namespace references.
- Other DDI-Codebook versions, DDI-L 3.0 and SDMX-ML inputs get an error naming
  the format.
- `--validate` parses the output with a hardened parser and rejects any DOCTYPE
  (before, it used lxml's default parser).
- Input limits: files over 2 GB (`max_input_mb`) and files with more than
  10 million DDI objects (`max_objects`) are refused. `--sandbox` parses in a
  separate process capped in memory and CPU time that cannot create files and
  answers in plain JSON. Same output, no measurable cost.
- IDs drop accents (`Géographie` gives `CL_GEOGRAPHIE`) and no longer depend on
  the output language.
- The SDMX output is now valid SDMX-ML 3.0. It used SDMX 2.1 constructs
  (`str:Concepts`, `isFinal`, `assignmentStatus`) that the 3.0 schema rejects.
- `--validate` now really validates: against the official SDMX-ML 3.0.0 schema
  (bundled), then for duplicate IDs and unresolved references. It no longer needs
  `sdmx1`; if `sdmx1` is installed it is used as an extra check. Previously invalid
  files were reported as passing.
- IDs are unique. Clashes get `_2`, `_3`... Before, large files produced duplicate
  concept, dimension, codelist and code IDs, and dimensions could point at the
  wrong codelist.
- Code IDs keep the data values: `"1"` stays `"1"` (was `"_1"`) and case is kept.
  Concept and component IDs always start with a letter (`X_` prefix if needed).
- `--lang` now picks the label in that language from the DDI-L file, instead of
  tagging the first label found with it.
- The header `Prepared` time is real (was fixed at 2026-01-01) and the message ID
  fingerprints the content (was always the same). Agency, sender and DSD IDs are sanitised.
- Provenance uses the resolved agency, encodes URIs safely, and records each source
  file's name and SHA-256 instead of its absolute path.
- Input files are closed when parsing stops early.

#### Added

- **Limit options.** `convert` and `inspect` take `--max-objects`,
  `--sandbox-memory-mb` and `--sandbox-cpu-seconds`, named like their config
  keys; `inspect` also takes `--max-input-mb` and `--sandbox`, and
  `inspect_file()` takes `sandbox` and `limits`, so a file can be looked at
  under the limits it will be converted with.
- **`store record --recorded-at TIME`** records a fact at a time other than
  now, to replay a history from the command line, as `Store.record(...,
  recorded_at=...)` does from Python. Recording times still go forward.
- **Aggregate tables (DDI-Codebook `nCube`).** `--ncube` (`convert(ncube=...)`,
  config key `ncube`) makes the DSD of one table, as in table 5 of the UNECE
  report: its `dmns` give the dimensions in `@rank` order, a temporal one
  becomes `TIME_PERIOD`, `OBS_VALUE` is named after its `measure` variable,
  and the measure's unit, aggregation method and scale become the
  `UNIT_MEASURE`, `AGGR_METH` and `UNIT_MULT` attributes. `UNIT_MEASURE` and
  `UNIT_MULT` reuse the SDMX cross-domain concepts, and `UNIT_MULT` the codes
  of `SDMX:CL_UNIT_MULT`. The provenance traces each attribute to the nCube.
  `inspect` lists the tables, `inspect --ncube` shows a table's components,
  `inspect --write-config` writes them as commented `ncube` lines, and
  `mapping --ncube` tries the rules on a table's variables. Without
  `--ncube`, a file with tables converts as before, with a warning naming
  them.
- **DDI-Codebook 2.6.** Files in the `ddi:codebook:2_6` namespace are read
  like 2.5 ones. No 2.6 schema is bundled yet, so `--validate-input`
  refuses a 2.6 file with a message instead of checking it against the 2.5
  schema.
- **Reference metadata.** `--output-msd` and `--output-metadata`
  (`convert(output_msd=..., output_metadata=...)`, config keys of the same
  names) write the study documentation of a DDI-Codebook file (`docDscr` and
  `stdyDscr`) or of a DDI-L study as SDMX reference metadata, as in section
  4.3 of the UNECE report. Both are SDMX-ML 3.0. The first file holds a
  concept scheme, `CS_DDI_C_MSD`, a metadata structure, `DDI_C_MSD`, and a
  metadataflow. The second is a `GenericMetadata` report whose target is the
  Dataflow, or the DSD, of the same run. The metadata structure is
  ddi2sdmx's own, written from the report and the DDI-Codebook 2.5 schema.
  It has 64 attributes, with names in English and French, in two levels:
  five groups (`DOC_CITATION`, `CITATION`, `STDY_INFO`, `METHOD`,
  `DATA_ACCS`) hold the texts, as the .Stat Data Explorer shows them. The
  structure and its concept scheme have a version of their own, 1.0.0
  (`MSD_VERSION`), that changes only when the structure does; the
  metadataflow and the report take the DSD's. `plan`, and `apply` without
  `--yes`, write neither file. Translations of an element give one
  occurrence in both languages. Texts the structure has no attribute for are
  listed in a warning, and the report is checked against the structure by
  the rules of the report's section 4.3.5. From DDI-L 3.1 to 3.3, a
  crosswalk maps the texts of a `StudyUnit` or `Group`, and of the
  `DataCollection`, `Methodology`, `ProcessingEvent`, `Archive` and
  `DDIInstance` citation it uses, onto the same structure. The study is the
  wave's `StudyUnit` when a wave is known, else the file's only `Group`, the
  `TopLevelReference` or the only `StudyUnit`; with several studies and none
  of these, the report is empty and a warning says to choose a wave. The
  Group fills in what a wave's study lacks, and DDI-L texts with no
  attribute are listed like DDI-Codebook ones (`StudyUnit/Purpose`). This
  second, streaming pass over a DDI-L file runs only when reference metadata
  are asked for, in the sandbox with `--sandbox`. The new
  `ddi2sdmx.metadata` and `ddi2sdmx.frontends.lifecycle_study` modules, the
  `ConversionResult.metadata` field, and `convert(metadata=True)`, which
  builds it without writing a file, give the same from Python, and a new
  guide page explains it. For registries, `ddi2sdmx.metadata_formats`
  writes the report as SDMX-JSON 2.0 (checked against the bundled
  SDMX-JSON 2.0.0 metadata schema) and as the .Stat Suite's SDMX-CSV, and
  the structure in SDMX-ML 2.1, with the `METADATA` annotation that links a
  DSD to it. `plan --metadata` and `apply --metadata` publish them with the
  DSD. On FMR: the DSD, then `DDI_C_MSD`, its concepts and the metadataflow
  (added, never replaced), then the SDMX-JSON report to FMR's metadata
  endpoint (`--metadata-url`; not yet tried on a live FMR). On the .Stat
  Suite, as its Data Lifecycle Manager does it: `DDI_C_MSD` in SDMX-ML 2.1,
  the DSD with its `METADATA` annotation, the Dataflow's initialisation,
  then the SDMX-CSV report through the Transfer service (`--transfer-url`,
  `--dataspace`, `--wait`). The structure and its concepts are named in
  English and French whatever `--lang`, so version 1.0.0 is the same for
  every run: an identical copy in the registry is not sent again, and a
  different one is refused. `ddi2sdmx.registry.reference` and
  `ApplyResult.steps` give the same from Python.
- **A training course.** A new Learn tab, in English and French, teaches
  `ddi2sdmx` step by step, in the format of the ddi-l course: modules with
  numbered learning objectives, exercises with folded answers, a quiz and a
  "Check yourself" list, plus a cheat sheet, an instructor guide and an
  answer-key page generated from the modules. Tier 1 (Foundations, modules
  1–5) covers DDI and SDMX, installation, `inspect`, a first conversion,
  languages, formats and config files. Tier 2 (Real-world skills, modules
  6–10) covers survey waves and series, reusing codelists and concepts,
  mapping rules and keys from data, provenance, and reproducible releases
  kept in a store. Tier 3 (Applied practice, modules 11–12) covers batch
  runs, the next version by SDMX semantic versioning, publishing to FMR or
  .Stat Suite, and a capstone of three projects with rubrics. Three optional
  modules (13–15) cover search, files from outside, and signing. Every
  command and Python sample on the course pages runs in the tests, and its
  output must match the page. The course replaces the Get started pages:
  installation and the first conversion are now modules 2 and 4.
- **Diagrams drawn from real conversions.** The home page, the concept
  pages, the guide and the course show what `ddi2sdmx` does to the course
  files: the objects of `LFS.xml`, the DSD it becomes, which DDI object
  gives which SDMX artefact, the provenance of one dimension, one DSD per
  wave of a series, and a terminal session. `scripts/gen_figures.py` makes
  them by running the conversions, in English and French, and the docs
  build fails if one is out of date.
- **The UNECE report on the site.** A new page in Concepts, "The UNECE
  report on SDMX and DDI", says who wrote the report (a task team of the
  High-Level Group for the Modernisation of Official Statistics, HLG-MOS),
  how the team's work since 2024 led to it and what it plans next,
  summarises what the report recommends, which of its three use cases
  `ddi2sdmx` covers, and where to find the tool it describes for reference
  metadata. The README points to it. The site hosts the report (PDF, CC BY
  4.0) and two of its figures, with credit. That tool's source is available
  from its author on request, as the report says, so it is not
  redistributed.
- **DCAT and data catalogues.** A new page in Concepts says how the
  reference metadata and the SDMX structures line up with the properties of
  a DCAT catalogue record (DCAT 3, DCAT-AP 3.0.0, StatDCAT-AP): which study
  texts are DCAT values as they stand, which a catalogue wants as resources
  from its own vocabularies, and which have no DCAT property. ddi2sdmx still
  neither reads nor writes DCAT; the page's Python recipe builds a record
  with rdflib, and a test runs it.
- **ddi-l and ddigraph.** A new page in the Guide, *Use ddi2sdmx with
  ddi-l and ddigraph*, says what each of the three sister packages does.
  It builds a study with ddi-l, converts it, and joins the provenance with
  ddigraph's RDF export by DDI URN, so that one `ddi2sdmx prov query` finds
  the question behind each SDMX dimension and attribute. The home page and
  the README link to it.
- **`ddi2sdmx demo --with-inputs`** also writes the example DDI files:
  `LFS.xml`, `Ireland_LabourSurvey.xml` and `Survey_series.xml`, a small
  two-wave series now bundled with the package. The training course uses them.

- **Quality assurance.** A new page (About → Quality assurance, English and
  French) sets out the kinds of test, every gate with its tool and threshold,
  the definition of done, the review and release checklists, and the
  mutation, flaky-test, coverage and security procedures; the PR template
  follows it. `scripts/quality_report.py` prints the metrics (tests by kind,
  line and branch coverage, mutation score, complexity, public-API
  docstrings, lint, size), and CI adds them to the test job's summary.
- **Dependency audit and mutation gate.** Every gate run checks the lock file
  with `pip-audit` (no known vulnerabilities today); Dependabot now also
  watches the Rust reader's crates. Mutation testing covers the whole package
  (86.7% of 11,933 mutants caught on 2026-11-22) and runs weekly in CI in
  four parallel shards, failing below the recorded score; the report gives
  the score per module. CI runs the property tests with 400 examples each.
  Golden files pin the provenance output byte for byte.
- **Behaviour scenarios (Gherkin).** `tests/features/` describes, in plain
  English, what a user can do: convert, bilingual labels, waves, config files,
  output formats, reproducible output, clear errors, provenance, registry plan
  and apply, and untrusted files (23 scenarios). pytest-bdd runs them with the
  rest of the suite (`tests/test_features.py`), through the real command line.
- **Documentation site.** Two sites, English at
  <https://pbisson44.github.io/ddi2sdmx/> and French at
  <https://pbisson44.github.io/ddi2sdmx/fr/>, built with Zensical (extra
  `ddi2sdmx[docs]`), with a language switcher that keeps your page. A landing
  page, short task pages (get started, guide, concepts, reference, about), a
  generated command-line reference, the configuration keys, release notes, and
  an API reference from the docstrings in the reader's language. The gate
  builds both in strict mode, so a broken link fails it.

- **Rules, proofs and round trips.** `--mapping rules.toml` (config key
  `mapping`) chooses dimensions and reused concepts and codelists from typed
  rules; `ddi2sdmx mapping` shows what a rule file makes of each variable.
  `ddi2sdmx prove` (extra `ddi2sdmx[proofs]`) proves with Z3, for every string,
  that written IDs and checked IDs and versions match the official SDMX-ML 3.0
  patterns. `backends.roundtrip.read` reads SDMX-ML 3.0 back; tests check
  `read(render(m)) == normal_form(m)` on fixtures and generated surveys.
- **Releases you can check.** `scripts/reproducible_build.sh` rebuilds the
  wheel, sdist and Rust wheel and compares them byte for byte (they match); the
  release workflow runs it, writes a CycloneDX SBOM, and attests build
  provenance (SLSA) and the SBOM. CI jobs run on a self-hosted runner when the
  repository variable `CI_RUNNER` names one.
- **Automatic releases.** A push to `main` whose version has no tag yet
  publishes it: the Rust reader first when its version is new, then
  ddi2sdmx, to PyPI through trusted publishing, then the tags and a
  GitHub Release whose notes are the version's CHANGELOG section
  (`.github/workflows/release.yml`). `scripts/release.py` refuses, before
  anything is built, a version with no CHANGELOG section or a `fast` extra
  that pins an unpublished Rust reader. A pushed tag still publishes its
  package alone, and a run by hand is a dry run to TestPyPI.
- **Fuzzing, contracts and a mutation gate.** An atheris harness
  (`fuzz/fuzz_ddi.py`) and structure-aware damage of the fixtures share one
  oracle: no crash, the same result with either reader, the same byte ranges.
  Inputs it found are replayed by the suite. The ID helpers have PEP 316
  contracts, checked by Hypothesis and CrossHair. `mutation_report.py --min`
  fails below a mutation score.
- **Provenance to the byte, queryable and signed.** Every DDI item in the
  provenance carries its byte range in the file (`ddi2sdmx:byteStart`,
  `byteEnd`), computed by the Rust reader or by expat with identical results;
  the activity names a Merkle lineage root over inputs, settings, artefacts and
  output bytes, which `ddi2sdmx store record` keeps and `store lineage --check`
  verifies; `ddi2sdmx prov load|query|trace` runs SPARQL over many conversions
  (extra `ddi2sdmx[sparql]`, Oxigraph, local only); `ddi2sdmx sign` and
  `verify-signature` sign outputs with Sigstore, keyless (extra
  `ddi2sdmx[sign]`).
- **Canonical output, content IDs and a second writer.** `--canonical` writes
  Canonical XML 2.0 or sorted compact JSON; `result.content_ids()` gives the
  BLAKE3 hash of the message and of each artefact (the store's hashes, the same
  in every format); `render_stream` writes SDMX-ML 3.0 one artefact at a time;
  `generated.cross_check` (extra `ddi2sdmx[crosscheck]`) writes each message a
  second time from the official XSD with `xmlschema` and lists differences.
  URNs are built and read in one place, `Ref.urn` and `Ref.from_urn`.
- **Incremental and parallel conversion:** `--cache-dir` reuses documents
  already read, keyed by the content hash of the input and the reading settings
  (0.2 s instead of 1.8 s for the demo series); `ddi2sdmx batch` runs many
  configs side by side, threads on a free-threaded Python, processes otherwise.
- **A store of releases:** `ddi2sdmx store` keeps structures content-addressed
  (BLAKE3, artefacts shared between releases, Merkle-style roots, `verify`) and
  bitemporal (valid time and recording time; corrections never erase), with
  `as-of`, `history` and `diff`. `ddi2sdmx.coedit.SharedSettings` (extra
  `coedit`) lets several people edit one conversion's settings at once (CRDT).
- **Search across files, languages and typos:** `ddi2sdmx search` and
  `ddi2sdmx.search.engine.Catalog` index variables, codes, concepts and questions
  in SQLite FTS5 (BM25, accents folded), correct typos from the index vocabulary,
  learn English-French word pairs from bilingual labels, optionally rank with
  vectors (pluggable `Embedder`; a hashing one ships), learn the ranking from
  recorded choices (logistic regression), and show each variable's links as a
  graph (Graphviz). Extra `ddi2sdmx[search]` adds rapidfuzz.
- **Mapping proposals from Claude:** `ddi2sdmx suggest --ai` (extra
  `ddi2sdmx[ai]`) asks Claude for dimensions and for codelists and concepts to
  reuse. The answer is constrained by a JSON Schema of the real candidates and
  re-checked locally; proposals are printed for review, never applied. Only
  metadata is sent.
- **Dimensions from the data:** `--key-from data.csv` finds every minimal set of
  columns that identifies each row (exact, level by level, with partition
  refinement) and makes the smallest set of coded variables the dimensions.
- **Reuse of existing codelists and concepts:** `ddi2sdmx suggest` proposes
  SDMX COG codelists and concepts (built in) or ones from a registry export, with
  the evidence; `reuse_codelists` / `reuse_concepts` in the config make the DSD
  refer to them instead of writing copies. All three formats and validation
  handle the external references.
- **Validation of the input and of the model.** `--validate-input` checks the
  DDI file against the official DDI Alliance schema of its version, now bundled
  (DDI-L 3.1, 3.2, 3.3 and DDI-Codebook 2.5.1, CC BY 4.0). `--validate` also
  checks SDMX information-model rules (`IM-REF-CODELIST`, `IM-HIERARCHY`...) on
  the content before writing, so every output format gets them. A live test
  checks that FMR accepts what passes and refuses broken references too.
- **A Rust reader for DDI-L** (`pip install 'ddi2sdmx[fast]'`, package
  `ddi2sdmx-core`): the 66 MB demo series converts in 0.84 s instead of 1.93 s.
  It gives the same document as the Python reader, line numbers included, and
  hands any file it cannot read exactly as lxml would back to lxml. Checked on
  every fixture, random surveys and thousands of damaged files.
  `DDI2SDMX_CORE=off` turns it off.
- **Element-level provenance.** Every SDMX codelist, code, concept, dimension
  and attribute is a PROV-O entity named by its SDMX URN and derived from its
  DDI item (DDI URN, file and line). The activity records the tool version and
  every setting; inputs get SHA-256 and BLAKE3 checksums. `--output-prov x.jsonld`
  writes JSON-LD. Same input and time: identical provenance bytes.
- **Publishing to a registry:** `ddi2sdmx plan` compares a conversion with the
  latest version of the DSD in a Fusion Metadata Registry or a .Stat Suite, rates
  each change by SDMX semantic versioning (major, minor, patch) and proposes the
  next version; `ddi2sdmx apply --yes` publishes with it (SDMX-ML 3.0 to FMR,
  SDMX-ML 2.1 to .Stat). It never overwrites different content already
  published at that version. On FMR it picks `Append` or `Replace` itself and,
  with `--create-agency`, adds a missing agency. Tested against FMR 12.5.
  Credentials come only from `DDI2SDMX_REGISTRY_*` environment variables.
  Extra: `ddi2sdmx[registry]`.
- **DDI-Codebook 2.5 input.** `var` becomes a variable, `catgry` its codes,
  `qstnLit` its question text and each `fileDscr` a wave. `inspect` works on it.
- **More output formats:** `--format sdmx-ml-2.1` and `--format sdmx-json-2.0`
  (config key `format`), each validated against its official schema, bundled.
  The content is decided once and is the same in every format.
- **A pipeline architecture:** front ends (`ddi2sdmx.frontends`) read each input
  standard into one shared model (`ddi2sdmx.model`); steps (`ddi2sdmx.passes`)
  and the planner work on that model only; back ends (`ddi2sdmx.backends`) write
  each output format. A new standard or format is one module and one registry
  entry. The old import paths keep working.
- Standard nested `DDIInstance` files are read, not only `FragmentInstance` files.
- Bilingual output: `--lang en --lang fr` (or `lang=["en", "fr"]`) writes each
  name and description in every requested language the file has. A missing
  translation is never faked.
- `--physical-instance` / `physical_instance=` builds the DSD for one wave of a
  series file, by ID or title.
- `--dataflow`, `--dataflow-id`: write a Dataflow pointing at the DSD.
- `--artefact-version`: version of every artefact written.
- `ddi2sdmx inspect FILE`: list the waves and the components with their default
  roles; `--json`; `--write-config` writes a starter TOML config.
- `ddi2sdmx convert --config FILE`: read every setting from TOML; flags given on
  the command line win. Python: `ddi2sdmx.config.load_config()`.
- Hierarchical codelists keep their structure (`str:Parent`).
- `ddi2sdmx --version`; warnings print as one plain `Warning:` line.
- `dimensions=[...]` / `--dimension NAME` to choose the DSD dimensions, and
  `time_dimension=True` / `--time-dimension` to add `TIME_PERIOD`. A warning is
  raised when more than 15 dimensions are chosen automatically.
- Identical codelists are written once, and identical variables (same name,
  representation and codes, e.g. one per quarter) become one component.
  `ConversionStats.n_merged` counts them.
- Question text found in the main DDI-L file is linked, not only text from a
  separate questionnaire.
- `plan_structure()`, `parse_document()` and `ddi2sdmx.transform.validate`.

#### Changed

- **The public repository is `pbisson44/ddi2sdmx`.** The links, the
  documentation site, at <https://pbisson44.github.io/ddi2sdmx/>, and the
  `$id` of the configuration schema point there. Only that repository
  releases: PyPI's trusted publishers name it.
- **The mapping follows the UNECE report.** The UNECE report *Towards
  practical interoperability of SDMX and DDI for data integration* (November
  2026) maps DDI to an SDMX data structure (its section 4.2, table 5). Two
  conversions now follow it, for DDI-L and DDI-Codebook alike:
  - **A code's SDMX ID is its value**, the key value the data holds
    (`r:Value`, `catValu`). The DDI-L Category's name (`CategoryName`, such as
    `C30`) was used before, so the codes no longer matched the values in the
    data. Files whose Categories have names get new code IDs.
  - **A temporal variable becomes the time dimension.** A variable marked
    `isTemporal="true"` (DDI-L) or `temporal="Y"` (DDI-Codebook) becomes
    `TIME_PERIOD`, named after it, and its codes are left out, since SDMX time
    periods are not codes. `--dimension` naming it keeps it an ordinary
    dimension; `inspect` shows it with the role `time`. Both readers, lxml and
    Rust, read the flag.

  The mapping page (Concepts) now classifies every correspondence (exact,
  partial, conditional or transformational) and says what is not mapped, and
  why. The report names these four classes as a method but does not assign
  them in its table 5: the classes on the page are ddi2sdmx's own.

- **Coverage counts branches.** The gate measures lines and branches together
  and fails below 98% (it was 95%, lines only); new tests cover the gaps it
  showed. Tests that leave a file or database open now fail: about 180 sqlite
  connections were left open by tests, and `Catalog` became a context manager
  like `Store`. pytest refuses unknown markers and settings, and a passing
  `xfail`. The unused `parser.fragments.iter_fragments` is gone.
- **Stricter lint gate.** ruff now also checks naming (pep8-naming), access to
  private members, Google-style docstrings, McCabe complexity (at most 10:
  `convert()` and eleven other functions were split into named steps, with
  the same behaviour) and security rules (bandit), on `src`, `tests`,
  `scripts`, `fuzz` and `demo`. `FmrRegistry.submit_with_action()` is public.
- **Public and private names.** Every module now declares `__all__`, which is
  the public API, and every public module is in the API reference (new pages:
  Reading DDI, Search). Helpers shared between modules lost their underscore
  and stay out of `__all__`; a `_name` is now private to its module, and
  `tests/test_naming.py` checks it, tests included. Internal modules (`parser`
  except `parse_document`, `transform`, `passes`, `keys`, `constants`) export
  nothing. Removed unused `SDMX_NS_MESSAGE`, `PROV_NS` and the `_find_wave`
  alias; model classes are imported from `ddi2sdmx.model`, not through the
  parser modules. Tests are grouped by module (`tests/test_coverage.py` is gone).
- **Faster reading.** libxml2 now filters parse events by tag, so Python sees
  only the objects it needs: converting the 66 MB Ireland LFS series takes
  2.2 s instead of 3.6 s, with the same flat memory (57 MB peak).
- **Reproducible output.** The same input and settings give identical bytes. The
  message ID is now a BLAKE3 fingerprint of the structures (was random), and the
  header time comes from `--prepared` / `prepared=`, else `SOURCE_DATE_EPOCH`,
  else the clock. Provenance uses the same time.
- Property tests (Hypothesis) check validity, reproducibility, Fragment-order
  independence, parsing round trips and that French text is never faked, on
  random surveys.
- **Python 3.11 or newer is required** (was 3.10). The `tomli` fallback is gone.
- Config files are checked by a pydantic model. `ddi2sdmx/schemas/config.schema.json`
  is its JSON Schema, and configs written by `inspect --write-config` start with a
  `#:schema` line so editors flag unknown keys and wrong types as you type.
- Development: one gate, `bash scripts/check.sh`, run locally and by CI (locked
  environment, ruff, `mypy --strict`, pymarkdown, pytest with 95% coverage).
  Checker versions are pinned exactly. Markdown is linted with pymarkdown instead
  of the Node `markdownlint-cli2`. Releases use uv and publish PyPI attestations.
- Development: mutation testing with mutmut (`uv run mutmut run`, or by hand
  in GitHub Actions). It found weak tests in the validator, the structure plan,
  `convert()` and the parsers; those now have targeted tests.
- `parse_data_relationships()` also returns DataRelationships nested in a
  PhysicalInstance or a LogicalProduct, not only top-level Fragments.
- The file is parsed in one pass, not once per kind of object.
- Only codelists used by a variable are written.
- Quarters in `ConversionStats.quarters` are written `YYYY-Qn`.
- Attributes are attached to the observation with `usage="optional"` and have a
  text format matching their DDI-L representation.

#### The May 2026 preview

- `convert()` turns a DDI-L 3.1/3.2/3.3 file into an SDMX 3.0 Data Structure Definition.
- Optional PROV-O provenance output via `output_prov`.
- Optional SDMX validation via `validate=True` (requires `pip install 'ddi2sdmx[validate]'`).
- `MetadataIndex` for free-text search, concept discovery, quarter diff, and codelist ranking.
- `ddi2sdmx convert` and `ddi2sdmx demo` CLI commands.
- Bilingual documentation (English and French).

<!-- --8<-- [end:en-0-0-1] -->

---

### Français

<!-- --8<-- [start:fr-0-0-1] -->

**La première version sur PyPI**, de `ddi2sdmx` et de son lecteur rapide
`ddi2sdmx-core`. Un aperçu, numéroté lui aussi 0.0.1, s'installait depuis
GitHub à partir de mai 2026 : les notes ci-dessous disent ce qui a changé
depuis, et la dernière partie liste ce que faisait cet aperçu.

#### Corrigé

- **Le cache des lots sous Windows.** Deux conversions qui lisaient le même
  fichier en même temps, dans `batch` ou `convert_many()` avec un dossier de
  cache, pouvaient échouer avec « Could not parse FILE — is it a valid XML
  file? » : Windows ne remplace pas une entrée du cache qu'un autre
  processus a ouverte. L'entrée déjà là est maintenant gardée, et une entrée
  qui ne s'ouvre pas est relue à partir du fichier.
- **Les tests et les pages du cours sous Windows.** Git sous Windows
  écrivait les fichiers avec des fins de ligne CRLF, ce qui changeait les
  plages d'octets, les empreintes et les tailles que montrent la provenance
  et les pages du cours : `.gitattributes` garde maintenant chaque fichier
  tel qu'il est stocké. Les tests nomment l'encodage de chaque fichier texte
  qu'ils lisent ou écrivent (un test le vérifie), sautent le bac à sable là
  où il ne peut pas tourner, gardent les chemins Windows entiers, et lisent
  chaque barre oblique inverse comme `/` quand ils comparent la sortie d'une
  commande à sa page. Le module 14 écrit sa bombe d'entités avec
  `newline="\n"`, pour que le fichier ait la même taille partout.
- **Les processus des lots ne sont plus créés par `fork`.** Sous Linux,
  `batch` et `convert_many()` lançaient leurs processus avec `fork`, qui
  peut se bloquer quand le parent a d'autres fils d'exécution en cours
  (Python 3.12 et suivants le signalent). Ils démarrent maintenant à neuf
  (`spawn`) sur tous les systèmes, comme sous Windows et macOS.
- **Chaque ligne de code de la documentation tourne.** Les tests ne
  lançaient que les commandes des pages du cours. Ils lancent maintenant
  chaque bloc de code de chaque page, en anglais et en français : le cours,
  le guide, les concepts, la référence, l'accueil, le README et
  CONTRIBUTING. Chaque page tourne dans un dossier qui contient les fichiers
  de démonstration, et ce qu'une page montre comme sortie d'une commande,
  résultat Python ou extrait de fichier doit être ce qu'écrit ddi2sdmx. Les
  exemples de registre tournent sur un registre d'essai. Un bloc qui ne
  peut pas tourner dans un test (une installation, une signature, une
  commande de développement) dit pourquoi, et il est quand même vérifié :
  son Python se compile, ses options `ddi2sdmx` existent, son shell est
  valide. Les exemples des docstrings tournent comme doctests, sur les
  fichiers de démonstration. Les pages et docstrings qui montraient autre
  chose sont corrigées : le module 9 donnait une empreinte BLAKE3 fausse,
  l'exemple d'`inspect_file()` montrait des ID là où il affichait des noms,
  le README montrait une sortie d'`inspect` que ddi2sdmx n'affiche pas, la
  page de conception nommait une fonction qui n'existe plus
  (`iter_fragments()`), et le terminal de la page d'accueil omettait une
  ligne de la sortie de la démonstration. Les exemples qui tiennent lieu de
  votre propre enquête (`mon_enquete.xml`) tournent sur une petite enquête à
  une vague, avec des libellés en anglais et en français : `--lang fr --lang
  en` donne des libellés français et aucun avertissement. `ddi2sdmx demo`
  nomme les fichiers qu'elle écrit (`LFS_DSD.xml`), comme le faisait déjà
  `--with-inputs`, plutôt que leur chemin complet, qui change d'un lecteur à
  l'autre. Le guide de contribution donne les règles.
- **Plus d'avertissements dans les tests.** Le magasin de provenance
  (`ddi2sdmx prov`, `ProvStore.load`) lit le Turtle et le JSON-LD avec
  pyoxigraph, qui contient le magasin, plutôt qu'avec rdflib, dont le
  lecteur JSON-LD utilise une classe que rdflib a lui-même dépréciée. Les
  tests qui attendent un avertissement le vérifient maintenant, et tout
  autre avertissement fait échouer le test qui le lève.
- **Les versions manquaient un changement de concept.** `plan`, `apply` et
  `compare()` ne voyaient pas une dimension ou un attribut qui pointe vers un
  autre concept, ni une dimension temporelle ajoutée ; les deux sont
  maintenant majeurs. Les concepts sont comparés sans leur version : un schéma
  qui passe seulement à une nouvelle version n'est pas un changement, et les
  instantanés SDMX-ML 3.0 et 2.1 concordent toujours. Un changement de rôle se
  lit `became an attribute (was a dimension)`.
- **Une conversion, deux lignées.** Le fichier de provenance et
  `store record` construisaient chacun la lignée, avec des réglages
  différents : leurs racines différaient, et aucune ne contenait les règles de
  correspondance, les fichiers `reuse_from` ni le CSV `key_from`. `convert()`
  la construit maintenant une seule fois, avec chaque fichier d'entrée
  (`ConversionResult.lineage()`), et `store lineage --check rules.toml` voit
  un fichier de règles modifié. Les racines de lignée enregistrées avant ce
  changement diffèrent de celles enregistrées maintenant.
- **Entités.** Un fichier DDI dont le DOCTYPE déclare des entités était lu
  sans elles : le texte qu'elles remplaçaient était perdu sans avertissement.
  Il est maintenant refusé avec le code de sortie 1, partout où un fichier DDI
  est lu : `convert`, `inspect`, `search`, `batch`, `--questionnaire`,
  `--validate-input` et le bac à sable. Un DOCTYPE qui ne fait que nommer une
  DTD externe est toujours lu ; la DTD n'est jamais chargée. Une bombe ou une
  boucle d'entités que la bibliothèque XML arrête la première (lxml 6.2 et
  suivants) reçoit le même message, et non « is it a valid XML file? ».
- **`--validate-input`** se terminait par une trace d'appels quand libxml2
  échouait pendant la vérification du schéma ; c'est maintenant une erreur
  d'une ligne.
- **Le bac à sable** signalait un plantage à son plafond de mémoire par un
  simple signal ; SIGSEGV, SIGABRT et SIGBUS disent maintenant que l'analyseur
  a très probablement atteint sa limite de mémoire.
- **Signature.** Une tâche de CI sans `id-token: write` recevait une trace
  d'appels Python ; elle reçoit maintenant `No identity to sign with`, avec la
  raison de Sigstore. `verify-signature` disait `does not hold` pour tout
  échec, même sans avoir rien vérifié ; il distingue maintenant une racine de
  confiance hors d'atteinte (la vérification a besoin du réseau), un fichier
  qui n'est pas un paquet Sigstore, et une signature qui ne tient pas. `sign`
  vérifie chaque fichier avant d'en signer un seul : un fichier manquant ne
  laisse plus signés ceux qui le précèdent. `--bundle` a une aide, et l'aide
  de `--issuer` est dans les deux langues.
- **Sorties.** Un `output_sdmx` ou un `output_prov` qui nomme un fichier
  d'entrée le remplaçait ; il est maintenant refusé avant toute lecture. Un
  dossier de sortie absent, ou une écriture qui échoue, est une erreur d'une
  ligne au lieu d'une trace d'appels, et `ddi2sdmx batch` fait les autres
  conversions quand l'une échoue, de quelque façon que ce soit. Le même
  fichier donné pour deux sorties est refusé aussi, au lieu que la seconde
  écrase la première.
- **Liens de recherche entre fichiers.** Le lien d'une variable vers une
  question, une liste de codes ou un concept contenus dans un autre fichier
  indexé, comme un questionnaire à part, ne menait nulle part. `--related` et
  `--dot` le suivent maintenant jusqu'à ce fichier, et le montrent des deux
  côtés.
- **Petites corrections trouvées en écrivant le cours.**
  - *Provenance.* `prov trace` trouve la DSD, le schéma de concepts et le
    Dataflow. Les entités des variables et des listes de codes ne dérivent que
    du fichier où elles ont été lues. L'aide de `--output-prov` dit que `.json`
    donne aussi du JSON-LD.
  - *Vagues.* `convert(dataflow_id=...)` écrit un Dataflow, comme
    `--dataflow-id`. `Codelists`, dans le résumé, compte les listes de codes
    écrites : celles de la vague choisie, moins celles réutilisées. Une DSD
    de toutes les vagues est nommée d'après son ID, et non d'après la
    première vague. `inspect --write-config` avec `--physical-instance` écrit
    cette vague sans la commenter, et sa date respecte `SOURCE_DATE_EPOCH`.
    Les aides de `--agency` et `--dsd-id` disent leur valeur par défaut.
  - *Réutilisation.* Réutiliser tous les concepts n'écrit plus de schéma de
    concepts vide, dans les trois formats. `suggest` affiche son en-tête une
    seule fois et saute ce qui est déjà réutilisé. Les erreurs de
    réutilisation nomment l'option de la ligne de commande, et disent quand
    seule la version diffère.
  - *Règles de correspondance.* `mapping` dit quand aucune règle de dimension
    ne s'applique et que le choix par défaut vaut, et quand des règles
    d'attribut ne changent rien sans règle de dimension.
    `when.representation` ignore la casse. `--key-from` reconnaît les noms de
    colonnes comme `--dimension`, et `Key from data` suit l'ordre du fichier
    DDI. `mapping` a une aide pour `--physical` et `--physical-instance`.
  - *Magasin.* Les commandes de lecture acceptent un préfixe unique d'une
    racine, et refusent un `--db` qui n'existe pas. `as-of --output-sdmx`
    respecte `SOURCE_DATE_EPOCH` et accepte `--prepared`. `lineage` affiche
    d'abord le nom d'un nœud. `content_ids()` ne liste pas de Dataflow quand
    aucun n'est écrit : les racines des conversions sans `--dataflow`
    changent.
  - *Registre et lots.* `apply` sans `--yes` n'écrit rien et vérifie quand
    même les identifiants, l'agence et les remplacements. `--create-agency`
    dit quelle agence il ajoute, ou ajouterait. `batch` nomme son exécuteur,
    et `--workers` a une aide. Avec une langue anglaise, les commandes
    n'affichent plus la moitié française de leur aide.
  - *Recherche.* Plus rien ne se termine en silence avec le code 0 : ni
    fichier ni index, un `--db` qui n'existe pas, une clé absente de l'index,
    et `--dot` sans `--related` sont des erreurs. `--chose` vérifie sa clé et
    demande une requête. `--related` affiche `-> codelist CLÉ` et
    `<- codelist of CLÉ`. `Catalog` est exporté par `ddi2sdmx.search`, avec
    un exemple juste. `--limit` et `--json` ont une aide. Indexer un fichier
    SDMX dit que ce n'est pas un fichier DDI.
  - *Fichiers non fiables.* `--validate-input` compte chaque problème dans
    sa ligne `... and N more`, et vérifie aussi le fichier `--questionnaire`.
    Les erreurs du bac à sable nomment le fichier tel qu'il a été donné. Les
    erreurs de limite de taille et d'objets nomment chaque façon de relever
    la limite. La documentation dit que le bac à sable ne peut écrire dans
    aucun fichier : il pourrait encore en créer un vide.

- **Corrections de conception.**
  - *IDs de vague.* L'ID de DSD par défaut d'une vague venait de son titre
    dans la langue de `--lang`, si bien que le même fichier donnait d'autres
    IDs avec `--lang fr`. Il vient maintenant du premier titre de la vague
    dans le fichier, quel que soit `--lang`.
  - *Fichiers de même nom.* Deux entrées de même nom dans des dossiers
    différents avaient une seule entité de provenance ; la seconde est
    maintenant `source_LFS_2`. `store lineage --check` accepte l'une ou
    l'autre entrée de ce nom. Dans `search`, un fichier de même nom venu d'un
    autre dossier remplace celui indexé avant, avec un avertissement qui nomme
    les deux dossiers, et ses retours partent avec lui. Réindexer `a_b.xml` ne
    touche plus `axb.xml`.
  - *Questions dans la provenance.* Un concept dont le texte vient d'une
    question dérive maintenant de cet élément QuestionItem, avec sa plage
    d'octets, dans le fichier `--questionnaire` quand il en vient.
  - *Un `--registry` faux.* Une URL de registre qui répondait 404 par une
    page Web était lue comme « pas encore dans le registre ». `plan` et
    `apply` s'arrêtent maintenant avec
    `answered 404 with a web page, not an SDMX answer: check --registry`.
  - *Erreurs de `batch`.* La première ligne d'une conversion échouée
    s'affichait deux fois, sur la ligne `FAIL` puis dans l'erreur standard.
    L'erreur standard ne montre plus que la suite du message, en retrait.
  - *`--key-from` inutilisé.* Avec des dimensions données (`--dimension`,
    `dimensions` ou une règle), `--key-from` était ignoré sans rien dire ;
    un avertissement dit maintenant qu'il n'est pas utilisé.
  - *L'entraînement de la recherche dérivait.* Chaque `--train` partait des
    poids laissés par le précédent, classait avec eux, et tirait chaque poids
    vers zéro : entraîner de nouveau sur les mêmes choix changeait encore
    l'ordre, et les indices qui ne départageaient aucun résultat perdaient
    quand même du poids. L'entraînement classe maintenant avec les poids par
    défaut, part d'eux et y est ramené : les mêmes choix donnent les mêmes
    poids.
  - *Les limites ne nommaient aucune option.* `max_objects` et les plafonds
    du bac à sable ne se fixaient que dans un fichier de configuration ou en
    Python. L'erreur de chaque limite nomme maintenant son option, sa clé de
    configuration et son champ d'`InputLimits`.

- **Les exemples fournis sont du DDI-L 3.3 valide.** `LFS.xml` et
  `Ireland_LabourSurvey.xml` donnaient l'ID, l'agence et la version en
  attributs, ce que le schéma DDI ne permet pas : `--validate-input` les
  refusait. Ils les donnent maintenant en `r:Agency`, `r:ID` et `r:Version`,
  avec l'agence `ie.cso` sous la forme de domaine inversé que demande DDI, des
  catégories propres et une relation de données. Le SDMX écrit avec
  `--agency IE_CSO` ne change pas ; sans `--agency`, l'agence est maintenant
  `ie.cso`. Les pages du cours montrent les nouveaux numéros de ligne, plages
  d'octets et empreintes. Le module 14 vérifie un fichier valide, puis une
  copie avec un ID d'agence SDMX, que le schéma refuse.
- **La provenance nommait les éléments réutilisés par des URN absentes du
  message.** Avec `--reuse`, `--reuse-concept` ou des règles de
  correspondance qui réutilisent, la provenance donnait à une liste de codes
  réutilisée, à ses codes et à un concept réutilisé des URN locales
  (`AGENCY:CL_FREQUENCY(1.0.0)`). Elle les nomme maintenant comme le message
  y renvoie (`SDMX:CL_FREQ(1.0)`).

- **Les deux lecteurs divergeaient sur un fichier abîmé.** Quand un objet
  n'avait pas de `r:Agency` propre et que le `r:Agency` de l'élément englobant
  venait après lui, le lecteur lxml trouvait cette agence et le lecteur Rust
  non : la provenance donnait des URN DDI différents. Un lecteur en flux ne
  peut pas lire en avance : le lecteur Rust confie maintenant un tel fichier au
  lecteur lxml. Trouvé par le test de fuzzing structurel ; le fichier est dans
  le corpus rejoué.
- **Les scores de mutation comptaient les blocages comme détectés.** Les
  mutants dont les tests ouvraient un magasin SPARQL sur disque se bloquaient
  (les fils de RocksDB ne survivent pas au `fork` de mutmut) et étaient
  notés « timeout », compté comme détecté. Ces tests sont maintenant exclus
  des exécutions de mutation : le score est honnête.
- **`Store.close()` perdait des objets non enregistrés.** Les objets rangés
  avec `put()` ou `put_message()` sans version publiée étaient perdus à la
  fermeture, faute de validation. La fermeture valide maintenant, et `Store`
  s'utilise dans un bloc `with`.
- **Python 3.15.** Sous Python 3.15, le bac à sable perdait son message
  d'erreur quand un fichier atteignait la limite de mémoire : la vérification
  lisait `/proc/self/status` comme du texte, et 3.15 ne charge plus d'avance le
  codec nécessaire, si bien que son import manquait lui-même de mémoire. Elle
  lit maintenant des octets. 3.15 est désormais une version prise en charge,
  avec son classificateur : toute la porte passe sur 3.15.2, et les tests sans
  GIL sur 3.15.2t, et leurs tâches de CI, comme celles des autres versions,
  doivent réussir pour une fusion. atheris (fuzzing, développement seulement)
  n'existe pas encore pour 3.15 et y est ignoré.
- **Windows.** La vérification des types échouait sous Windows (signaux et
  `resource` propres à POSIX dans le bac à sable), et `tests/test_limits.py`
  ne pouvait pas y être importé. Les tests, scripts et démos sont maintenant
  vérifiés aussi, pour Linux et pour Windows.
- **Python sans GIL.** ddi2sdmx ne s'installait pas sur un Python sans GIL :
  orjson, alors dépendance, n'y a pas de version. orjson est maintenant dans
  l'extra `fast`, et le module `json` standard écrit les mêmes octets sans lui.
  Des tâches de CI construisent le lecteur Rust pour Python 3.14t et 3.15t et y
  lancent les tests utiles, et la publication fournit sa roue pour chacun.
- **Trouvé par les preuves et le fuzzing.** La vérification des versions
  acceptait des versions que le schéma SDMX refuse (`1.2.3.4`) ; le lecteur Rust
  acceptait un nom d'espace de noms à deux `#` que libxml2 refuse ; un ID DDI
  contenant un caractère interdit dans un IRI cassait la provenance ; le calcul
  des plages d'octets s'arrêtait sur certains encodages.
- Les fichiers DDI-L sont analysés de façon sûre : sans expansion d'entités,
  sans accès réseau, sans arbres géants. Le XML mal formé est maintenant une
  erreur ; auparavant, un fichier abîmé pouvait perdre des données sans le dire.
- Chaque objet d'un schéma DDI-L hérite maintenant de l'organisme du schéma
  dans son URN DDI (provenance). Avant, seul le premier en héritait : libérer
  les objets lus supprimait aussi le `r:Agency` du schéma.
- DDI-L 3.1 fonctionne réellement : `CodeScheme`, `l:Code` avec `l:Value` et
  `l:CategoryReference`, `r:CodeSchemeReference` et références dans l'espace `l:`.
- Les entrées dans une autre version de DDI-Codebook, en DDI-L 3.0 et en
  SDMX-ML reçoivent une erreur qui nomme le format.
- `--validate` analyse la sortie avec un analyseur durci et refuse tout DOCTYPE
  (avant, il utilisait l'analyseur par défaut de lxml).
- Limites d'entrée : les fichiers de plus de 2 Go (`max_input_mb`) et ceux de
  plus de 10 millions d'objets DDI (`max_objects`) sont refusés. `--sandbox`
  analyse dans un processus séparé, limité en mémoire et en temps de calcul, qui
  ne peut pas créer de fichiers et répond en JSON simple. Même sortie, sans coût
  mesurable.
- Les IDs perdent leurs accents (`Géographie` donne `CL_GEOGRAPHIE`) et ne
  dépendent plus de la langue de sortie.
- La sortie SDMX est maintenant du SDMX-ML 3.0 valide. Elle utilisait des
  constructions SDMX 2.1 (`str:Concepts`, `isFinal`, `assignmentStatus`) que le
  schéma 3.0 rejette.
- `--validate` valide réellement : avec le schéma officiel SDMX-ML 3.0.0 (fourni),
  puis pour les IDs en double et les références non résolues. `sdmx1` n'est plus
  nécessaire ; s'il est installé, il sert de vérification supplémentaire.
  Auparavant, des fichiers invalides étaient déclarés valides.
- Les IDs sont uniques. Les conflits reçoivent `_2`, `_3`... Auparavant, les gros
  fichiers produisaient des IDs en double et des dimensions pouvaient pointer vers
  la mauvaise liste de codes.
- Les IDs de code conservent les valeurs des données : `"1"` reste `"1"` (était
  `"_1"`) et la casse est conservée. Les IDs de concepts et de composantes
  commencent toujours par une lettre (préfixe `X_` au besoin).
- `--lang` choisit maintenant le libellé dans cette langue dans le fichier DDI-L,
  au lieu de marquer le premier libellé trouvé.
- L'heure `Prepared` de l'en-tête est réelle (était fixée au 2026-01-01) et l'ID
  du message est l'empreinte du contenu (il était toujours le même). Les IDs d'organisme, d'expéditeur et de DSD sont nettoyés.
- La provenance utilise l'organisme résolu, encode les URI correctement et
  enregistre le nom et le SHA-256 de chaque fichier source au lieu de son chemin
  absolu.
- Les fichiers d'entrée sont fermés quand l'analyse s'arrête tôt.

#### Ajouté

- **Options de limite.** `convert` et `inspect` prennent `--max-objects`,
  `--sandbox-memory-mb` et `--sandbox-cpu-seconds`, nommées comme leurs clés
  de configuration ; `inspect` prend aussi `--max-input-mb` et `--sandbox`, et
  `inspect_file()` prend `sandbox` et `limits` : un fichier peut donc être
  examiné sous les limites de sa conversion.
- **`store record --recorded-at HEURE`** enregistre un fait à une autre heure
  que maintenant, pour rejouer un historique en ligne de commande, comme
  `Store.record(..., recorded_at=...)` en Python. Les heures d'enregistrement
  doivent toujours avancer.
- **Tableaux agrégés (`nCube` DDI-Codebook).** `--ncube`
  (`convert(ncube=...)`, clé de configuration `ncube`) construit la DSD d'un
  tableau, comme dans le tableau 5 du rapport de la CEE-ONU : ses `dmns`
  donnent les dimensions dans l'ordre de `@rank`, une dimension temporelle
  devient `TIME_PERIOD`, `OBS_VALUE` est nommé d'après la variable de sa
  `measure`, et l'unité, la méthode d'agrégation et l'échelle de la mesure
  deviennent les attributs `UNIT_MEASURE`, `AGGR_METH` et `UNIT_MULT`.
  `UNIT_MEASURE` et `UNIT_MULT` réutilisent les concepts inter-domaines SDMX,
  et `UNIT_MULT` les codes de `SDMX:CL_UNIT_MULT`. La provenance relie chaque
  attribut au nCube. `inspect` liste les tableaux, `inspect --ncube` montre
  les composantes d'un tableau, `inspect --write-config` les écrit en lignes
  `ncube` commentées, et `mapping --ncube` essaie les règles sur les
  variables d'un tableau. Sans `--ncube`, un fichier qui contient des
  tableaux est converti comme avant, avec un avertissement qui les nomme.
- **DDI-Codebook 2.6.** Les fichiers dans l'espace de noms
  `ddi:codebook:2_6` sont lus comme les 2.5. Aucun schéma 2.6 n'est encore
  fourni : `--validate-input` refuse donc un fichier 2.6 avec un message au
  lieu de le vérifier avec le schéma 2.5.
- **Métadonnées de référence.** `--output-msd` et `--output-metadata`
  (`convert(output_msd=..., output_metadata=...)`, clés de configuration du
  même nom) écrivent la documentation d'étude d'un fichier DDI-Codebook
  (`docDscr` et `stdyDscr`) ou d'une étude DDI-L en métadonnées de référence
  SDMX, comme dans la section 4.3 du rapport de la CEE-ONU. Les deux sont en
  SDMX-ML 3.0. Le premier fichier contient un schéma de concepts,
  `CS_DDI_C_MSD`, une structure de métadonnées, `DDI_C_MSD`, et un flux de
  métadonnées. Le second est un rapport `GenericMetadata` dont la cible est
  le Dataflow, ou la DSD, de la même exécution. La structure de métadonnées
  est propre à ddi2sdmx, écrite d'après le rapport et le schéma
  DDI-Codebook 2.5. Elle a 64 attributs, nommés en anglais et en français,
  sur deux niveaux : cinq groupes (`DOC_CITATION`, `CITATION`, `STDY_INFO`,
  `METHOD`, `DATA_ACCS`) contiennent les textes, comme le Data Explorer de
  .Stat les affiche. La structure et son schéma de concepts ont leur propre
  version, 1.0.0 (`MSD_VERSION`), qui ne change que si la structure change ;
  le flux de métadonnées et le rapport prennent celle de la DSD. `plan`, et
  `apply` sans `--yes`, n'écrivent aucun des deux fichiers. Les traductions
  d'un élément donnent une seule occurrence dans les deux langues. Les
  textes pour lesquels la structure n'a pas d'attribut sont listés dans un
  avertissement, et le rapport est vérifié avec la structure selon les
  règles de la section 4.3.5 du rapport. De DDI-L 3.1 à 3.3, une table de
  correspondance porte vers la même structure les textes d'un `StudyUnit`
  ou d'un `Group`, et de la `DataCollection`, de la `Methodology`, des
  `ProcessingEvent`, de l'`Archive` et de la citation de la `DDIInstance`
  qu'il utilise. L'étude est le `StudyUnit` de la vague quand une vague est
  connue, sinon le seul `Group` du fichier, la `TopLevelReference` ou le
  seul `StudyUnit` ; avec plusieurs études et rien de cela, le rapport est
  vide et un avertissement demande de choisir une vague. Le Group complète
  ce qui manque à l'étude d'une vague, et les textes DDI-L sans attribut
  sont listés comme ceux de DDI-Codebook (`StudyUnit/Purpose`). Cette
  seconde lecture en flux d'un fichier DDI-L n'a lieu que si des
  métadonnées de référence sont demandées, dans le processus séparé avec
  `--sandbox`. Les nouveaux modules `ddi2sdmx.metadata` et
  `ddi2sdmx.frontends.lifecycle_study`, le champ `ConversionResult.metadata`
  et `convert(metadata=True)`, qui le construit sans écrire de fichier,
  donnent la même chose en Python, et une nouvelle page du guide
  l'explique. Pour les registres, `ddi2sdmx.metadata_formats` écrit le
  rapport en SDMX-JSON 2.0 (vérifié avec le schéma de métadonnées
  SDMX-JSON 2.0.0 fourni) et dans le SDMX-CSV de la suite .Stat, et la
  structure en SDMX-ML 2.1, avec l'annotation `METADATA` qui y relie une
  DSD. `plan --metadata` et `apply --metadata` les publient avec la DSD.
  Sur FMR : la DSD, puis `DDI_C_MSD`, ses concepts et le flux de
  métadonnées (ajoutés, jamais remplacés), puis le rapport SDMX-JSON au
  point d'accès des métadonnées de FMR (`--metadata-url` ; pas encore
  essayé sur un vrai FMR). Sur la suite .Stat, comme le fait son Data
  Lifecycle Manager : `DDI_C_MSD` en SDMX-ML 2.1, la DSD avec son
  annotation `METADATA`, l'initialisation du Dataflow, puis le rapport
  SDMX-CSV par le service Transfer (`--transfer-url`, `--dataspace`,
  `--wait`). La structure et ses concepts sont nommés en anglais et en
  français quel que soit `--lang`, si bien que la version 1.0.0 est la même
  pour toutes les exécutions : une copie identique dans le registre n'est
  pas renvoyée, et une copie différente est refusée.
  `ddi2sdmx.registry.reference` et `ApplyResult.steps` donnent la même
  chose en Python.
- **Un cours de formation.** Un nouvel onglet Apprendre, en anglais et en
  français, enseigne `ddi2sdmx` pas à pas, sur le modèle du cours de ddi-l :
  des modules avec des objectifs d'apprentissage numérotés, des exercices
  aux réponses repliées, un quiz et une liste « Faites le point », plus un
  aide-mémoire, un guide de l'instructeur et une page de corrigés générée à
  partir des modules. Le niveau 1 (Fondements, modules 1 à 5) couvre DDI et
  SDMX, l'installation, `inspect`, une première conversion, les langues, les
  formats et les fichiers de configuration. Le niveau 2 (Compétences
  pratiques, modules 6 à 10) couvre les vagues d'enquête et les séries, la
  réutilisation de listes de codes et de concepts, les règles de
  correspondance et la clé tirée des données, la provenance, et les versions
  reproductibles gardées dans un magasin. Le niveau 3 (Mise en pratique,
  modules 11 et 12) couvre les exécutions par lots, la version suivante
  selon le versionnage sémantique de SDMX, la publication dans FMR ou .Stat
  Suite, et un projet de synthèse de trois projets avec leurs grilles
  d'évaluation. Trois modules facultatifs (13 à 15) couvrent la recherche,
  les fichiers venus de l'extérieur et la signature. Chaque commande et
  exemple Python des pages du cours s'exécute dans les tests, et sa sortie
  doit correspondre à la page. Le cours remplace les pages Démarrer :
  l'installation et la première conversion sont maintenant les modules 2 et
  4.
- **Des diagrammes tirés de vraies conversions.** La page d'accueil, les
  pages de concepts, le guide et le cours montrent ce que fait `ddi2sdmx`
  des fichiers du cours : les objets de `LFS.xml`, la DSD qu'il devient,
  quel objet DDI donne quel artefact SDMX, la provenance d'une dimension,
  une DSD par vague d'une série, et une séance au terminal.
  `scripts/gen_figures.py` les produit en lançant les conversions, en
  anglais et en français, et la construction de la documentation échoue si
  l'un d'eux n'est plus à jour.
- **Le rapport de la CEE-ONU sur le site.** Une nouvelle page des Concepts,
  « Le rapport de la CEE-ONU sur SDMX et DDI », dit qui a rédigé le rapport
  (une équipe du Groupe de haut niveau sur la modernisation de la
  statistique officielle, HLG-MOS), comment le travail de l'équipe depuis
  2024 y a mené et ce qu'elle prévoit ensuite, résume ce que recommande le
  rapport, lequel de ses trois cas d'usage couvre `ddi2sdmx`, et où trouver
  l'outil qu'il décrit pour les métadonnées de référence. Le README y
  renvoie. Le site héberge le
  rapport (PDF, CC BY 4.0) et deux de ses figures, avec mention de la
  source. Le code de cet outil est disponible auprès de son auteur sur
  demande, comme le dit le rapport : il n'est donc pas redistribué.
- **DCAT et catalogues de données.** Une nouvelle page des Concepts dit
  comment les métadonnées de référence et les structures SDMX correspondent
  aux propriétés d'une fiche de catalogue DCAT (DCAT 3, DCAT-AP 3.0.0,
  StatDCAT-AP) : quels textes d'étude sont des valeurs DCAT tels quels,
  lesquels un catalogue veut comme ressources de ses propres vocabulaires,
  et lesquels n'ont pas de propriété DCAT. ddi2sdmx ne lit ni n'écrit
  toujours pas de DCAT ; la recette Python de la page construit une fiche
  avec rdflib, et un test l'exécute.
- **ddi-l et ddigraph.** Une nouvelle page du Guide, *Utiliser ddi2sdmx
  avec ddi-l et ddigraph*, dit ce que fait chacun des trois paquets frères.
  Elle construit une étude avec ddi-l, la convertit, et joint la provenance
  à l'export RDF de ddigraph par URN DDI : une seule `ddi2sdmx prov query`
  trouve alors la question derrière chaque dimension et attribut SDMX. La
  page d'accueil et le README y renvoient.
- **`ddi2sdmx demo --with-inputs`** écrit aussi les fichiers DDI d'exemple :
  `LFS.xml`, `Ireland_LabourSurvey.xml` et `Survey_series.xml`, une petite
  série de deux vagues maintenant fournie avec le paquet. Le cours les utilise.

- **Assurance qualité.** Une nouvelle page (À propos → Assurance qualité, en
  anglais et en français) présente les sortes de tests, chaque porte avec son
  outil et son seuil, la définition de « terminé », les listes de relecture et
  de publication, et les procédures pour la mutation, les tests instables, la
  couverture et la sécurité ; le modèle de PR la suit.
  `scripts/quality_report.py` affiche les mesures (tests par sorte, couverture
  des lignes et des branches, score de mutation, complexité, docstrings de
  l'API publique, lint, taille), et la CI les ajoute au résumé de la tâche de
  test.
- **Audit des dépendances et porte de mutation.** Chaque passage de la porte
  vérifie le fichier de verrouillage avec `pip-audit` (aucune vulnérabilité
  connue aujourd'hui) ; Dependabot surveille aussi les crates du lecteur Rust.
  Les tests de mutation couvrent tout le paquet (86,7 % des 11 933
  mutants détectés le 2026-11-22) et tournent chaque semaine dans la CI, en
  quatre tranches parallèles, en échouant sous le score enregistré ; le
  rapport donne le score par module. La CI exécute les tests de propriété avec
  400 exemples chacun. Des fichiers de référence fixent la provenance à
  l'octet près.
- **Scénarios de comportement (Gherkin).** `tests/features/` décrit, en
  anglais simple, ce qu'un utilisateur peut faire : convertir, libellés
  bilingues, vagues, fichiers de configuration, formats de sortie, sortie
  reproductible, erreurs claires, provenance, plan et publication dans un
  registre, et fichiers non fiables (23 scénarios). pytest-bdd les exécute avec
  le reste de la suite (`tests/test_features.py`), par la vraie ligne de
  commande.
- **Site de documentation.** Deux sites, en anglais sur
  <https://pbisson44.github.io/ddi2sdmx/> et en français sur
  <https://pbisson44.github.io/ddi2sdmx/fr/>, construits avec Zensical (extra
  `ddi2sdmx[docs]`), avec un sélecteur de langue qui garde votre page. Une page
  d'accueil, des pages courtes par tâche (démarrer, guide, concepts, référence,
  à propos), une référence de la ligne de commande générée, les clés de
  configuration, les notes de version, et une référence de l'API tirée des
  docstrings dans la langue du lecteur. La porte construit les deux en mode
  strict : un lien brisé la fait échouer.

- **Règles, preuves et allers-retours.** `--mapping regles.toml` choisit les
  dimensions et les éléments réutilisés à partir de règles typées ; `ddi2sdmx
  prove` prouve avec Z3 que les IDs et versions respectent les motifs du schéma
  SDMX-ML 3.0 ; la relecture du SDMX-ML 3.0 vérifie que l'écriture ne perd rien.
- **Des versions vérifiables.** Constructions reproductibles vérifiées, SBOM
  CycloneDX, attestations de provenance SLSA ; la CI peut tourner sur un
  exécuteur auto-hébergé (variable `CI_RUNNER`).
- **Publications automatiques.** Une poussée sur `main` dont la version n'a
  pas encore d'étiquette la publie : le lecteur Rust d'abord si sa version
  est nouvelle, puis ddi2sdmx, sur PyPI par publication de confiance, puis
  les étiquettes et une publication GitHub dont les notes sont la section du
  CHANGELOG de la version (`.github/workflows/release.yml`).
  `scripts/release.py` refuse, avant toute construction, une version sans
  section dans le CHANGELOG ou un extra `fast` qui fixe un lecteur Rust non
  publié. Une étiquette poussée publie toujours son paquet seul, et une
  exécution à la main est un essai à blanc sur TestPyPI.
- **Fuzzing, contrats et seuil de mutation.** Un banc atheris et des dommages
  structurels partagent un oracle ; les entrées trouvées sont rejouées ; les
  fonctions d'ID ont des contrats vérifiés par Hypothesis et CrossHair.
- **Provenance à l'octet, interrogeable et signée.** Chaque élément DDI de la
  provenance porte sa plage d'octets dans le fichier, calculée par le lecteur
  Rust ou par expat avec le même résultat ; l'activité nomme la racine d'une
  lignée de Merkle (entrées, paramètres, artefacts, octets de sortie), que
  `ddi2sdmx store record` garde et que `store lineage --check` vérifie ;
  `ddi2sdmx prov load|query|trace` interroge en SPARQL plusieurs conversions
  (extra `ddi2sdmx[sparql]`) ; `ddi2sdmx sign` et `verify-signature` signent les
  sorties avec Sigstore, sans clé (extra `ddi2sdmx[sign]`).
- **Sortie canonique, identifiants de contenu et second rédacteur.**
  `--canonical` écrit du XML canonique 2.0 ou du JSON compact trié ;
  `result.content_ids()` donne l'empreinte BLAKE3 du message et de chaque
  artefact ; `render_stream` écrit le SDMX-ML 3.0 un artefact à la fois ;
  `generated.cross_check` (extra `ddi2sdmx[crosscheck]`) réécrit chaque message
  à partir du XSD officiel et liste les différences.
- **Conversion incrémentale et parallèle :** `--cache-dir` réutilise les
  documents déjà lus (empreinte du contenu) ; `ddi2sdmx batch` lance plusieurs
  configurations en parallèle.
- **Un magasin de versions :** `ddi2sdmx store` garde les structures adressées
  par contenu et bitemporelles (validité et enregistrement ; une correction
  n'efface rien). `SharedSettings` (extra `coedit`) permet de modifier à
  plusieurs les paramètres d'une conversion (CRDT).
- **Recherche multi-fichiers, bilingue et tolérante :** `ddi2sdmx search` et
  `Catalog` indexent variables, codes, concepts et questions (SQLite FTS5, sans
  accents), corrigent les fautes, apprennent les paires de mots anglais-français
  des libellés bilingues, peuvent classer par vecteurs, apprennent le classement
  des choix notés et montrent les liens de chaque variable en graphe.
- **Propositions de Claude :** `ddi2sdmx suggest --ai` (extra `ddi2sdmx[ai]`)
  demande à Claude des dimensions et des listes de codes et concepts à
  réutiliser. La réponse est limitée aux vrais candidats et revérifiée ; les
  propositions sont affichées pour relecture, jamais appliquées. Seules des
  métadonnées sont envoyées.
- **Les dimensions à partir des données :** `--key-from donnees.csv` trouve
  chaque ensemble minimal de colonnes qui identifie chaque ligne (recherche
  exacte) et retient comme dimensions le plus petit fait de variables codées.
- **Réutilisation de listes de codes et de concepts existants :** `ddi2sdmx
  suggest` propose ceux du COG SDMX (intégré) ou d'un export de registre, avec la
  justification ; `reuse_codelists` / `reuse_concepts` dans la configuration les
  font référencer au lieu de copier. Les trois formats et la validation gèrent
  ces références externes.
- **Validation de l'entrée et du modèle.** `--validate-input` vérifie le fichier
  DDI avec le schéma officiel de la DDI Alliance pour sa version, maintenant
  fourni (DDI-L 3.1, 3.2, 3.3 et DDI-Codebook 2.5.1, CC BY 4.0). `--validate`
  vérifie aussi les règles du modèle d'information SDMX (`IM-REF-CODELIST`,
  `IM-HIERARCHY`...) sur le contenu avant l'écriture, pour tous les formats. Un
  test réel vérifie que FMR accepte ce qui passe et refuse aussi les références
  cassées.
- **Un lecteur Rust pour DDI-L** (`pip install 'ddi2sdmx[fast]'`, paquet
  `ddi2sdmx-core`) : la série de démonstration de 66 Mo se convertit en 0,84 s au
  lieu de 1,93 s. Il donne le même document que le lecteur Python, numéros de
  ligne compris, et rend à lxml tout fichier qu'il ne peut pas lire exactement
  comme lui. Vérifié sur chaque fichier de test, des enquêtes aléatoires et des
  milliers de fichiers abîmés. `DDI2SDMX_CORE=off` le désactive.
- **Provenance par élément.** Chaque liste de codes, code, concept, dimension et
  attribut SDMX est une entité PROV-O nommée par son URN SDMX et dérivée de son
  élément DDI (URN DDI, fichier et ligne). L'activité enregistre la version de
  l'outil et tous les paramètres ; les entrées ont des sommes SHA-256 et BLAKE3.
  `--output-prov x.jsonld` écrit du JSON-LD. Même entrée et même heure : mêmes
  octets de provenance.
- **Publication dans un registre :** `ddi2sdmx plan` compare une conversion avec
  la dernière version de la DSD dans un Fusion Metadata Registry ou une .Stat
  Suite, évalue chaque changement selon le versionnage sémantique SDMX (majeur,
  mineur, correctif) et propose la version suivante ; `ddi2sdmx apply --yes`
  publie avec elle (SDMX-ML 3.0 vers FMR, SDMX-ML 2.1 vers .Stat). Il n'écrase
  jamais un contenu différent déjà publié à cette version. Sur FMR, il choisit
  lui-même `Append` ou `Replace` et, avec `--create-agency`, ajoute un organisme
  manquant. Testé avec FMR 12.5. Les identifiants viennent uniquement des variables d'environnement
  `DDI2SDMX_REGISTRY_*`. Extra : `ddi2sdmx[registry]`.
- **Entrée DDI-Codebook 2.5.** `var` devient une variable, `catgry` ses codes,
  `qstnLit` le texte de sa question et chaque `fileDscr` une vague. `inspect`
  fonctionne aussi.
- **Plus de formats de sortie :** `--format sdmx-ml-2.1` et
  `--format sdmx-json-2.0` (clé de configuration `format`), chacun validé avec
  son schéma officiel, fourni. Le contenu est décidé une fois et il est le même
  dans tous les formats.
- **Une architecture en chaîne :** des lecteurs (`ddi2sdmx.frontends`) lisent
  chaque norme d'entrée dans un modèle commun (`ddi2sdmx.model`) ; les étapes
  (`ddi2sdmx.passes`) et le planificateur ne travaillent que sur ce modèle ; des
  rédacteurs (`ddi2sdmx.backends`) écrivent chaque format de sortie. Une nouvelle
  norme ou un nouveau format, c'est un module et une entrée de registre. Les
  anciens chemins d'importation fonctionnent toujours.
- Les fichiers `DDIInstance` imbriqués standards sont lus, pas seulement les
  fichiers `FragmentInstance`.
- Sortie bilingue : `--lang en --lang fr` (ou `lang=["en", "fr"]`) écrit chaque
  nom et description dans chaque langue demandée présente dans le fichier. Une
  traduction manquante n'est jamais inventée.
- `--physical-instance` / `physical_instance=` construit la DSD d'une vague d'un
  fichier de série, par ID ou par titre.
- `--dataflow`, `--dataflow-id` : écrit un Dataflow qui pointe vers la DSD.
- `--artefact-version` : version de tous les artefacts écrits.
- `ddi2sdmx inspect FICHIER` : liste les vagues et les composantes avec leur rôle
  par défaut ; `--json` ; `--write-config` écrit une configuration TOML de départ.
- `ddi2sdmx convert --config FICHIER` : lit tous les paramètres en TOML ; les
  indicateurs de la ligne de commande l'emportent. Python :
  `ddi2sdmx.config.load_config()`.
- Les listes de codes hiérarchiques gardent leur structure (`str:Parent`).
- `ddi2sdmx --version` ; les avertissements s'affichent sur une seule ligne
  `Warning:`.
- `dimensions=[...]` / `--dimension NOM` pour choisir les dimensions de la DSD, et
  `time_dimension=True` / `--time-dimension` pour ajouter `TIME_PERIOD`. Un
  avertissement est affiché au-delà de 15 dimensions choisies automatiquement.
- Les listes de codes identiques sont écrites une seule fois, et les variables
  identiques (même nom, représentation et codes, ex. une par trimestre) deviennent
  une seule composante. `ConversionStats.n_merged` les compte.
- Le texte des questions trouvé dans le fichier DDI-L principal est lié, et pas
  seulement celui d'un questionnaire séparé.
- `plan_structure()`, `parse_document()` et `ddi2sdmx.transform.validate`.

#### Modifié

- **Le dépôt public est `pbisson44/ddi2sdmx`.** Les liens, le site de la
  documentation, à <https://pbisson44.github.io/ddi2sdmx/>, et l'`$id` du
  schéma de configuration y mènent. Seul ce dépôt publie des versions : les
  éditeurs de confiance (trusted publishers) de PyPI le nomment.
- **La correspondance suit le rapport de la CEE-ONU.** Le rapport de la
  CEE-ONU *Towards practical interoperability of SDMX and DDI for data
  integration* (novembre 2026) fait correspondre DDI à une structure de données
  SDMX (sa section 4.2, tableau 5). Deux conversions le suivent maintenant,
  pour DDI-L comme pour DDI-Codebook :
  - **L'ID SDMX d'un code est sa valeur**, la valeur de clé que contiennent les
    données (`r:Value`, `catValu`). Le nom de la Category DDI-L
    (`CategoryName`, comme `C30`) servait avant, si bien que les codes ne
    correspondaient plus aux valeurs des données. Les fichiers dont les
    Categories ont un nom reçoivent de nouveaux ID de codes.
  - **Une variable temporelle devient la dimension temporelle.** Une variable
    marquée `isTemporal="true"` (DDI-L) ou `temporal="Y"` (DDI-Codebook)
    devient `TIME_PERIOD`, nommée d'après elle, et ses codes sont laissés de
    côté, car les périodes SDMX ne sont pas des codes. La nommer avec
    `--dimension` en fait une dimension ordinaire ; `inspect` la montre avec le
    rôle `time`. Les deux lecteurs, lxml et Rust, lisent l'indicateur.

  La page de correspondance (Concepts) classe maintenant chaque
  correspondance (exacte, partielle, conditionnelle ou transformationnelle) et
  dit ce qui ne correspond pas, et pourquoi. Le rapport nomme ces quatre
  classes comme méthode, mais ne les attribue pas dans son tableau 5 : les
  classes de la page sont celles de ddi2sdmx.

- **La couverture compte les branches.** La porte mesure les lignes et les
  branches ensemble et échoue sous 98 % (c'était 95 %, lignes seulement) ; de
  nouveaux tests couvrent les trous qu'elle a montrés. Un test qui laisse un
  fichier ou une base ouverts échoue maintenant : environ 180 connexions sqlite
  restaient ouvertes, et `Catalog` est devenu un gestionnaire de contexte comme
  `Store`. pytest refuse les marqueurs et réglages inconnus, et un `xfail` qui
  passe. `parser.fragments.iter_fragments`, inutilisé, est retiré.
- **Porte de lint plus stricte.** ruff vérifie aussi le nommage
  (pep8-naming), l'accès aux membres privés, les docstrings au style Google,
  la complexité de McCabe (au plus 10 : `convert()` et onze autres fonctions
  ont été découpées en étapes nommées, au même comportement) et les règles de
  sécurité (bandit), sur `src`, `tests`, `scripts`, `fuzz` et `demo`.
  `FmrRegistry.submit_with_action()` est publique.
- **Noms publics et privés.** Chaque module déclare maintenant `__all__`, qui
  est l'API publique, et chaque module public figure dans la référence de l'API
  (nouvelles pages : Lire le DDI, Recherche). Les helpers partagés entre modules
  ont perdu leur soulignement et restent hors de `__all__` ; un `_nom` est
  maintenant privé à son module, ce que vérifie `tests/test_naming.py`, tests
  compris. Les modules internes (`parser` sauf `parse_document`, `transform`,
  `passes`, `keys`, `constants`) n'exportent rien. `SDMX_NS_MESSAGE`, `PROV_NS`
  et l'alias `_find_wave`, inutilisés, sont retirés ; les classes du modèle
  s'importent de `ddi2sdmx.model`, pas des modules du lecteur. Les tests sont
  regroupés par module (`tests/test_coverage.py` disparaît).
- **Lecture plus rapide.** libxml2 filtre maintenant les événements par balise,
  et Python ne voit que les objets utiles : convertir la série LFS d'Irlande de
  66 Mo prend 2,2 s au lieu de 3,6 s, avec la même mémoire stable (57 Mo au
  maximum).
- **Sortie reproductible.** La même entrée avec les mêmes paramètres donne des
  octets identiques. L'ID du message est maintenant une empreinte BLAKE3 des
  structures (il était aléatoire), et l'heure de l'en-tête vient de
  `--prepared` / `prepared=`, sinon de `SOURCE_DATE_EPOCH`, sinon de l'horloge.
  La provenance utilise la même heure.
- Des tests de propriétés (Hypothesis) vérifient, sur des enquêtes aléatoires,
  la validité, la reproductibilité, l'indépendance à l'ordre des Fragments,
  l'aller-retour de l'analyse et que le texte français n'est jamais inventé.
- **Python 3.11 ou plus récent est requis** (au lieu de 3.10). Le repli `tomli`
  est retiré.
- Les fichiers de configuration sont vérifiés par un modèle pydantic.
  `ddi2sdmx/schemas/config.schema.json` est son schéma JSON, et les
  configurations écrites par `inspect --write-config` commencent par une ligne
  `#:schema` : les éditeurs signalent les clés inconnues et les mauvais types
  pendant la saisie.
- Développement : une seule porte, `bash scripts/check.sh`, exécutée en local et
  par la CI (environnement verrouillé, ruff, `mypy --strict`, pymarkdown, pytest
  avec 95 % de couverture). Les versions des vérificateurs sont fixées
  exactement. Le Markdown est vérifié par pymarkdown au lieu de l'outil Node
  `markdownlint-cli2`. Les publications utilisent uv et publient des
  attestations PyPI.
- Développement : tests de mutation avec mutmut (`uv run mutmut run`, ou à la
  main dans GitHub Actions). Ils ont révélé des tests faibles dans le
  validateur, le plan de structure, `convert()` et les analyseurs ; ceux-ci ont
  maintenant des tests ciblés.
- `parse_data_relationships()` renvoie aussi les DataRelationships imbriqués dans
  un PhysicalInstance ou un LogicalProduct, pas seulement les Fragments de haut
  niveau.
- Le fichier est analysé en un seul passage, et non une fois par type d'objet.
- Seules les listes de codes utilisées par une variable sont écrites.
- Les trimestres de `ConversionStats.quarters` sont écrits `YYYY-Qn`.
- Les attributs sont rattachés à l'observation avec `usage="optional"` et ont un
  format texte correspondant à leur représentation DDI-L.

#### L'aperçu de mai 2026

- `convert()` transforme un fichier DDI-L 3.1/3.2/3.3 en définition de structure de données SDMX 3.0.
- Sortie de provenance PROV-O optionnelle via `output_prov`.
- Validation SDMX optionnelle via `validate=True` (nécessite `pip install 'ddi2sdmx[validate]'`).
- `MetadataIndex` pour la recherche plein texte, la découverte de concepts, la comparaison de trimestres et le classement des listes de codes.
- Commandes CLI `ddi2sdmx convert` et `ddi2sdmx demo`.
- Documentation bilingue (anglais et français).

<!-- --8<-- [end:fr-0-0-1] -->
