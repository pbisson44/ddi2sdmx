---
description: >-
  A course that teaches you to turn DDI survey metadata into validated,
  bilingual SDMX structures with ddi2sdmx, from a first conversion to a
  traced, published release.
---

# Training course

Welcome to the `ddi2sdmx` course. It teaches you to turn the DDI
documentation of a survey into the SDMX structures a statistical office
publishes: codelists, concepts and Data Structure Definitions, in English
and French, checked, traced and ready for a registry. No prior experience
with SDMX is needed; you need to be comfortable in a terminal.

This is the place to learn `ddi2sdmx` step by step. The
[guide](../guide/convert.md) covers single tasks once you know the basics,
and the [reference](../reference/cli.md) lists every command and option.

!!! info "What this course covers"
    You will learn to look inside a DDI-L file, choose the dimensions of the
    published table, write bilingual SDMX in the format your registry reads,
    and save each conversion so anyone on your team can run it again. Then
    you will handle series, reuse the codelists your office already
    publishes, choose dimensions by rule, and keep a traced history of every
    release. Last, you will run many conversions at once, publish to a
    registry, and put it all together in a capstone.

## How the course is organized

The course has **twelve modules** in three tiers, and **three optional
modules**. Each module lists its prerequisites at the top, and the table
below repeats them.

- **Tier 1, Foundations:** by its end you can convert any DDI-L file to a
  validated SDMX structure, from the command line or from Python.
- **Tier 2, Real-world skills:** what real surveys bring. Several waves in
  one file, codelists shared with other surveys, rules that still hold next
  year, a record of where each part came from, and a history of what was
  published.
- **Tier 3, Applied practice:** many conversions in one run, publishing to a
  registry with the right version number, and a capstone of three releases
  from start to finish.
- **Optional modules:** searching many DDI files, converting files you did
  not write, and signing what you publish. Take them when your work needs
  them.

The times are the ones each module gives: working alone (self-paced), or in a
class with an instructor (instructor-led).

| # | Module | Self-paced | Instructor-led | Prerequisites |
| --- | --- | --- | --- | --- |
| **Tier 1: Foundations** | | | | |
| 1 | [DDI and SDMX](module-01-ddi-and-sdmx.md) | 30 min | 45 min | None |
| 2 | [Install ddi2sdmx](module-02-install.md) | 20 min | 30 min | Module 1 |
| 3 | [Look inside a DDI file](module-03-inspect.md) | 30 min | 40 min | Module 2 |
| 4 | [Your first conversion](module-04-first-conversion.md) | 30 min | 45 min | Module 3 |
| 5 | [Languages, formats and config files](module-05-languages-formats-config.md) | 30 min | 45 min | Module 4 |
| **Tier 2: Real-world skills** | | | | |
| 6 | [Survey waves and series](module-06-waves.md) | 30 min | 45 min | Module 5 |
| 7 | [Reuse existing codelists and concepts](module-07-reuse.md) | 30 min | 45 min | Module 6 |
| 8 | [Mapping rules, keys from data, and proofs](module-08-mapping-rules.md) | 45 min | 60 min | Module 7 |
| 9 | [Provenance: where each part came from](module-09-provenance.md) | 40 min | 55 min | Module 8 |
| 10 | [Reproducible releases and the store](module-10-store.md) | 40 min | 55 min | Module 9 |
| **Tier 3: Applied practice** | | | | |
| 11 | [Many conversions, and publishing to a registry](module-11-batch-and-registry.md) | 45 min | 60 min | Module 10 |
| 12 | [Capstone: three releases, start to finish](module-12-capstone.md) | 90 min | 120 min | Module 11 |
| **Optional modules** | | | | |
| 13 | [Find variables, codes and concepts](module-13-search.md) | 20 min | 30 min | Module 3 |
| 14 | [Files you did not write](module-14-untrusted-files.md) | 30 min | 40 min | Module 4 |
| 15 | [Sign what you publish](module-15-signing.md) | 20 min | 30 min | Module 10 |

Each module starts with numbered **learning objectives** (O1, O2...): what
you can do by the end of it. Each exercise and quiz question is tagged with
the objectives it practises, for example **Exercise 2 (O3)**. Each module
ends with a **Check yourself** list, one line per objective. Tick each line
before you move on; for a line you cannot tick, redo the exercises with that
tag.

