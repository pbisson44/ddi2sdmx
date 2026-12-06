# Developer Guide

This guide covers everything you need to contribute to `ddi2sdmx`.
Follow these rules to keep the code clean, testable, and easy to understand.

---

## Quick start

<!-- docs-test: skip a developer command: clones the repository and runs every check -->

```bash
git clone https://github.com/pbisson44/ddi2sdmx
cd ddi2sdmx
bash scripts/check.sh   # installs the locked environment, then every check
```

`scripts/check.sh` runs `uv sync --locked`, ruff (lint, naming, docstrings,
complexity, security, format), `mypy --strict` (as Linux, then as Windows),
pymarkdown on every tracked Markdown file, both documentation sites, the Rust
checks, and pytest with a 98% floor on line and branch coverage together. Any
warning fails the test that raises it, so a file or database a test leaves
open (`ResourceWarning`) does too; `pyproject.toml` lists the two warnings from
other libraries that are let through, and why. CI runs the same script, so a green local run means a green CI
run. CI runs it on Python 3.11 to 3.15, and each of those jobs must pass for a
merge. To run it on another Python locally, without
touching `.venv`: `UV_PROJECT_ENVIRONMENT=.venv-315 UV_PYTHON=3.15 bash
scripts/check.sh`. Extra arguments go to pytest: `bash scripts/check.sh -m "not slow"`.

**On Windows.** The `fast` extra builds the Rust reader from
`rust/ddi2sdmx-core`, and Rust on Windows links with Microsoft's C++ linker. If
`uv sync` stops with "linker `link.exe` not found", either skip the Rust reader
(ddi2sdmx then reads with lxml, and the tests that need the reader skip):

<!-- docs-test: skip a developer command for Windows: installs packages -->

```powershell
uv sync --all-extras --all-groups --no-install-package ddi2sdmx-core
```

or install the Visual Studio Build Tools with the C++ workload, open a new
terminal and sync again:

<!-- docs-test: skip installs the Visual Studio Build Tools on Windows -->

```powershell
winget install Microsoft.VisualStudio.2022.BuildTools --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

`scripts/check.sh` is a bash script: run it from Git Bash or WSL (its `cargo`
steps need the Build Tools too). Once `ddi2sdmx-core` is on PyPI, installing
`ddi2sdmx[fast]` needs no compiler: only building it from this repository does.

---

## Package layout

<!-- docs-test: skip an annotated sketch of src/ddi2sdmx/, not a file -->

```text
src/ddi2sdmx/
├── __init__.py          # Public API: convert(), ConversionResult, etc.
├── _version.py          # (internal) Single source of truth for the version number
├── _json.py             # (internal) orjson when installed, else json: same bytes
├── constants.py         # (internal) All namespace URIs and the NS_MAP dict
├── exceptions.py        # Ddi2SdmxError — the only custom exception
├── cli.py               # Click CLI: main() and its commands (reference/cli.md)
├── ai.py                # propose(): mapping proposals from Claude, checked here
├── input_validation.py  # input_errors(): the input against the official DDI XSD
├── keys.py              # (internal) Minimal keys from data: --key-from
├── reuse.py             # suggest(): codelists and concepts to reuse
├── rules.py             # SDMX information-model rules and the ID/version patterns
├── config.py            # ConvertConfig (pydantic), read_config(), load_config()
├── inspection.py        # inspect_file(), starter_config() — the inspect command
├── reproducible.py      # prepared_time(), content_id(), object_hash() — byte-identical output
├── canonical.py         # canonical() (C14N 2.0, sorted JSON), content_ids()
├── mapping.py           # Mapping file: typed rules -> dimensions and reuse
├── metadata.py          # build_reference_metadata(): the study documentation as SDMX reference metadata
├── metadata_formats.py  # report_json(), msd_ml21(): that metadata in the forms registries take
├── proofs.py            # Z3 proofs: written IDs and versions fit the XSD
├── model.py             # The shared model: Variable, CodeList, DdiDocument...
├── batch.py             # cached_read(), convert_many(): incremental, parallel
├── store.py             # Store: content-addressed, bitemporal releases
├── lineage.py           # build_lineage(): Merkle DAG of inputs, settings, outputs
├── signing.py           # sign_file(), verify_file(): Sigstore, keyless
├── coedit.py            # SharedSettings: CRDT co-editing of settings
├── limits.py            # InputLimits: size and object caps while reading
├── sandbox.py           # Parse in a capped child process; JSON back, no pickle
├── frontends/           # 1. Read: one reader per input standard
│   ├── __init__.py      #    FRONTENDS registry, read_document()
│   ├── ddi_lifecycle.py #    DDI-L 3.1/3.2/3.3 (wraps parser/)
│   ├── lifecycle_study.py #  The study documentation of a DDI-L file, as DDI-Codebook paths
│   └── ddi_codebook.py  #    DDI-Codebook 2.5 and 2.6, nCube included
├── passes.py            # (internal) 2. Steps: select_wave(), select_ncube(), enrich_variables()
├── transform/           # (internal)
│   ├── sdmx_builder.py  # 3. Plan: plan_structure(); build_sdmx_xml() (3.0 shortcut)
│   ├── cube.py          #    plan_cube(): the DSD of one nCube
│   ├── id_utils.py      #    sdmx_id(), code_id(), UniqueIds and related ID helpers
│   └── validate.py      #    Schema + ID/reference checks for every format
├── backends/            # 4. Write: one writer per output format
│   ├── __init__.py      #    BACKENDS registry, validate_output()
│   ├── structure.py     #    StructureMessage, resolve_structure(): content, once
│   ├── sdmx_ml30.py     #    SDMX-ML 3.0: render(), render_stream()
│   ├── generated.py     #    Second SDMX-ML 3.0 writer from the XSD; cross_check()
│   ├── roundtrip.py     #    read(), normal_form(): read(render(m)) == normal_form(m)
│   ├── sdmx_ml21.py     #    SDMX-ML 2.1
│   └── sdmx_json20.py   #    SDMX-JSON 2.0.0
├── parser/              # (internal, except document.parse_document) DDI-L reading
│   ├── detect.py        #    detect_format(), detect_ddi_version(), build_ns()
│   ├── fragments.py     #    iter_objects(), safe_iterparse()
│   ├── physical.py, variable.py, question.py, study.py, text.py, document.py
├── schemas/             # Official SDMX-ML 3.0/2.1 XSDs, SDMX-JSON 2.0 schema,
│                        # config.schema.json (see schemas/README.md)
├── registry/            # 5. Publish: plan/apply against FMR or .Stat Suite
│   ├── __init__.py      #    plan(), apply(), RegistryPlan
│   ├── client.py        #    FmrRegistry, DotStatRegistry (httpx, env credentials)
│   ├── reference.py     #    metadata_plan(): publish the reference metadata too
│   └── diff.py          #    snapshot(), compare(), bump(): SDMX semantic versions
├── provenance/
│   ├── prov_builder.py  # build_provenance()
│   ├── ranges.py        # element_ranges(): byte ranges (Rust or expat, same result)
│   └── sparql.py        # ProvStore: Oxigraph, SPARQL over many conversions
├── search/
│   ├── engine.py        # Catalog: FTS5, typos, EN/FR, vectors, learning, graph
│   ├── index.py         # MetadataIndex (in memory, simple)
│   └── themes.py        # CONCEPT_THEMES dict
└── examples/            # (internal)
    ├── run_lfs_demo.py  #    What `ddi2sdmx demo` runs
    └── lfs/             #    Bundled DDI-L sample files
