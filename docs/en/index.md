---
description: Turn DDI survey metadata into validated, bilingual SDMX structures.
hide:
  - navigation
  - toc
---

<!-- pyml disable-next-line md041-->
<div class="hero" markdown>

<img class="hero__logo" src="assets/logo.svg" alt="">

# ddi2sdmx

<p class="hero__tagline">Turn DDI survey metadata into SDMX structures a registry
can load: validated, bilingual, reproducible and traceable to the source.</p>

<div class="hero__actions" markdown>

[Start the course :lucide-arrow-right:](curriculum/index.md){ .md-button .md-button--primary }
[:fontawesome-brands-github: View on GitHub](https://github.com/pbisson44/ddi2sdmx){ .md-button }

</div>

<div class="hero__badges" markdown>

[![PyPI version](https://img.shields.io/pypi/v/ddi2sdmx?color=0f766e)](https://pypi.org/project/ddi2sdmx/)
[![Python versions](https://img.shields.io/pypi/pyversions/ddi2sdmx?color=4f46e5)](https://pypi.org/project/ddi2sdmx/)
[![CI](https://img.shields.io/github/actions/workflow/status/pbisson44/ddi2sdmx/ci.yml?branch=main&label=CI)](https://github.com/pbisson44/ddi2sdmx/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/pbisson44/ddi2sdmx?color=64748b)](https://github.com/pbisson44/ddi2sdmx/blob/main/LICENSE)

</div>

</div>

<div class="terminal" aria-label="Terminal: install ddi2sdmx and run the demo">
<div class="terminal__bar" aria-hidden="true"><span></span><span></span><span></span></div>
<div class="terminal__body">
<span data-ty="input">pip install ddi2sdmx</span>
<span data-ty="input">ddi2sdmx demo</span>
<span data-ty="ok" data-ty-delay="700">Demo complete!</span>
<span data-ty="output">  SDMX DSD  : LFS_DSD.xml</span>
<span data-ty="output">  Provenance: LFS_provenance.ttl</span>
<span data-ty="output"> </span>
<span data-ty="output">Input          : DDI-L 3.3</span>
<span data-ty="output">Variables      : 5</span>
<span data-ty="output">Codelists      : 4</span>
<span data-ty="output">Dimensions     : 4</span>
<span data-ty="output">Attributes     : 1</span>
<span data-ty="output">Questions linked: 3</span>
</div>
</div>

## Why ddi2sdmx { .section-title }

<p class="section-lead">Survey metadata is written once, in DDI. ddi2sdmx turns it
into the structures that SDMX registries and dissemination systems expect, with
nothing typed twice.</p>

<div class="grid cards" markdown>

- :lucide-file-input:{ .lg } **Reads DDI**

    ---

    DDI-Lifecycle 3.1, 3.2 and 3.3, Colectica `FragmentInstance` and nested
    `DDIInstance` files, and DDI-Codebook 2.5 and 2.6, aggregate tables
    included.

- :lucide-file-output:{ .lg } **Writes SDMX**

    ---

    Codelists, concept scheme, Data Structure Definition and Dataflow, in
    SDMX-ML 3.0, SDMX-ML 2.1 or SDMX-JSON 2.0. The study's documentation as
    reference metadata too, from DDI-Codebook or DDI-L.

- :lucide-languages:{ .lg } **Bilingual**

    ---

    Labels in English, French or both, straight from the DDI file. A missing
    translation is never faked.

- :lucide-shield-check:{ .lg } **Validated**

    ---

    `--validate` checks the official schema of each format, duplicate IDs and
    every reference. The schemas ship with the package.

- :lucide-fingerprint:{ .lg } **Reproducible**

    ---

    The same input and settings give the same bytes, with content IDs and
    canonical output for hashing, signing and diffing.

- :lucide-git-branch:{ .lg } **Traceable**

    ---

    An optional PROV-O file links every code, concept and component to the DDI
    item, file, line and byte it came from.

- :lucide-cloud-upload:{ .lg } **Registry-ready**

    ---

    `plan` shows what would change in a Fusion Metadata Registry or .Stat Suite
    and proposes the next version; `apply` publishes it.

- :lucide-zap:{ .lg } **Fast and safe**

    ---

    An optional Rust reader, a cache that skips unchanged files, and hardened
    parsing with limits and a sandbox for untrusted input.

</div>

## How it works { .section-title }

<p class="section-lead">One pass over the DDI file, a plan you can inspect, and
an output checked against the official schema.</p>

```mermaid
flowchart LR
  A[DDI-L or<br>DDI-Codebook file] --> B(Read<br>variables, codes,<br>concepts, waves)
  B --> C(Plan<br>dimensions,<br>attributes, IDs)
  C --> D(Write<br>SDMX-ML 3.0 / 2.1<br>or SDMX-JSON 2.0)
  D --> E{Validate}
  E --> F[SDMX structure]
  E --> G[PROV-O provenance]
```

## A real survey { .section-title }

<p class="section-lead">The Labour Force Survey example the course uses: a
DDI-L file with five variables, and its questionnaire.</p>

![A terminal window. ddi2sdmx inspect LFS.xml lists one wave and five variables with the role each would get. ddi2sdmx convert, with SEX and REGION as dimensions, then validates the output and prints its summary: 5 variables, 4 codelists, 2 dimensions, 3 attributes, 3 questions linked.](assets/figures/terminal-lfs.svg){ loading=lazy }

What the conversion made of each variable: sex and region form the key,
the other three describe each figure, and the measure SDMX needs is added.

```mermaid
--8<-- "docs/figures/en/lfs-mapping.mmd"
```

## In a few lines { .section-title }

<!-- docs-test: given my_survey.xml tests/data/household_survey.xml -->

=== "Command line"

    ```bash
    ddi2sdmx inspect my_survey.xml             # (1)!
    ddi2sdmx convert --physical my_survey.xml \
        --dimension SEX --dimension REGION \
        --lang en --lang fr --validate \
        --output-sdmx my_survey_DSD.xml        # (2)!
    ```

    1. Lists the waves and every variable, with the role it would get.
    2. Writes the codelists, concept scheme and DSD, then checks them.

=== "Python"

    ```python
    from ddi2sdmx import convert

    result = convert(
        "my_survey.xml",
        dimensions=["SEX", "REGION"],
        lang=["en", "fr"],
        validate=True,
        output_sdmx="my_survey_DSD.xml",
        output_prov="my_survey_prov.ttl",  # (1)!
    )
    print(result.stats)
    ```

    1. Where every SDMX element came from, as PROV-O Turtle.

=== "Config file"

    ```toml title="my_survey.toml"
    physical = "my_survey.xml"
    agency = "CA_STATCAN"
    lang = ["en", "fr"]
    dimensions = ["SEX", "REGION"]
    dataflow = true
    validate = true
    output_sdmx = "my_survey_DSD.xml"
    ```

    Run it with `ddi2sdmx convert --config my_survey.toml`.

## Where next { .section-title }

<div class="grid cards" markdown>

- :lucide-rocket:{ .lg } **[Start the course](curriculum/index.md)**

    Install, then learn step by step, from a first conversion to a release.

- :lucide-compass:{ .lg } **[Guide](guide/convert.md)**

    Bilingual output, config files, registries, batches and more.

- :lucide-lightbulb:{ .lg } **[Concepts](concepts/ddi-l.md)**

    DDI-L and SDMX in brief, how one maps to the other, and where DCAT
    catalogues fit in.

- :lucide-book-marked:{ .lg } **[Reference](reference/cli.md)**

    Every command, option, config key and Python function.

</div>

**Writing DDI, or loading it into a graph?** ddi2sdmx has two sister
packages: [ddi-l](https://pbisson44.github.io/ddi-l/latest/) writes and
checks DDI-L files, and [ddigraph](https://pbisson44.github.io/ddigraph/)
loads them into a graph. See
[Use ddi2sdmx with ddi-l and ddigraph](guide/sister-packages.md).
