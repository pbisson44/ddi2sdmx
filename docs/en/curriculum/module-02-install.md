---
description: >-
  Module 2 of the ddi2sdmx course: install ddi2sdmx, check that it works,
  add the extras you need, and get the course files.
---

# Module 2: Install ddi2sdmx

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Install `ddi2sdmx` with pip, uv or pipx, from PyPI or, before
      the first release, from GitHub.
    - **O2.** Check the installation with `ddi2sdmx --version` and find a
      command's options with `--help`.
    - **O3.** Add an optional extra, and tell which extra a command needs.
    - **O4.** Write the course files with `ddi2sdmx demo --with-inputs`, and
      say what each one is for.

**Prerequisites:** [Module 1](module-01-ddi-and-sdmx.md)

**Time:** 20 min self-paced / 30 min instructor-led.

**New in this module:** `pip install ddi2sdmx`, extras such as
`ddi2sdmx[fast]`, `ddi2sdmx --version`, `ddi2sdmx --help`,
`ddi2sdmx demo --with-inputs`

---

## 1. What you need

`ddi2sdmx` needs **Python 3.11 or newer** and runs on Linux, macOS and
Windows. Check your Python in a terminal (on Windows, `py` instead of
`python`):

<!-- docs-test: skip shows the Python version of the reader's computer -->

```bash
python --version
```

Work in a virtual environment, so the course does not change the Python your
other tools use:

<!-- docs-test: skip creates a virtual environment -->

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

---

## 2. Install

Choose one of the three installers. They give the same `ddi2sdmx` command.

=== "pip"

    <!-- docs-test: skip installs a package -->

    ```bash
    pip install ddi2sdmx
    ```

=== "uv"

    <!-- docs-test: skip installs a package -->

    ```bash
    uv tool install ddi2sdmx      # the command line, in its own environment
    uv add ddi2sdmx               # or as a dependency of your project
    ```

=== "pipx"

    <!-- docs-test: skip installs a package -->

    ```bash
    pipx install ddi2sdmx
    ```

!!! note "Before 0.0.1 reaches PyPI"
    Until the first release is published, install from GitHub:

    <!-- docs-test: skip installs a package -->

    ```bash
    pip install "ddi2sdmx @ git+https://github.com/pbisson44/ddi2sdmx"
    ```

---

## 3. Check that it works

```console
$ ddi2sdmx --version
ddi2sdmx, version ...
```

`--help` lists the commands; each command has its own `--help`:

```console
$ ddi2sdmx --help
Usage: ddi2sdmx [OPTIONS] COMMAND [ARGS]...
...
Commands:
  apply             Publish a conversion to a registry...
  batch             Run many conversions at once...
  convert           Convert a DDI-L file to an SDMX...
  demo              Run the bundled Labour Force Survey example.
  inspect           Show the waves, tables and SDMX components...
...
```

The commands and their options are described in French when your system's
language is French (`LANG=fr_CA.UTF-8`, for example), and in English
otherwise. The
[command-line reference](../reference/cli.md) has the same text for every
command.

---

## 4. Optional extras

The basic install converts, validates and records provenance. **Extras** add
the rest. Name them in square brackets, separated by commas:

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[fast,sparql]"
```

| Extra | Adds | Used by | Module |
| --- | --- | --- | --- |
| `fast` | A reader written in Rust: about twice as fast, same output | every conversion | |
| `validate` | `sdmx1`, a second opinion on the output | `--validate` | 4 |
| `proofs` | The Z3 solver | `prove` | 8 |
| `sparql` | Oxigraph, a SPARQL database | `prov load`, `prov query`, `prov trace` | 9 |
| `registry` | `httpx`, to talk to a registry | `plan`, `apply` | 11 |
| `search` | Typo-tolerant matching | `search` | 13 |
| `sign` | Sigstore | `sign`, `verify-signature` | 15 |
| `ai` | The Anthropic SDK | `suggest --ai` | 7 |

A command that needs a missing extra says which one to install. For the
whole course, install them all at once:

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[fast,validate,proofs,sparql,registry,search,sign]"
```

---

## 5. The course files

Make a folder for the course and write the example files into it:

```console
$ ddi2sdmx demo --with-inputs
Wrote LFS.xml
Wrote Ireland_LabourSurvey.xml
Wrote Survey_series.xml
Demo complete!
  SDMX DSD  : LFS_DSD.xml
  Provenance: LFS_provenance.ttl
...
```

You now have three input files and two outputs:

| File | What it is | Used in |
| --- | --- | --- |
| `LFS.xml` | The Irish Labour Force Survey 2020 in DDI-L 3.3: five variables, one wave | Modules 3–5 |
| `Ireland_LabourSurvey.xml` | Its questions, in a separate DDI-L file | Module 4 |
| `Survey_series.xml` | A small survey with two waves, 2024 and 2025, in English and French | Modules 5–6 |
| `LFS_DSD.xml` | The SDMX structure the demo built from `LFS.xml` | |
| `LFS_provenance.ttl` | Where each part of it came from | Module 9 |