```

The conversion is a pipeline: a **front end** reads the file into the shared
model, the **steps** pick the wave and add text, `plan_structure` decides the
components, `resolve_structure` settles every ID and name once, and a **back
end** writes that message in the chosen format. Only the front ends know an
input standard and only the back ends know an output format.

The `demo/` directory at the repo root holds standalone demo scripts.
They are not part of the installed package.

---

## Rules: naming

What is public is decided by `__all__`, and the leading underscore marks what
is private to a module:

| Form | Meaning | Rule |
| --- | --- | --- |
| Listed in a public module's `__all__` | **Public API** | Documented in the API reference (`docs/*/reference/api/`); a change is a CHANGELOG entry |
| No underscore, not in `__all__` | **Package-internal**: shared between modules, not for users | May be imported anywhere inside `ddi2sdmx` and by tests |
| `_name` | **Private** to its module | Never imported or reached from another module, tests included |
| `_module.py` | **Internal module** (`_json`, `_version`) | Everything in it is internal |

- **Every module defines `__all__`.** An internal module says so with
  `__all__: list[str] = []  # internal module: nothing here is public API`.
- **A helper two modules share is package-internal, not private.** Drop the
  underscore and leave it out of `__all__` (for example `parser.fragments.elem_id`).
- **Tests use public or package-internal names.** When a test needs a private
  helper, test it through the public function, or make the helper
  package-internal (`sandbox.run_child`, `ranges.python_ranges`).
- **Spelling:** functions, methods, variables and modules in `snake_case`;
  classes and type aliases in `CapWords`; module-level constants in
  `ALL_CAPS`; no double-underscore names (`__name`), so no name mangling.
- **Files:** `snake_case.py`. Unit tests of a module live in
  `tests/test_<module>.py`; tests of a behaviour across modules are named after
  it (`test_properties.py`, `test_hardening.py`). Test helpers are never named
  `test_*.py` (`helpers.py`, `strategies.py`, `fuzz_oracles.py`,
  `contracts_id.py`), so pytest does not collect them.

`tests/test_naming.py` checks all of this on every run: `__all__` in every
module, only existing public names in it, every public module in the API
reference, and no private name used from another module. ruff's pep8-naming
(`N`) and private-access (`SLF`) rules check the spelling and attribute access.

---

## Rules: code style

1. **No comments that explain what the code does.**
   Well-named functions and variables already do that.
   Only add a comment when the *why* is not obvious — a hidden constraint, a workaround for a known bug, or a subtle invariant.

2. **No unnecessary abstractions.**
   Do not create a helper function for something used only once.
   Three similar lines of code are fine; a premature abstraction is not.

3. **No error handling for impossible cases.**
   Trust that internal functions receive valid inputs.
   Only validate at system boundaries: user input (CLI), external files, external APIs.

4. **No bare `or` chains on lxml elements.**
   `elem_a or elem_b` triggers a `FutureWarning` from lxml.
   Always use explicit `if elem_a is None:` guards.

5. **Explicit `None` checks for optional fields.**
   Use `if x is not None` not `if x` when `x` could be a falsy non-None value.

---

## Rules: types

- All public functions must have full type annotations.
- The package, the tests, `scripts/`, `fuzz/` and `demo/` must pass `uv run
  mypy` (strict, files set in `pyproject.toml`) and `uv run mypy --platform
  win32` with no errors; `uv run mypy .` checks the same files.
- Code that only works on POSIX (the sandbox's `resource` and signals) sits
  behind `if sys.platform != "win32":` or an early `raise` on Windows, which
  mypy understands; tests that need it use the `needs_posix` mark.
- In tests, `tests.helpers.found()` and `structure_of()` state that a value
  is there (an element, a text, a message) instead of ignoring the type.
- lxml and click are listed in `[[tool.mypy.overrides]]` with
  `ignore_missing_imports = true`; sdmx1 and numpy are not followed (numpy's
  stubs use Python 3.12 syntax).
- Use `from __future__ import annotations` at the top of every module.

---

## Rules: docstrings

Every public function, class, and method needs a **bilingual docstring**.

Format:

```python
def my_function(path: Path) -> list[str]:
    """Short English description.

    One or two sentences of detail in English.
    Plain language, grade-10 reading level.

    Args:
        path: What this argument is.

    Returns:
        What this returns.

    Raises:
        Ddi2SdmxError: When this is raised.

    ---

    Courte description en français.

    Une ou deux phrases de détail en français.
    Langage simple, niveau de lecture de 10e année.
    """
```

The `---` separator between English and French is required.
Both sections must be at grade-10 reading level — short sentences, no unexplained jargon.

Private helpers (single underscore prefix) need at minimum a one-line English docstring.

---

## Rules: tests

Tests live in `tests/`. Unit tests of a module are in `tests/test_<module>.py`:

| Source module | Unit tests |
| --- | --- |
| `__init__.py` (`convert`) | `test_convert.py`, `test_waves.py`, `test_language.py` |
| `cli.py` | `test_cli.py`, `test_inspect.py` (and `CliRunner` checks next to each feature) |
| `config.py` | `test_config.py` |
| `inspection.py` | `test_inspect.py` |
| `frontends/`, `parser/document.py` | `test_parser.py`, `test_ddi_versions.py`, `test_codebook.py` |
| `parser/detect.py` | `test_detect.py` |
| `parser/fragments.py`, `physical.py`, `question.py`, `variable.py` | `test_parser.py` |
| `parser/text.py` | `test_language.py` |
| `input_validation.py` | `test_input_validation.py` |
| `limits.py`, `sandbox.py` | `test_limits.py` |
| `passes.py` | `test_passes.py` |
| `keys.py` | `test_keys.py` |
| `transform/sdmx_builder.py` | `test_sdmx_builder.py` |
| `transform/cube.py`, nCube reading and selection | `test_ncube.py` |
| `transform/id_utils.py` | `test_id_utils.py`, `test_contracts.py` |
| `transform/validate.py` | `test_schema_valid.py`, `test_errors.py` |
| `backends/` (formats) | `test_formats.py` |
| `backends/generated.py`, `canonical.py` | `test_writers.py` |
| `backends/roundtrip.py` | `test_roundtrip.py` |
| `reproducible.py` | `test_reproducible.py` |
| `rules.py` | `test_rules.py` |
| `proofs.py` | `test_proofs.py` |
| `mapping.py` | `test_mapping.py` |
| `reuse.py` | `test_reuse.py` |
| `metadata.py` | `test_metadata.py` |
| `ai.py` | `test_ai.py` |
| `registry/` | `test_registry.py` (mock), `test_live_fmr.py` (live, opt-in) |
| `provenance/prov_builder.py` | `test_prov_builder.py`, `test_provenance_elements.py` |
| `provenance/ranges.py` | `test_ranges.py` |
| `lineage.py`, `provenance/sparql.py`, `signing.py` | `test_lineage.py` |
| `store.py`, `coedit.py` | `test_store.py` |
| `batch.py` | `test_batch.py` |
| `_json.py` | `test_json.py` |
| `search/index.py` | `test_search.py` |
| `search/engine.py` | `test_search_engine.py` |

Tests of a behaviour across modules:

| Test file | What it checks |
| --- | --- |
| `test_properties.py` | Rules that hold for any survey (Hypothesis) |
| `test_core.py` | The Rust reader and lxml give the same document |
| `test_hardening.py` | Hostile input fails safely |
| `test_errors.py` | One test per row of the error table |
| `test_fuzz.py` | Replays the fuzz corpus; structure-aware damage |
| `test_features.py` | The Gherkin scenarios in `tests/features/` |
| `test_naming.py` | The naming rules above |
| `test_docs_site.py` | The two documentation sites stay in step |
| `test_docs_pages.py`, `test_docs_curriculum.py` | Every code block in the documentation runs and shows its real output |
| `test_docstring_examples.py` | The examples in docstrings run |

Test fixtures (shared DDI-L sample paths) are defined in `tests/conftest.py`.

Tests that require `sdmx1` must be gated:

<!-- docs-test: needs sdmx -->

```python
import pytest

sdmx = pytest.importorskip("sdmx")
```

**Property tests.** `tests/test_properties.py` checks rules that must hold for
*any* survey, on random ones drawn by Hypothesis (`tests/strategies.py`: odd
names, accents, other scripts, duplicate code values, missing translations):
the output is valid SDMX, two runs give identical bytes, Fragment order does not
matter, parsing gives back what was written, and French text is never faked. A
quick run (40 examples each) is part of every test run; for a thorough one:

<!-- docs-test: skip a developer command, run from a clone -->

```bash
uv run pytest tests/test_properties.py --hypothesis-profile=ci   # 400 each
```

When Hypothesis finds a failure it prints the smallest example; add it as a
plain test next to the fix.

**Against a real FMR.** `tests/test_registry.py` serves the registry's answers
from a mock. `tests/test_live_fmr.py` publishes two waves to a real Fusion
Metadata Registry, under a new agency each run, and is skipped unless you point
it at one you may write to:

<!-- docs-test: skip needs Docker and a Fusion Metadata Registry you may write to -->

```bash
docker run -d --name fmr -p 127.0.0.1:8080:8080 sdmxio/fmr   # then finish its web setup
DDI2SDMX_LIVE_FMR=http://127.0.0.1:8080 DDI2SDMX_REGISTRY_USER=root \
DDI2SDMX_REGISTRY_PASSWORD=... uv run pytest tests/test_live_fmr.py --no-cov
```

Bind the container to `127.0.0.1` as above, not to every interface.

`test_publish_reference_metadata` in the same file publishes the study of
`tests/data/study33_instance.xml` with `--metadata`, which checks FMR's
metadata endpoint. **Against a real .Stat Suite**, `tests/test_live_dotstat.py`
does the same through its NSI and Transfer services, with a new DSD ID each
run:

<!-- docs-test: skip needs a .Stat Suite you may write to -->

```bash
DDI2SDMX_LIVE_DOTSTAT_NSI=https://nsi-design.example.org/rest \
DDI2SDMX_LIVE_DOTSTAT_TRANSFER=https://transfer.example.org \
DDI2SDMX_LIVE_DOTSTAT_DATASPACE=design DDI2SDMX_LIVE_DOTSTAT_AGENCY=MY_AGENCY \
DDI2SDMX_REGISTRY_TOKEN=... uv run pytest tests/test_live_dotstat.py --no-cov
```

---

## Rules: optional dependencies

`sdmx1` is an **optional** dependency.
It must never be imported at module load time.
The only allowed import pattern is:

```python
def _check_with_sdmx1(xml_bytes: bytes) -> None:
    try:
        import sdmx
    except ImportError:
        return  # sdmx1 is an extra check; schema validation still ran
    ...
```

Validation itself needs only `lxml`: it uses the XSD files bundled in
`ddi2sdmx/schemas/sdmx_ml30`.

`rdflib` is a core dependency (not optional). It is imported normally.

---

## Rules: XML and namespaces

- All DDI-L namespace URIs live in `constants.py` inside `NS_MAP`.
- Never hardcode a namespace URI string outside `constants.py`.
- Always use the `ns` dict returned by `build_ns(version)` when parsing.
- All SDMX namespace URIs also live in `constants.py`.

---

## Adding an input standard

1. Write a reader `read_x(path, version, lang) -> DdiDocument` in
   `frontends/x.py`. Use `parser.fragments.iter_objects` (or
   `safe_iterparse`) so the file is streamed and parsed safely.
2. Teach `parser/detect.py:detect_format()` to recognise the standard's
   namespace and return `("x", version)`.
3. Add `"x": Frontend("X", read_x)` to `FRONTENDS` in `frontends/__init__.py`.
4. Add a small fixture valid against the standard's official schema, and tests
   like `tests/test_codebook.py`. Everything after reading is shared.

## Adding an output format

1. Write `render(message: StructureMessage) -> bytes` in `backends/x.py`. It
   only lays out `message`: every ID, URN and name is already settled.
2. Bundle the format's official schema under `schemas/` (unchanged, with its
   source in `schemas/README.md`) and add an `errors(data) -> list[str]` check
   that runs it plus `transform.validate.artefact_errors()`.
3. Register both in `BACKENDS` in `backends/__init__.py`, and add the name to
   the `--format` choices in `cli.py` and to `ConvertConfig.format`.
4. Add the format to `FORMATS` in `tests/test_formats.py`: the existing tests
   then check validity and that it carries the same content as the others.

SDMX-ML 3.0 has two writers built separately: `sdmx_ml30.render` (lxml, by
hand) and `generated.render_generated` (data handed to `xmlschema`, which
writes it from the official XSD). `tests/test_writers.py` runs
`generated.cross_check` on every fixture and on generated surveys: a change to
`sdmx_ml30.py` must be made in `generated.py` too, or the tests say where the
two differ. URNs are built only by `Ref.urn(kind)` and read only by
`Ref.from_urn`.

## Adding a new DDI-L version

1. Add the new version's namespace URIs to `NS_MAP` in `constants.py`.
2. Update `detect_ddi_version()` in `parser/detect.py` to recognize the new namespace.
3. Add a test in `tests/test_detect.py` with a small synthetic XML fragment.
4. Run the full test suite to check for regressions.

---

## Adding a new parser feature

1. Write the feature in the appropriate parser module (`physical.py`, `variable.py`, etc.).
2. Keep it as a private helper (`_my_helper`) if it is not part of the public API.
3. Export it from `__init__.py` only if users need to call it directly.
4. Add tests that cover both the happy path and the missing-element path.
5. Update `docs/en/mapping.md` if the new feature changes how DDI-L maps to SDMX.

---

## Running quality gates

<!-- docs-test: skip developer commands, run from a clone -->

```bash
bash scripts/check.sh            # every gate, as CI runs it

uv run ruff format src/ tests/   # auto-format (modifies files)
uv build && uv run twine check dist/*   # build check
```

The tool versions are pinned exactly in `pyproject.toml` (`dev` extra), so a
new release of a checker cannot change a result by surprise. Upgrade them on
purpose, in their own commit. All gates must pass before merging to main.

---

## The documentation site

The site is two sites built by [Zensical](https://zensical.org): English at
<https://pbisson44.github.io/ddi2sdmx/> from `docs/en/` (`zensical.toml`), and
French at <https://pbisson44.github.io/ddi2sdmx/fr/> from `docs/fr/`
(`zensical.fr.toml`). Both trees hold the same pages under the same names, so
the header's language switcher lands on the same page in the other language.

<!-- docs-test: skip developer commands, run from a clone (docs extra) -->

```bash
uv sync --extra docs                       # or --all-extras, as the gate does
uv run zensical serve                      # English preview, live reload
uv run zensical serve -f zensical.fr.toml  # French preview
bash scripts/build_docs.sh                 # what the gate runs: both, strict
```

- **A new page** goes in both `docs/en/` and `docs/fr/`, under the same path,
  and in the `nav` of both configs. `tests/test_docs_site.py` fails if the two
  menus differ, if a page is missing from a menu, or if the configs drift
  apart in anything but language.
- **The API reference** (`reference/api/`) comes from the docstrings through
  mkdocstrings. `scripts/griffe_docs.py` keeps the English half of each
  docstring on the English site and the French half on the French one, and
  shows Sphinx roles (`:func:`) as code. A new public module gets a
  `::: module` block in both languages.
- **The command-line reference** (`reference/cli.md`) is generated from the
  Click commands: run `uv run python scripts/gen_cli_docs.py` after changing a
  command or option. The gate fails while the pages are stale.
- **Every code block runs.** `tests/test_docs_pages.py` runs each page of
  both sites, the README and this guide, in a fresh folder where
  `ddi2sdmx demo --with-inputs` has run, at a fixed time. `bash` and
  `console` blocks run their `ddi2sdmx` commands, `python` blocks run in one
  namespace, and a block after "Expected output:" must match the real
  output (`...` stands for any text). A block that cannot run, or that shows
  a file, says so in a marker on the line above it,
  `<!-- docs-test: MARKER -->`:

  | Marker | Meaning |
  | --- | --- |
  | `skip REASON` | Not run, for the reason given. It is still checked: Python compiles, every `ddi2sdmx` command and option exists, shell passes `bash -n` |
  | `output` | Shows the output of the block before it |
  | `excerpt FILE` | Taken from `FILE`, written earlier on the page or in the repository |
  | `exit N` | Each command exits with `N` |
  | `given NAME SOURCE` | The page's folder holds a copy of `SOURCE` as `NAME` |
  | `needs MODULE`, `env`, `warns`, `shell`, `registry`, `skip-page` | See `tests/docs_harness.py` |

  The terminal animation on the home pages must show what `ddi2sdmx demo`
  prints. `uv run pytest -m course` runs every page, the course included. The
  examples in docstrings run as doctests, in the same kind of folder
  (`tests/test_docstring_examples.py`).
- **Release notes and the security policy** are included from `CHANGELOG.md`
  and `SECURITY.md` through the `<!-- --8<-- [start:...] -->` markers in them;
  keep the markers when you edit those files.
- **The theme** lives in `docs/overrides/`: logo, colours (`assets/site.css`),
  the announcement bar (`main.html`), the language switcher and the terminal
  animation (`assets/site.js`), and the French strings of the API pages.
- Links between pages are relative paths to the `.md` file, so they work on
  GitHub and on the site; the strict build fails on a broken one.
- `.github/workflows/docs.yml` publishes both sites on every push to main that
  touches the docs or the code. It needs Pages turned on once: Settings →
  Pages → Source: GitHub Actions.

---

## Mutation testing

Line coverage shows which code the tests *run*; mutation testing shows whether
they would *notice* a bug there. `mutmut` makes thousands of small changes to the
source (flip `==` to `!=`, change a string, drop an argument) and runs the tests
against each one. A change that no test catches is a **survivor** and usually
means an assertion is missing.

<!-- docs-test: skip a developer command; a whole mutation run takes hours -->

```bash
HYPOTHESIS_PROFILE=mutation uv run mutmut run --max-children 4   # whole package
uv run mutmut results                 # list survivors
uv run mutmut show ddi2sdmx.passes.x_select_wave__mutmut_3   # one survivor's change
uv run python .github/scripts/mutation_report.py   # score per module
```

A whole-package run makes about 12,000 mutants and takes some six hours of
test time (about 90 minutes on four cores). `HYPOTHESIS_PROFILE=mutation` runs
each property test with 8 examples instead of 40, since mutmut repeats the
tests thousands of times. mutmut works in a `mutants/` folder, which git
ignores, and keeps its results there: a second `mutmut run` only runs mutants
whose function changed. It does not notice new tests, so after adding tests
re-run the survivors by name (`mutmut run` accepts names and `*` patterns):

<!-- docs-test: skip developer commands, run from a clone after a mutation run -->

```bash
uv run mutmut run "ddi2sdmx.limits.*"          # one module
uv run mutmut run $(uv run mutmut results | grep survived | cut -d: -f1)
```

Run it before a release and after changing the parser, ID or language code. It
is not part of every CI run because it is slow. On GitHub it runs every Monday
and by hand from **Actions → Mutation testing → Run workflow**, in four shards
side by side (`.github/scripts/mutation_shards.py` lists them); a last job
merges the shards and applies the gate.

When you read survivors:

- **Add a test** when the mutant changes behaviour a user could see: an ID, a
  label, a language tag, a role, a validation result, a message.
- **Leave it** when the mutant is *equivalent*: it changes nothing observable,
  such as `upper=None` instead of `upper=False`, a log message, or a docstring.
  Do not write tests just to kill those.

**The gate.** `uv run python .github/scripts/mutation_report.py --min SCORE`
exits with status 1 below SCORE percent; the workflow's threshold is
`MUTATION_MIN_SCORE` in `.github/workflows/mutation.yml`, the recorded score
rounded down. It only goes up. The whole package scored 86.7% on
2026-11-22 (10,343 of 11,933 mutants caught); the
[Quality assurance](quality.md#mutation-testing) page lists the score per
module.

**Two limits to know.**

- Tests marked `rocksdb` (they open an on-disk Oxigraph store) are left out
  of mutation runs: mutmut forks a child per mutant from a process where
  RocksDB has started its background threads, and the child would wait for
  ever. `tests/conftest.py` leaves them out whenever `MUTANT_UNDER_TEST` is
  set; the normal suite still runs them.
- Code that runs only at import (the CLI's option decorators) and in the
  sandbox's child process cannot be killed or is not reached ("no tests").

## Fuzzing and contracts

Three more tools look for inputs the example tests did not think of. All three
share one **oracle**, `tests/fuzz_oracles.py::check`, which every input must
meet:

- `convert` succeeds or raises `Ddi2SdmxError`: nothing else;
- the result (bytes, provenance, or error message) is the same with and without
  the Rust reader;
- the Rust and expat byte-range indexers agree;
- the canonical form is stable.

**Coverage-guided fuzzing** with atheris (Linux, Python 3.12+):

<!-- docs-test: skip fuzzes for ten minutes; needs atheris (Linux, Python 3.12+) -->

```bash
uv run python fuzz/fuzz_ddi.py -max_total_time=600 fuzz/corpus
```

It starts from the test fixtures and keeps every input that reaches new code.
When it finds a failing input, copy it into `tests/data/fuzz/`: the suite
replays that folder on every run. Its first 40 minutes found five bugs, all now
fixed and replayed: an empty file and two encodings the byte-range indexer did
not handle, a DDI ID the provenance writer could not write as an IRI, and a
namespace name (two `#`) that the Rust reader accepted and libxml2 refuses.

**Structure-aware damage.** `tests/test_fuzz.py` drops, copies, swaps and moves
elements of the fixtures and changes their text (`mutate_tree`), so the files
stay well-formed and the readers' logic, not the XML parser, is tested. The
survey generator itself is checked to write DDI-L 3.3 that the official schema
accepts.

**Contracts.** `tests/contracts_id.py` states what the ID helpers promise
(valid NCName, uppercase when asked, unchanged when already clean) as PEP 316
`post:` lines. Hypothesis checks them on every run; CrossHair searches for a
counterexample symbolically:

<!-- docs-test: skip a developer command, run from a clone -->

```bash
uv run crosshair check --analysis_kind=PEP316 tests/contracts_id.py
```

## Proofs and round trips

**Proofs** (`proofs.py`, run by `ddi2sdmx prove` and `tests/test_proofs.py`).
Each theorem says one regular language is inside another: the shape of what
ddi2sdmx writes (the contracts above), or a check in `rules.py`, against the
patterns of an XSD type, read from `schemas/sdmx_ml30` with every type it
restricts. Z3 decides it for all strings. Checks are proved both ways
(`both_ways`): neither looser nor stricter than the schema. A test checks the
XSD-to-Z3 translation against Python's `re` on generated strings, so a proof is
about the real pattern. A new ID helper or check gets a theorem in `THEOREMS`.

**Round trips** (`backends/roundtrip.py`, `tests/test_roundtrip.py`).
`read(render(m)) == normal_form(m)` and `render(normal_form(m)) == render(m)`
for every fixture, generated surveys and reused artefacts: writing SDMX-ML 3.0
loses nothing but what the format cannot hold (the requested languages, the
local name of a reused codelist). The store round trip writes the same bytes
too.

---

## Performance

Measured on the 65.9 MB Ireland LFS series (`demo/`, 9,181 variables, 513
codelists, 1.48 million lines), median of three runs, Python 3.13:

| | Python reader (lxml) | Rust reader |
| --- | --- | --- |
| Read the file | 1.67 s | 0.69 s |
| Whole `convert()` | 1.93 s | 0.84 s |
| Peak memory | 75 MB | 140 MB |

After reading: selecting the wave and adding text takes 3 ms, planning 33 ms,
settling IDs and names 23 ms, writing SDMX-ML 3.0 40 ms, and validating (XSD and
rules) 650 ms when asked.

The Python reader streams the file and frees each object once read; it lets
libxml2 filter events by tag, so Python sees only the ~14,000 objects it needs
instead of 2.3 million events. The Rust reader holds the file in memory (files
over 1 GB go to the Python reader) and spends about 0.4 s in Rust, of which
quick-xml's own tokenising is 0.17 s; the rest is turning its JSON answer into
the model.

## The Rust reader

`rust/ddi2sdmx-core/` is a second DDI-L reader, published as `ddi2sdmx-core`
and installed with the `fast` extra. `frontends/ddi_lifecycle.py` uses it when
it is installed (`DDI2SDMX_CORE=auto`; `off` forces the Python reader, `on`
fails without the Rust one).

**Same answer, always.** It is a port of `parser/document.py` and the functions
it calls, function by function, down to lxml's quirks:

- `.text` is the text before the first child node, comments included;
- `sourceline` is the line where the start tag ends, and past line 65,535
  follows libxml2's `xmlGetLineNo` (first child, else a sibling, five levels
  deep), because libxml2 stores element lines in 16 bits;
- an object inherits the agency its enclosing elements declared so far.

Anything it cannot be sure to read as libxml2 would (a DOCTYPE, an encoding
other than UTF-8, XML 1.1, an unknown entity, any malformed markup, a namespace
name that is not plainly a URI) is handed back, and lxml reads the file, so even
error messages are the same.

**How that is checked** (`tests/test_core.py`):

- both readers on every fixture and the 1.48-million-line series, in three
  languages, must give equal documents, line numbers included;
- the same on random surveys from `tests/strategies.py`;
- random damage to fixtures (inserted markup, references, CDATA, control
  characters, cut text): whenever the Rust reader returns a document, lxml must
  read the file too and give the same one. 21,000 damaged files found five gaps
  during development, each now handed back to lxml; the test runs 300 more on
  every test run;
- `cargo test` covers the scanner on small documents, including every reason
  to hand a file back.

**Working on it.** `uv sync` builds it from this repository (`[tool.uv.sources]`
in `pyproject.toml`); after changing Rust code run
`uv sync --reinstall-package ddi2sdmx-core`. `scripts/check.sh` runs
`cargo fmt --check`, `cargo clippy -D warnings` and `cargo test`. To time the
Rust side alone:

<!-- docs-test: skip needs Rust and cargo, from a clone -->

```bash
cd rust/ddi2sdmx-core
cargo run --release --example bench -- ../../demo/Ireland_LFS_Series.xml
cargo run --release --example floor -- ../../demo/Ireland_LFS_Series.xml  # quick-xml alone
```

**Free-threaded Python.** The module declares `gil_used = false`
(`parse_lifecycle` shares no state and releases the GIL). abi3 does not cover
free-threaded interpreters, so the release workflow also builds a wheel for
`python3.14t` and one for `python3.15t`, and the CI jobs *Free-threaded Python (3.14t)* and *(3.15t)*
build one and run the reader, batch, byte-range, JSON, writer and round-trip
tests on it. The same subset passed on 3.15.2t (2026-12-04), with the same
GIL behaviour.
Checked on 3.14.6t (2026-11-18): the Rust module alone keeps the GIL off;
lxml 6.1.3 turns it back on when imported, so `convert_many` uses processes
(30 conversions of the fixtures in 0.42 s); with `-X gil=0` it uses threads
(0.12 s, three runs, no failure). orjson has no free-threaded build, so it is
in the `fast` extra and `ddi2sdmx._json` falls back to the standard `json`
module, writing the same bytes (`tests/test_json.py`).

**Releasing.** `ddi2sdmx-core` has its own version, the same in `Cargo.toml`
and in its `pyproject.toml`, and is published before `ddi2sdmx`, whose `fast`
extra pins it: see [Releasing](#releasing).

## Releasing

Releases are automatic. `.github/workflows/release.yml` runs on every push to
`main` and publishes each package whose version has no tag yet:

1. **ddi2sdmx-core**, when `rust/ddi2sdmx-core/Cargo.toml` names a version
   with no `core-vX.Y.Z` tag: its wheels (abi3 for Linux, macOS and Windows,
   and one for each free-threaded Python) and its sdist, then the tag.
2. **ddi2sdmx**, when `src/ddi2sdmx/_version.py` names a version with no
   `vX.Y.Z` tag: its wheel and sdist, then the tag and a GitHub Release whose
   notes are the version's CHANGELOG section.

The Rust reader goes first because the `fast` extra pins its version. The full
gate runs before anything is built, and the release stops at the first step
that fails; running it again publishes only what is missing.

To release, raise the version, add its CHANGELOG section with the date, in
English and French, and merge to `main`. Before anything is built,
`scripts/release.py` refuses a version with no CHANGELOG section, or a `fast`
extra that pins a `ddi2sdmx-core` version that is neither published nor part
of the release. `tests/test_release_script.py` checks that the current version
has its section, so a version raised without notes fails CI before it reaches
`main`.

By hand, pushing a tag `vX.Y.Z` or `core-vX.Y.Z` publishes that package alone,
if the tag matches its version. **Actions → Release → Run workflow** publishes
both to TestPyPI, as a dry run.

One-time setup:

- On PyPI and on TestPyPI, for each of `ddi2sdmx` and `ddi2sdmx-core`, a
  trusted publisher naming `pbisson44/ddi2sdmx`, the workflow `release.yml`
  and the environment `pypi` (`testpypi` on TestPyPI). No token is stored.
  Always name the environment: a publisher for any environment lets any job
  in `release.yml` publish, without waiting for your approval.
- Before its first release, a package has no project yet, so its publisher
  is a *pending* one, added under **Your account → Publishing**. Two pending
  publishers that name the same repository, workflow and environment do not
  work together: a job can get the other package's. So add them one at a
  time: `ddi2sdmx-core`'s, then approve "Publish ddi2sdmx-core", which
  creates its project; then `ddi2sdmx`'s, before you approve "Publish
  ddi2sdmx". After the first release, each project's publisher is under its
  own **Settings → Publishing**, and there is nothing more to set up.
- If a publish job fails with "Non-user identities cannot create new
  projects", its token came from the other package's pending publisher,
  which created that project, empty. Add the missing pending publisher, then
  **Re-run failed jobs**. On TestPyPI, if its jobs need no approval, this is
  how the first dry run goes.
- In GitHub, the environments `pypi` and `testpypi` (**Settings →
  Environments**). To approve each release before it is published, make
  yourself a required reviewer of `pypi`.

## Releases you can check

A release carries enough to check where it came from and what is in it:

- **Reproducible builds.** Archive times come from `SOURCE_DATE_EPOCH`, the time
  of the last commit, and the Rust build strips the build machine's paths
  (`--remap-path-prefix`). `bash scripts/reproducible_build.sh` builds twice and
  compares the files byte for byte; `--core` includes the Rust wheel. The
  release workflow runs it before publishing, so anyone can rebuild a tag and
  compare hashes with PyPI.
- **SBOM.** The release workflow lists every installed dependency of the wheel
  in a CycloneDX file (`sbom` artifact, made by `cyclonedx-py`). Each Rust wheel
  carries maturin's SBOM of the Rust crates in `.dist-info/sboms/`.
- **Provenance.** `actions/attest-build-provenance` signs a SLSA provenance
  statement for every file built, and `actions/attest-sbom` ties the SBOM to the
  wheel; PyPI keeps its own attestations (`attestations: true`). Check a
  download with `gh attestation verify ddi2sdmx-0.0.1-py3-none-any.whl --repo
  pbisson44/ddi2sdmx`.

## CI on your own runner

GitHub-hosted minutes run out. Every CI job runs on `ubuntu-latest` unless the
repository variable `CI_RUNNER` names another label, such as `self-hosted`:

1. On a Linux machine you control, add a runner: **Settings → Actions → Runners
   → New self-hosted runner**, and follow the commands shown (download,
   `./config.sh --url ... --token ...`, then `./svc.sh install` to run it as a
   service). Install `git`, `curl`, a C compiler and Rust (`rustup`); the
   workflows install Python and uv themselves.
2. Set **Settings → Secrets and variables → Actions → Variables →
   `CI_RUNNER` = `self-hosted`**. Delete the variable to go back to GitHub.

Use a self-hosted runner only on a private repository, or with fork pull
requests set to need approval: a runner runs whatever code a pull request
brings, on your machine. Give it a dedicated user and no credentials it does
not need. Release workflows always use GitHub's runners, so publishing never
depends on a machine outside GitHub.

## Versioning

The version number lives in `src/ddi2sdmx/_version.py`:

```python
__version__ = "0.0.1"
```

Change it here only. `pyproject.toml` reads it dynamically via hatchling.

Use [semantic versioning](https://semver.org):

- Patch (`0.0.x`): bug fixes with no API changes.
- Minor (`0.x.0`): new features, backwards-compatible.
- Major (`x.0.0`): breaking API changes.

Update `CHANGELOG.md` with a new bilingual entry when bumping the version.
Merging the bump to `main` releases it ([Releasing](#releasing)).
