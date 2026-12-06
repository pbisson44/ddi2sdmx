# Quality assurance

How `ddi2sdmx` is tested, which checks every change must pass, and how
quality is measured. The rules for writing code and tests are in the
[developer guide](contributing.md); this page is the procedure.

## Principles

- **One gate, run the same everywhere.** `bash scripts/check.sh` runs every
  check below, in order, on a contributor's machine and in CI. A green local
  run means a green CI run.
- **A check that can fail is a check.** Each gate has a threshold that
  fails the run; nothing is "advisory" except the reports marked so.
- **Behaviour first.** Tests describe what a user can rely on; Gherkin
  scenarios state it in plain English.
- **Every bug gets a test.** A fix lands with the test that would have caught
  it, written to fail first.

## Kinds of test

| Kind | Where | What it catches |
| --- | --- | --- |
| Unit | `tests/test_<module>.py` | A function or class doing the wrong thing |
| Behaviour (Gherkin) | `tests/features/*.feature`, steps in `tests/test_features.py` | A user-visible promise broken: convert, languages, waves, config, formats, errors, provenance, registry, untrusted files |
| Property (Hypothesis) | `tests/test_properties.py` and others using `@given` | A rule that fails only for unusual input: odd names, accents, other scripts, duplicates, missing translations |
| Differential | `test_core.py`, `test_ranges.py`, `test_json.py`, `test_writers.py` | Two implementations disagreeing: Rust and lxml readers, Rust and expat byte ranges, orjson and json, the two SDMX-ML 3.0 writers |
| Round trip | `test_roundtrip.py` | Writing that loses something: `read(render(m)) == normal_form(m)` |
| Fuzz replay | `test_fuzz.py`, corpus in `tests/data/fuzz/` | A crash or a reader disagreement on damaged files |
| Contracts and proofs | `test_contracts.py` (CrossHair), `test_proofs.py` (Z3) | An ID or version the SDMX schema would refuse, for any string |
| Naming and docs | `test_naming.py`, `test_docs_site.py` | A private name used from outside, a public module not documented, the two documentation sites out of step |
| Live (opt-in) | `test_live_fmr.py`, `test_ai.py` (marked `live`) | A real registry or the Claude API behaving differently from their mocks |

## Quality gates

| Gate | Tool | Threshold | Runs |
| --- | --- | --- | --- |
| Locked environment | `uv sync --locked` | the lock file matches `pyproject.toml` | every gate run |
| Known vulnerabilities | `pip-audit --strict` on the lock file | 0 advisories | every gate run |
| Lint | ruff: pycodestyle, pyflakes, imports, pyupgrade, bugbear, comprehensions, annotations, pep8-naming, private access, Google docstrings, McCabe, bandit, simplifications, pytest style | 0 findings; complexity at most 10 | every gate run |
| Format | `ruff format --check` | no change | every gate run |
| Types | `mypy --strict`, as Linux and as Windows | 0 errors | every gate run |
| Markdown | pymarkdown | 0 findings | every gate run |
| Documentation | `zensical build --strict`, English and French | 0 warnings; CLI reference current | every gate run |
| Rust reader | `cargo fmt`, `cargo clippy -D warnings`, `cargo test` | 0 findings, all pass | every gate run |
| Tests | pytest, strict markers and config | all pass; a leaked file or database fails its test | every gate run |
| Coverage | coverage.py, lines and branches together | at least 98% | every gate run |
| Mutation | mutmut over the whole package, in four shards | at least the recorded score, 86% | weekly, and by hand |
| Python versions | the gate on 3.11 to 3.15, and 3.14t / 3.15t | all pass | CI |
| Installed wheel | `ddi2sdmx demo`, `inspect`, `convert --validate` from a clean install | all pass | CI |
| Release | reproducible build, SBOM, SLSA attestations | identical bytes on rebuild | release workflow |

`scripts/quality_report.py` prints the numbers behind these gates; CI adds
it to the summary of the Python 3.13 test job.

## Definition of done

A change is done when:

1. `bash scripts/check.sh` passes.
2. New behaviour has a unit test, and a Gherkin scenario when a user can see
   it; a bug fix has the test that fails without it.
