---
description: >-
  How to run the ddi2sdmx course: preparing the room, timing each module,
  the mistakes learners make most, and how to adapt it to your own files.
---

# Instructor guide

This guide is for whoever runs the course for a team. Each module also ends
with its own instructor notes; this page covers what spans the course.

## Before the course

**One week before:**

- Check that every learner has Python 3.11 or newer and can install packages.
  In many offices that needs a ticket to the IT service: open it early.
- Install the course on a spare machine yourself, with every extra the
  modules use, and run each module's commands. It takes about an hour and
  finds the problems your learners would hit. Tier 2 uses two extras:
  `proofs` in Module 8 and `sparql` in Module 9, so install
  `"ddi2sdmx[proofs,sparql]"` on the learners' machines too.
- Decide whether learners will use their own DDI files in the exercises (see
  [Using your own files](#using-your-own-files)). If so, ask for them now.

**On the day:**

- Ask every learner to make one folder for the course and run
  `ddi2sdmx demo --with-inputs` in it. Every module starts from that folder.
- Have the [cheat sheet](cheat-sheet.md) open on a second screen or printed.
- Keep the [answer keys](answer-keys.md) to yourself: learners can open each
  answer on its module page when they are ready.

The commands below check a machine in one go: the version, the course files
and a validated conversion.

```bash
ddi2sdmx --version
ddi2sdmx demo --with-inputs
ddi2sdmx convert --physical LFS.xml --output-sdmx check.xml --validate
```

## Timing

The times are the ones each module gives. Instructor-led times include the
demonstrations and the discussion; add breaks on top.

| Module | Self-paced | Instructor-led | Where time goes |
| --- | --- | --- | --- |
| 1. DDI and SDMX | 30 min | 45 min | The table-sorting exercise: let the group argue |
| 2. Install ddi2sdmx | 20 min | 30 min | Installation problems: do it before the day if you can |
| 3. Look inside a DDI file | 30 min | 40 min | Reading the components table line by line |
| 4. Your first conversion | 30 min | 45 min | Opening the output and finding the DSD |
| 5. Languages, formats and config files | 30 min | 45 min | Editing the config file |
| 6. Survey waves and series | 30 min | 45 min | The merged DSD you get without `--physical-instance`, and its warning |
| 7. Reuse existing codelists and concepts | 30 min | 45 min | Reading the `suggest` list and deciding what to keep |
| 8. Mapping rules, keys from data, and proofs | 45 min | 60 min | Writing rules that fit both waves, then the key from a data file |
| 9. Provenance | 40 min | 55 min | Reading the graph: which SDMX object came from which DDI element |
| 10. Reproducible releases and the store | 40 min | 55 min | The correction recorded later, and `as-of` with `--known-at` |
| 11. Many conversions, and publishing to a registry | 45 min | 60 min | Working out the next version, and what `apply` refuses to do |
| 12. Capstone | 90 min | 120 min | The three projects, in pairs; keep 15 minutes to go through the rubrics |
| 13. Find variables, codes and concepts (optional) | 20 min | 30 min | Searches in both languages, and what one training choice changes |
| 14. Files you did not write (optional) | 30 min | 40 min | Each refusal, its message and its exit code |
| 15. Sign what you publish (optional) | 20 min | 30 min | What a signature proves that a hash does not |

A half-day workshop covers Modules 1–5 in about 3 h 25 min of teaching; a
full day, Modules 1–8 in 5 h 55 min; two days, Modules 1–12 in 10 h 45 min.
On a two-day course, end day 1 with Module 7, so that day 2 starts with
rules on files the group already knows and ends with the capstone. The
optional modules add 1 h 40 min; Module 14 fits after Module 4 for a team
that converts files from outside.

**Registries.** Module 11 shows `plan` and `apply` without running them: the
course needs no registry. If your office has a test instance of FMR or .Stat
Suite, run the module's commands against it, with credentials from
environment variables, never against the production registry.

## Running a session

- **Type the commands live.** Learners follow better when they see the
  command typed and the output appear, mistakes included, than when they read
  a slide.
- **Work in pairs for the exercises.** One types, the other reads the
  exercise and checks the output against the page. Swap at each exercise.
- **Use the quiz as a discussion.** Read a question aloud, let each pair
  choose a letter, then ask two pairs with different answers to explain.
- **End each module with Check yourself.** Ask everyone to tick the list in
  silence. A line many leave unticked tells you which part to go over again.

## Common mistakes

These come up in almost every group:

| Mistake | Symptom | Fix |
| --- | --- | --- |
| Running a command outside the course folder | `File not found` | `cd` to the course folder |
| `--dimension SEX,REGION` | `Unknown dimension variable(s)` | Repeat the option: `--dimension SEX --dimension REGION` |
| No `--output-sdmx` | A screen full of XML | Add `--output-sdmx FILE` |
| No quotes around extras in zsh | `no matches found` | `pip install "ddi2sdmx[fast]"` |
| Expecting a French label that is not in the file | English names in a bilingual output | Add the label in the DDI file; `ddi2sdmx` does not translate |
| `lang = "en, fr"` in a config file | English names only, and no warning | `lang = ["en", "fr"]` |
| No `--physical-instance` on a series file | `Warning: ... has 2 waves`, and one DSD for all of them | Add `--physical-instance`, with an ID from `inspect` |
| A wave ID in the wrong case | `'PI-2025' is not a wave in this file` | Copy the ID that `inspect` lists |
| `--reuse` without the file that defines the codelist | `... is not in the references` | Add `--reuse-from FILE` |
| A misspelt role in a rules file | `role: Input should be 'dimension' or 'attribute'` | Fix the spelling; run `ddi2sdmx mapping` before converting |
| The short root from `history` in `store diff` | `No object ... in the store.` | Use the full root that `record` printed |
| A typo in `--db` | An empty history, and `verify` passes | Check the file name: the typo made a new, empty store |

## Using your own files

The course files are small on purpose: five variables, one questionnaire, a
two-wave series. Once a group has finished Tier 1, the best practice is a file
of its own:

1. Ask the survey team for the DDI-L export of one survey, with its
   questionnaire if it is in a separate file.
2. Run `ddi2sdmx inspect` on it with the group before anyone converts.
   Real files have more variables, several waves, and labels missing in one
   language: each is a discussion.
3. Let each pair propose the dimensions, then compare. There is rarely one
   right answer; there are keys that the published tables can use and keys
   they cannot.
4. In Tier 2, ask for a series file and for the SDMX file of a codelist the
   office already publishes. Modules 6 and 7 on those files are the closest
   the course comes to a real release.

Files exported by Colectica, the DDI Questionnaire Designer or other tools
all work. A DDI-Codebook 2.5 or 2.6 file works too.

## Assessment

There is no exam. The [capstone](module-12-capstone.md) is the course's
assessment: three projects, each with a rubric whose lines are met or not
yet. Its instructor notes say how to run and mark it. For a record of
progress along the way, use:

- each module's **Check yourself** list, ticked by the learner;
- the quiz answers, given in pairs;
- for a team that needs more, a conversion of one of its own files, with a
  config file, reviewed by the instructor.