Every command on these pages is run by the project's tests, with the output
shown: what you see is what you will get.

## Where do I start?

Pick the row that fits you best.

| I am a... | Start at | I can skim | Spend extra time on |
| --- | --- | --- | --- |
| Survey methodologist (know DDI, not SDMX) | Module 1 | Module 2 | Modules 1, 4 and 8: what SDMX calls things, and choosing dimensions by hand and by rule |
| Dissemination officer (know SDMX, not DDI) | Module 1 | Module 2 | Modules 1, 3 and 7: what a DDI file holds, and reusing your codelists |
| Metadata specialist (know both) | Module 2 | Module 1 | Modules 5, 7, 8 and 13, then the guide |
| Developer automating conversions | Module 2 | Modules 1 and 3 | The Python parts of Modules 3–6, Modules 11 and 14, then the automation track below |
| Responsible for what is published | Module 2 | Modules 1 and 3 | Modules 9, 10, 11 and 15: provenance, the release store, registries and signatures |

### Automation track

For teams that run conversions in a pipeline. Take Modules 2–5, then work
through these pages in order:

| Session | Focus | Pages |
| --- | --- | --- |
| Python (30 min) | Inspect and convert from a script | [Module 3, section 5](module-03-inspect.md#5-inspect-from-python), [Module 4, section 6](module-04-first-conversion.md#6-the-same-conversion-from-python), [`convert` reference](../reference/api/convert.md) |
| Saved conversions (30 min) | One config per release, run the same way every time | [Module 5](module-05-languages-formats-config.md), [Config files](../guide/config.md), [Batch runs](../guide/batch.md) |
| Failing safely (40 min) | Exit codes and untrusted input | [Module 14](module-14-untrusted-files.md), [Exit codes](../reference/exit-codes.md), [Untrusted files](../guide/untrusted-files.md) |
| Every wave (30 min) | Convert each wave of a series in a loop | [Module 6, section 8](module-06-waves.md#8-every-wave-from-python), [Many conversions](../guide/batch.md) |
| Provenance (30 min) | Answer where a code came from, from a script | [Module 9, section 4](module-09-provenance.md#4-read-it-from-python), [Provenance reference](../reference/api/provenance.md) |
| Releases (45 min) | The same bytes on every run, and a history of releases | [Module 10](module-10-store.md), [Store reference](../reference/api/store.md) |
| Batches and registries (60 min) | Many configs in one run, the next version, and publishing | [Module 11](module-11-batch-and-registry.md), [Registries](../guide/registries.md), [Registry reference](../reference/api/registry.md) |

## The big picture

This is the process you will learn:

```mermaid
flowchart LR
    A[DDI-L file<br>from the survey team] --> B[inspect<br>waves and variables]
    B --> C[choose dimensions, wave,<br>languages, reuse, rules]
    C --> D[convert --validate]
    D --> E[SDMX structure<br>codelists, concepts, DSD]
    D --> F[provenance<br>where each part came from]
    E --> H[store<br>every release kept]
    E --> G[registry<br>FMR or .Stat Suite]
```

## Suggested schedules

Each total adds up the modules' own times, without breaks or setup.

| Format | Modules | Instructor-led | Self-paced |
| --- | --- | --- | --- |
| Half-day workshop | 1–5 | 3 h 25 min | 2 h 20 min |
| Full-day workshop | 1–8 | 5 h 55 min | 4 h 05 min |
| Two-day workshop | Day 1: 1–7; day 2: 8–12 | 10 h 45 min | 7 h 40 min |
| Self-paced | One module per session | Not applicable | 7 h 40 min over twelve sessions: about two and a half weeks at one session per weekday |

The optional modules add 1 h 40 min instructor-led, or 1 h 10 min
self-paced. On a two-day workshop, Module 14 fits after Module 4 for a team
that converts files from outside.

## Supplementary resources

- [Instructor guide](instructor-guide.md): how to run the course, timings and
  common mistakes.
- [Cheat sheet](cheat-sheet.md): every command and Python call the course
  uses, by task.
- [Answer keys](answer-keys.md): all solutions on one page, for instructors.
  Learners can open the answer under each exercise instead.
- [Guide](../guide/convert.md): one page per task.
- [Command-line reference](../reference/cli.md): every command and option.
- [How the mapping works](../concepts/mapping.md): what each DDI object
  becomes in SDMX.