3. Public names follow the [naming rules](contributing.md#rules-naming),
   have Google-style docstrings in English and French, and are in the API
   reference.
4. User-facing changes are in the documentation (English and French) and in
   the CHANGELOG (English and French).
5. A reviewer has gone through the checklist below.

## Review checklist

- [ ] The tests fail without the change (or the PR says why that cannot be shown).
- [ ] No test was skipped, deleted or weakened to make the gate pass.
- [ ] No `# noqa`, `# type: ignore` or `# pragma: no cover` without a reason on the same line.
- [ ] No new private name used from another module.
- [ ] Errors raised for users are `Ddi2SdmxError` with a message that says what to do.
- [ ] Untrusted input still goes through `safe_iterparse` and the input limits.
- [ ] Output stays byte-for-byte reproducible for the same input and `prepared` time.
- [ ] Documentation and CHANGELOG updated in both languages.

## Release checklist

1. CI green on `main` for every Python version, including the wheel smoke test.
2. A mutation run on `main` at or above the threshold.
3. `pip-audit` clean on the lock file.
4. Version and CHANGELOG date set, in English and French; the
   `ddi2sdmx-core` version raised when the Rust reader changed.
5. Merge to `main`: the release workflow runs the gate, the reproducibility
   check, the SBOM and the attestations, then publishes, tags and creates the
   GitHub Release ([Releasing](contributing.md#releasing)).

## Mutation testing

Mutation testing changes the code in small ways (a `<` becomes `<=`, a
`True` becomes `False`, a line is removed) and checks that some test fails for
each change. A change no test notices (a *survivor*) shows a test that is too
weak, or code that does not matter.

<!-- docs-test: skip a developer command; a whole mutation run takes hours -->

```bash
HYPOTHESIS_PROFILE=mutation uv run mutmut run --max-children 4
uv run mutmut results                 # survivors, by name
uv run mutmut show ddi2sdmx.passes.x_select_wave__mutmut_3   # one survivor's change
uv run python .github/scripts/mutation_report.py   # score per module
```

For each survivor:

1. **Weak test.** Add or tighten a test so the mutant is killed, then run
   mutmut again on that module.
2. **Equivalent mutant.** The change cannot alter behaviour (for example a
   default never used). Leave it, and say why in the PR.
3. **Dead code.** Nothing depends on it: remove the code.

The weekly workflow (`mutation.yml`) runs the whole package in four shards
side by side and fails below its threshold, `MUTATION_MIN_SCORE`. The
threshold only goes up: when a run scores higher, raise it to the new score,
rounded down. Tests marked `rocksdb` are left out of mutation runs (see the
[developer guide](contributing.md#mutation-testing)).

### Score on 2026-11-22

The lowest scores are in code whose behaviour is mostly wording and wiring:
the CLI (its option decorators run at import, where mutmut cannot kill them),
the Claude-assisted mapping prompts, and the sandbox's child process.
Survivors there are mostly message text. In the conversion path the readers,
planning, writers and provenance builder mostly score above 90%; the weakest
there are validation (`transform.validate`, 78%) and the SPARQL store (82%,
whose on-disk tests mutation runs leave out).

| Module | Score | Caught | Mutants |
| --- | --- | --- | --- |
| `ddi2sdmx.cli` | 43.9% | 105 | 239 |
| `ddi2sdmx.ai` | 62.4% | 339 | 543 |
| `ddi2sdmx.input_validation` | 66.7% | 22 | 33 |
| `ddi2sdmx.sandbox` | 69.9% | 248 | 355 |
| `ddi2sdmx.batch` | 71.1% | 138 | 194 |
| `ddi2sdmx.search.engine` | 73.1% | 514 | 703 |
| `ddi2sdmx.search.index` | 75.4% | 98 | 130 |
| `ddi2sdmx.registry.client` | 76.8% | 327 | 426 |
| `ddi2sdmx.signing` | 77.0% | 47 | 61 |
| `ddi2sdmx.transform.validate` | 78.0% | 390 | 500 |
| `ddi2sdmx.coedit` | 79.7% | 47 | 59 |
| `ddi2sdmx.rules` | 80.3% | 98 | 122 |
| `ddi2sdmx.reuse` | 81.2% | 281 | 346 |
| `ddi2sdmx.proofs` | 81.7% | 263 | 322 |
| `ddi2sdmx.provenance.sparql` | 82.2% | 83 | 101 |
| `ddi2sdmx.parser.fragments` | 84.3% | 129 | 153 |
| `ddi2sdmx.inspection` | 85.0% | 119 | 140 |
| `ddi2sdmx.registry` | 85.1% | 114 | 134 |
| `ddi2sdmx.parser.question` | 86.3% | 82 | 95 |
| `ddi2sdmx.registry.diff` | 87.7% | 507 | 578 |
| `ddi2sdmx.provenance.ranges` | 88.8% | 119 | 134 |
| `ddi2sdmx.store` | 89.5% | 426 | 476 |
| `ddi2sdmx.config` | 90.4% | 113 | 125 |
| `ddi2sdmx.frontends.ddi_codebook` | 90.6% | 300 | 331 |
| `ddi2sdmx.parser.physical` | 91.1% | 164 | 180 |
| `ddi2sdmx.parser.detect` | 91.8% | 67 | 73 |
| `ddi2sdmx.mapping` | 91.8% | 112 | 122 |
| `ddi2sdmx.limits` | 92.3% | 24 | 26 |
| `ddi2sdmx.canonical` | 93.2% | 41 | 44 |
| `ddi2sdmx.provenance.prov_builder` | 93.4% | 369 | 395 |
| `ddi2sdmx.backends.roundtrip` | 94.7% | 391 | 413 |
| `ddi2sdmx.backends.sdmx_ml21` | 95.0% | 760 | 800 |
| `ddi2sdmx.backends.generated` | 95.3% | 362 | 380 |
| `ddi2sdmx.keys` | 95.5% | 147 | 154 |
| `ddi2sdmx.transform.sdmx_builder` | 96.3% | 184 | 191 |
| `ddi2sdmx.frontends.ddi_lifecycle` | 96.8% | 61 | 63 |
| `ddi2sdmx.backends.sdmx_json20` | 97.1% | 237 | 244 |
| `ddi2sdmx.parser.variable` | 97.5% | 499 | 512 |
| `ddi2sdmx._json` | 98.0% | 49 | 50 |
| `ddi2sdmx.lineage` | 98.1% | 152 | 155 |
| `ddi2sdmx` | 98.1% | 419 | 427 |
| `ddi2sdmx.backends.sdmx_ml30` | 98.9% | 707 | 715 |
| `ddi2sdmx.backends` | 100.0% | 41 | 41 |
| `ddi2sdmx.backends.structure` | 100.0% | 264 | 264 |
| `ddi2sdmx.exceptions` | 100.0% | 2 | 2 |
| `ddi2sdmx.frontends` | 100.0% | 16 | 16 |
| `ddi2sdmx.model` | 100.0% | 34 | 34 |
| `ddi2sdmx.parser.document` | 100.0% | 21 | 21 |
| `ddi2sdmx.parser.text` | 100.0% | 77 | 77 |
| `ddi2sdmx.passes` | 100.0% | 110 | 110 |
| `ddi2sdmx.reproducible` | 100.0% | 36 | 36 |
| `ddi2sdmx.transform.id_utils` | 100.0% | 88 | 88 |
| **Whole package** | **86.7%** | **10,343** | **11,933** |

## Flaky tests

A test that sometimes fails is a bug in the test or in the code. Do not re-run
CI to get past it and do not skip it. Reproduce it (`-p no:randomly`, a fixed
`--hypothesis-seed`, the same Python version), find the cause, and fix it in
the same change or a dedicated one.

## Coverage

Lines and branches are counted together and must stay at or above 98%. Code
that cannot run in tests (a branch for another platform, a defensive check
that the types already rule out) may carry `# pragma: no cover` with the
reason on the same line. Prefer a test.

## Security

- **Code:** bandit rules (ruff `S`) on everything; no `assert` in the package
  for checks that matter.
- **Input:** a file that declares XML entities is refused; every other XML
  file is parsed without DTDs or network access, with size and object limits; `--sandbox` adds a capped process. See
  [Files from untrusted sources](../guide/untrusted-files.md).
- **Dependencies:** `pip-audit` in every gate run; Dependabot for Python,
  Rust and GitHub Actions, monthly.
- **Releases:** reproducible builds, a CycloneDX SBOM and SLSA provenance.
- **Reporting:** see the [security policy](security.md).