Without `--with-inputs`, `demo` writes only the two outputs: a quick check
that the installation works.

---

## Exercises

!!! example "Scenario"
    Your team will take the course together next week. You prepare one
    laptop for the instructor and check that it has everything the course
    uses.

**Exercise 1 (O1, O2).** In a new virtual environment, install `ddi2sdmx`
and print its version. Then find, with `--help`, the option of `inspect` that
writes a starter configuration file.

??? success "Answer"
    <!-- docs-test: skip creates a virtual environment and installs a package -->

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install ddi2sdmx
    ```

    ```console
    $ ddi2sdmx --version
    ddi2sdmx, version ...
    $ ddi2sdmx inspect --help
    Usage: ddi2sdmx inspect [OPTIONS] FILE
    ...
      --write-config FILE ...
    ...
    ```

    The option is `--write-config FILE`.

**Exercise 2 (O3).** Module 9 queries provenance with `ddi2sdmx prov
query`, and Module 8 proves IDs with `ddi2sdmx prove`. Which extras do they
need, and which one command installs both?

??? success "Answer"
    `prov query` needs `sparql` and `prove` needs `proofs`:

    <!-- docs-test: skip installs a package -->

    ```bash
    pip install "ddi2sdmx[sparql,proofs]"
    ```

**Exercise 3 (O4).** In an empty folder, write the course files. Which file
would you use to practise choosing a wave, and why that one?

??? success "Answer"
    ```console
    $ ddi2sdmx demo --with-inputs
    Wrote LFS.xml
    Wrote Ireland_LabourSurvey.xml
    Wrote Survey_series.xml
    ...
    ```

    `Survey_series.xml`: it is the only file with two waves (2024 and 2025).
    `LFS.xml` has one.

---

## Quiz

???+ question "Question 1 (O1): Which Python versions can run `ddi2sdmx`?"
    **A.** 3.8 and newer.

    **B.** 3.10 and newer.

    **C.** 3.11 and newer.

    **D.** Only 3.13.

    ??? success "Answer"
        **C.** Python 3.11 or newer, on Linux, macOS and Windows.

???+ question "Question 2 (O2): How do you see every option of the `convert` command?"
    **A.** `ddi2sdmx --help convert`

    **B.** `ddi2sdmx convert --help`

    **C.** `ddi2sdmx help convert`

    **D.** `ddi2sdmx --version convert`

    ??? success "Answer"
        **B.** Each command has its own `--help`. The
        [command-line reference](../reference/cli.md) prints the same text.

???+ question "Question 3 (O3): You run `ddi2sdmx prov query` and it asks for an extra. Which install fixes it?"
    **A.** `pip install "ddi2sdmx[registry]"`

    **B.** `pip install "ddi2sdmx[sparql]"`

    **C.** `pip install "ddi2sdmx[fast]"`

    **D.** `pip install sparql`

    ??? success "Answer"
        **B.** The `sparql` extra installs Oxigraph, which `prov load`,
        `prov query` and `prov trace` use.

???+ question "Question 4 (O3): What does the `fast` extra change in the SDMX you get?"
    **A.** Nothing: the output is the same, only quicker to make.

    **B.** It writes SDMX-JSON instead of XML.

    **C.** It skips validation.

    **D.** It drops the provenance.

    ??? success "Answer"
        **A.** It adds a reader written in Rust. The tests check that both
        readers give byte-for-byte the same output.

???+ question "Question 5 (O4): You run `ddi2sdmx demo` without `--with-inputs`. Which files do you get?"
    **A.** `LFS.xml` and `Survey_series.xml`.

    **B.** `LFS_DSD.xml` and `LFS_provenance.ttl`.

    **C.** All five course files.

    **D.** None: `demo` only prints a summary.

    ??? success "Answer"
        **B.** Only the outputs. `--with-inputs` adds the three input files.

---

## Check yourself

- [ ] I can install `ddi2sdmx` with pip, uv or pipx. (O1)
- [ ] I can print the version and find a command's options with `--help`.
  (O2)
- [ ] I can install an extra and say which extra a command needs. (O3)
- [ ] I can write the course files with `ddi2sdmx demo --with-inputs` and say
  what each one is. (O4)

---

!!! tip "Instructor notes"
    - **Prepare the room.** Install the course on every machine before the
      session if you can: network access in training rooms is often slow or
      filtered. A wheel file copied on a USB key installs with
      `pip install ddi2sdmx-*.whl`.
    - **Common mistake:** on Windows, learners type `python` and get the
      Microsoft Store. Use `py` instead.
    - **Common mistake:** in zsh (the macOS default), `pip install
      ddi2sdmx[fast]` without quotes fails with "no matches found". Keep the
      quotes.
    - **Check the course files.** Ask everyone to run
      `ddi2sdmx demo --with-inputs` in an empty folder they will keep for the
      whole course. Every later module starts from that folder.
