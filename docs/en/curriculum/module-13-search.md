---
description: >-
  Module 13 of the ddi2sdmx course: index many DDI files, find variables,
  codes and questions in English or French, follow their links, and teach
  the ranking which result was right.
---

# Module 13: Find variables, codes and concepts

!!! info "Learning objectives"
    By the end of this module, you can:

    - **O1.** Index several DDI files with `ddi2sdmx search --file`, keep the
      index in a file with `--db`, and read a result line: score, kind,
      name, label and key.
    - **O2.** Find variables, codes and questions in English or French, with
      or without accents and with typos, and narrow the results with
      `--kind`, `--limit` and `--json`.
    - **O3.** Show what an item links to (its codelist, question, waves or
      codes) with `--related`, and draw it with `--dot`.
    - **O4.** Teach the ranking which result was right with `--chose` and
      `--train`, and say why one choice can change other searches.
    - **O5.** Search, expand a query and follow links from Python with
      `Catalog`.

**Prerequisites:** [Module 3](module-03-inspect.md)

**Time:** 20 min self-paced / 30 min instructor-led.

This module is optional: take it if you look for variables, codelists or
questions across many DDI files, for example to find the variable and
codelist other surveys already use before you make a new one.

**New in this module:** `ddi2sdmx search`, `--file`, `--db`, `--kind`,
`--limit`, `--json`, `--related`, `--dot`, `--chose`, `--train`,
`--vectors`, `Catalog`, `Catalog.search()`, `Catalog.expand()`,
`Catalog.neighbours()`

---

## 1. One index for many files

A statistical office keeps the DDI files of every survey and every wave.
Before you make a codelist for sex or region, you want the one your office
already publishes. `inspect` ([Module 3](module-03-inspect.md)) shows one
file at a time; `search` looks through many at once.

`search` first builds an **index**: a list of every variable, codelist,
code, concept and question in the files, with their labels, ready to be
searched. Give each file with `--file`, and the index file with `--db` to
keep it for later searches. Work in the course folder:

```console
$ ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --db catalog.db
Indexed 27 items from LFS.xml.
Indexed 3 items from Ireland_LabourSurvey.xml.
Indexed 9 items from Survey_series.xml.
```

With no search words, the command only indexes. The counts add up:

- `LFS.xml`: 5 variables, 4 codelists and 18 codes;
- `Ireland_LabourSurvey.xml`: 3 questions;
- `Survey_series.xml`: 3 variables, 2 codelists and 4 codes.

The waves are kept too, for the links of section 5, but they are not counted
and not searched.

`catalog.db` is a SQLite file. Later commands read it with `--db catalog.db`
and need no `--file`. Without `--db`, the index lives in memory and is gone
when the command ends. Indexing a file again replaces its items, so run the
same command when a survey team sends a new version.

Each item is filed under the name of its file, without the folder. A file
called `survey.xml` from another folder replaces the first one's items, and
the command warns you, naming both folders. Give each file its own name to
keep both.

---

## 2. Read a result

Give the words to look for after `search`:

```console
$ ddi2sdmx search sex --db catalog.db
  7.26  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
  7.08  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
  5.65  codelist  cl-sex               Sex  [Survey_series.xml:codelist:cl-sex]
  4.87  codelist  CL_SEX               Sex  [LFS.xml:codelist:CL_SEX]
  4.29  question  Q_SEX                What is your sex? Male or Female.  [Ireland_LabourSurvey.xml:question:Q_SEX]
  4.20  code      1                    Male  [LFS.xml:code:CL_SEX/1]
  4.14  code      1                    Male  [Survey_series.xml:code:cl-sex/1]
  4.14  code      2                    Female  [LFS.xml:code:CL_SEX/2]
  4.08  code      2                    Female  [Survey_series.xml:code:cl-sex/2]
```

Both files have a sex variable and a sex codelist, and the questionnaire has
the question. Each line has five parts:

| Part | Meaning | First line |
| --- | --- | --- |
| Score | How well the item matches; higher is better | 7.26 |
| Kind | `variable`, `codelist`, `code`, `concept` or `question` | `variable` |
| Name | The variable name, codelist ID, code value or question ID | `SEX` |
| Label | Its label, or a question's text | `Sex of person` |
| Key | `file:kind:ID`, in brackets: give it to `--related` and `--chose` | `Survey_series.xml:variable:v-sex` |

A code's ID is its codelist and its value: `LFS.xml:code:CL_SEX/2` is code
`2` of `CL_SEX`.

A search reads names, labels and some other text, such as a question's
text or the label of a code's codelist, and names count most. That is why
`Male` and `Female` are found by `sex`: their codelist is labelled `Sex`. A
score only ranks the results of one search. It changes when you add files,
so do not compare the scores of two searches.
[Search your metadata](../guide/search.md) sums up what the index does.

---

## 3. English, French and typos

A search ignores case and accents, and it understands some French even in a
file labelled in English only. `LFS.xml` has no French, yet:

```console
$ ddi2sdmx search sexe --db catalog.db
  5.82  codelist  cl-sex               Sex  [Survey_series.xml:codelist:cl-sex]
  5.38  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
  5.27  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
  5.03  codelist  CL_SEX               Sex  [LFS.xml:codelist:CL_SEX]
...
```

Nothing was translated by a model. The index learns pairs of words from the
items your files label in both languages. In `Survey_series.xml`, two items
have `Sex` in their English label and `Sexe` in their French one (the
variable and its codelist), so the index learned that `sexe` goes with
`sex`, and finds the English-only labels of `LFS.xml` too.

One item is not enough to learn a pair:

```console
$ ddi2sdmx search femme --db catalog.db
  5.66  code      2                    Female  [Survey_series.xml:code:cl-sex/2]
```

Only one item is labelled `Female` and `Femme`, so the index did not pair
them. `femme` finds the code that has the French label, and not the English
`Female` of `LFS.xml`. The more bilingual files you index, the more pairs the
index learns.

Accents do not matter: `région` and `region` give the same results. A word
that is not in the index is matched to the closest words that are:

```console
$ ddi2sdmx search employmnet --db catalog.db
  5.06  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
  5.05  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
  4.97  code      2                    Unemployed  [LFS.xml:code:CL_EMPSTAT/2]
  4.92  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
  4.16  code      3                    Inactive  [LFS.xml:code:CL_EMPSTAT/3]
  3.97  question  Q_EMPSTAT            What is your current employment status? Are you employed, unemployed and looking for work, or not in the labour force?  [Ireland_LabourSurvey.xml:question:Q_EMPSTAT]
```

Words of fewer than four letters are not corrected: spell `sex` right. With
the `search` extra ([Module 2](module-02-install.md)), close spellings come
from rapidfuzz; without it, from Python's `difflib`, which is slower on a
large index and can pick slightly different words.

The text of a question is searched too, so you can look for words a
respondent heard:

```console
$ ddi2sdmx search "how old" --db catalog.db
  5.25  question  Q_AGE                How old are you? Please give your age in completed years.  [Ireland_LabourSurvey.xml:question:Q_AGE]
```

---

## 4. Narrow the results

On an office's files, `region` can return hundreds of codes. `--kind` keeps
one kind of item; repeat it for more than one:

```console
$ ddi2sdmx search region --db catalog.db --kind variable
  6.70  variable  REGION               Region  [Survey_series.xml:variable:v-region]
  6.69  variable  Region               Region  [LFS.xml:variable:V_REGION]
```

`--limit` sets how many results are shown, 10 by default:

```console
$ ddi2sdmx search region --db catalog.db --kind code --limit 3
  3.91  code      01                   Border  [LFS.xml:code:CL_REGION/01]
  3.91  code      02                   Dublin  [LFS.xml:code:CL_REGION/02]
  3.89  code      04                   Midland  [LFS.xml:code:CL_REGION/04]
```

The course files have no concepts (no concept scheme), so:

```console
$ ddi2sdmx search sex --db catalog.db --kind concept
No match.
```

In a file that has them, a concept's name, label and description are
searched like the rest.

For a script, `--json` prints the results as a list:

```console
$ ddi2sdmx search income --db catalog.db --json
[
  {
    "key": "Survey_series.xml:variable:v-income",
    "kind": "variable",
    "name": "INCOME",
    "label": "Total income",
    "score": 7.654109
  }
]
```

No match is not an error: the exit code is 0 either way. With `--json`, a
script tells them apart by the empty list:

```console
$ ddi2sdmx search salary --db catalog.db --json
[]
```

The [command-line reference](../reference/cli.md#ddi2sdmx-search) lists
every option of `search`.

---

## 5. What an item links to

You found a variable. Which codelist does it use, which question asked it,
and in which waves is it? `--related` takes a key, copied from the brackets
of a result, and lists the items it links to:

```console
$ ddi2sdmx search --db catalog.db --related LFS.xml:variable:V_SEX
-> codelist    LFS.xml:codelist:CL_SEX
-> question    Ireland_LabourSurvey.xml:question:Q_SEX
-> wave        LFS.xml:wave:PI_LFS_2020
```

Each line has a direction, the kind of link, and the other item's key. `->`
reads "has": the variable has the codelist `CL_SEX`. `<-` reads "is ... of":
on the codelist, `<- codelist of` names a variable it is the codelist of. The sex variable of
`LFS.xml` uses `CL_SEX`, was asked by question `Q_SEX`, and is in the one
wave, `PI_LFS_2020`.

The question itself is in `Ireland_LabourSurvey.xml`. `LFS.xml` names
`Q_SEX` but does not hold it, so the link goes to the question of that ID in
the other indexed file. It works from both ends: `--related` on the question
shows the variable that links to it:

```console
$ ddi2sdmx search --db catalog.db --related Ireland_LabourSurvey.xml:question:Q_SEX
<- question of LFS.xml:variable:V_SEX
```

When no indexed file holds the target, the link keeps the key it was given,
starting with the variable's own file. Index the questionnaire too, and the
link finds the question.

A codelist links to its codes, and the `<-` lines show the variables of its
file that use it:

```console
$ ddi2sdmx search --db catalog.db --related LFS.xml:codelist:CL_SEX
-> code        LFS.xml:code:CL_SEX/1
-> code        LFS.xml:code:CL_SEX/2
<- codelist of LFS.xml:variable:V_SEX
```

A key that is not in the index stops with an error. Copy it whole, file name
included, without the brackets:

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx search --db catalog.db --related "[LFS.xml:codelist:CL_SEX]"
No item [LFS.xml:codelist:CL_SEX] in the index. Keys look like FILE:KIND:ID; search first and copy one from the brackets at the end of a result.
```

`--dot` prints the same links as a Graphviz graph, to draw or paste into a
report:

```console
$ ddi2sdmx search --db catalog.db --related Survey_series.xml:variable:v-sex --dot
digraph ddi {
  rankdir=LR;
  "Survey_series.xml:codelist:cl-sex" [label="codelist:cl-sex\nSex"];
  "Survey_series.xml:variable:v-sex" [label="variable:v-sex\nSex of person"];
  "Survey_series.xml:wave:pi-2024" [label="wave:pi-2024\nSurvey 2024"];
  "Survey_series.xml:wave:pi-2025" [label="wave:pi-2025\nSurvey 2025"];
  "Survey_series.xml:variable:v-sex" -> "Survey_series.xml:codelist:cl-sex" [label="codelist"];
  "Survey_series.xml:variable:v-sex" -> "Survey_series.xml:wave:pi-2024" [label="wave"];
  "Survey_series.xml:variable:v-sex" -> "Survey_series.xml:wave:pi-2025" [label="wave"];
}
```

Save it to a file and draw it with Graphviz's `dot` program:

```bash
ddi2sdmx search --db catalog.db --related Survey_series.xml:variable:v-sex --dot > v-sex.dot
```

<!-- docs-test: skip needs Graphviz, which the tests do not install -->

```bash
dot -Tsvg v-sex.dot -o v-sex.svg
```

Drawn, the graph shows that the sex variable is in both waves of the series:

```mermaid
flowchart LR
    V["variable:v-sex<br>Sex of person"] -->|codelist| C["codelist:cl-sex<br>Sex"]
    V -->|wave| W1["wave:pi-2024<br>Survey 2024"]
    V -->|wave| W2["wave:pi-2025<br>Survey 2025"]
```

To reuse the codelist you found in your own conversion, see
[Module 7](module-07-reuse.md).

---

## 6. Teach the ranking

The score adds up six clues, each with a weight: how well the words match
(`bm25`), the share of the query's words found (`coverage`), whether the
query is the item's exact name (`name`), how close the spelling is
(`fuzzy`), vector similarity (`vector`, with `--vectors`), and a constant
(`bias`). The default weights are a reasonable start. When your team keeps
picking a result that is not first, record the choice with `--chose`, and
fit the weights to the choices with `--train`.

The weights are kept in the index file, so training changes the order for
everyone who uses it. Try it on an index of its own:

```console
$ ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --db practice.db
Indexed 27 items from LFS.xml.
Indexed 3 items from Ireland_LabourSurvey.xml.
Indexed 9 items from Survey_series.xml.
$ ddi2sdmx search sex --db practice.db --chose LFS.xml:variable:V_SEX
Recorded: 'LFS.xml:variable:V_SEX' for 'sex'.
$ ddi2sdmx search --db practice.db --train
Learned from 8 pairs: bm25=-0.64, coverage=3.00, name=3.34, fuzzy=2.74, vector=2.00, bias=0.00
$ ddi2sdmx search sex --db practice.db --limit 3
  7.23  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
  6.01  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
  3.51  codelist  CL_SEX               Sex  [LFS.xml:codelist:CL_SEX]
```

`--train` searched `sex` again, with the default weights, and learned from
8 pairs: the chosen variable against each of the 8 other results. The
`LFS.xml` variable is now first: its label, `Sex`, is the query's exact word
and closer in spelling than `Sex of person`, so the weights now trust the
exact name (`name`) and spelling (`fuzzy`) more, and word counts (`bm25`)
less. A weight can go below zero; only the order of the results matters.
`coverage` and `vector` kept their defaults: every result found the query's
one word, and there were no vectors, so they told the results apart in no
way. Each `--train` starts again from the default weights and stays close to
them, so training twice on the same choices gives the same weights.

The six weights apply to every query, so one choice can upset other
searches. Compare `employment` on the index with the default weights and on
the trained one:

```console
$ ddi2sdmx search employment --db catalog.db --limit 3
  5.06  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
  5.05  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
  5.00  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
$ ddi2sdmx search employment --db practice.db --limit 3
  4.27  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
  4.10  code      2                    Unemployed  [LFS.xml:code:CL_EMPSTAT/2]
  3.67  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
```

The variable `Employment Status` matched on word counts, which the choice
for `sex` taught the index to trust less: it has left the first three.
Training learns how much each clue counts, for all queries; it does not
store an answer for each query. Record choices as people search, over many
different queries, and train when you have a good number.

`--vectors` adds the `vector` clue: it compares the spelling of the query
with each item's text, in groups of three letters, with no model and nothing
to download. Give it both when you index and when you search; an index built
without it has no vectors. In one command, both happen at once:

```console
$ ddi2sdmx search sex --vectors --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --limit 2
Indexed 27 items from LFS.xml.
Indexed 3 items from Ireland_LabourSurvey.xml.
Indexed 9 items from Survey_series.xml.
  9.08  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
  8.81  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
```

Compare section 2: the variable labelled just `Sex` now comes first.

---

## 7. Search from Python

The command is built on `Catalog`, which you can use from a script, for
example to check a list of variable names against the office's index.
Open the index file, and close it at the end with a `with` block:

```python
from ddi2sdmx.search.engine import Catalog

with Catalog("catalog.db") as catalog:
    for hit in catalog.search("sexe", limit=4, kinds=["variable", "codelist"]):
        print(f"{hit.score:.2f} {hit.kind} {hit.name} {hit.file}")
```

Expected output:

```text
5.82 codelist cl-sex Survey_series.xml
5.38 variable SEX Survey_series.xml
5.27 variable Sex LFS.xml
5.03 codelist CL_SEX LFS.xml
```

Each result is a `Hit`, with the parts of a result line (`score`, `kind`,
`name`, `label`, `key`) and the `file` it comes from. `expand()` shows which
other words each query word also matches: close spellings and learned
translations. `neighbours()` gives the links of `--related`:

```python
with Catalog("catalog.db") as catalog:
    print(catalog.expand("sexe femme employmnet"))
    for direction, kind, key in catalog.neighbours("Survey_series.xml:variable:v-sex"):
        print(direction, kind, key)
```

Expected output:

```text
{'sexe': ['sex'], 'femme': [], 'employmnet': ['employment']}
out codelist Survey_series.xml:codelist:cl-sex
out wave Survey_series.xml:wave:pi-2024
out wave Survey_series.xml:wave:pi-2025
```

`Catalog()` with no file keeps the index in memory, and `add_file()` indexes
a file and returns how many items it added:

```python
with Catalog() as catalog:
    print(catalog.add_file("Survey_series.xml"))
    print(catalog.search("revenu")[0].key)
```

Expected output:

```text
9
Survey_series.xml:variable:v-income
```

The [search reference](../reference/api/search.md) lists every method,
including `record_choice()`, `train()` and `to_dot()`, and `MetadataIndex`,
an older index of one DDI file and its questionnaire, kept in memory.

---

## Exercises

!!! example "Scenario"
    Your office is designing a new survey. Its team asks you which sex and
    region variables and codelists the office already uses, in which waves,
    so the new survey can reuse them instead of making new ones. Some of the
    team search in French, and some type fast.

**Exercise 1 (O1, O2).** Index the three course files into `office.db`.
Then find the variables about sex with the French word `sexe`, and only
variables. Which files have one, and what are their keys?

??? success "Answer"
    ```console
    $ ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
        --file Survey_series.xml --db office.db
    Indexed 27 items from LFS.xml.
    Indexed 3 items from Ireland_LabourSurvey.xml.
    Indexed 9 items from Survey_series.xml.
    $ ddi2sdmx search sexe --db office.db --kind variable
      5.38  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
      5.27  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
    ```

    Both files have one: `Survey_series.xml:variable:v-sex` and
    `LFS.xml:variable:V_SEX`. The `LFS.xml` variable is labelled in English
    only; it is found because the bilingual labels of `Survey_series.xml`
    taught the index that `sexe` goes with `sex`.

**Exercise 2 (O2, O3).** A colleague types `regoin`. Find the region
codelists in `office.db` with that word. List the codes of the one in
`Survey_series.xml`, and say in which waves its variable is.

??? success "Answer"
    ```console
    $ ddi2sdmx search regoin --db office.db --kind codelist
      4.56  codelist  cl-region            Region  [Survey_series.xml:codelist:cl-region]
      4.55  codelist  CL_REGION            Region  [LFS.xml:codelist:CL_REGION]
    $ ddi2sdmx search --db office.db --related Survey_series.xml:codelist:cl-region
    -> code        Survey_series.xml:code:cl-region/N
    -> code        Survey_series.xml:code:cl-region/S
    <- codelist of Survey_series.xml:variable:v-region
    $ ddi2sdmx search --db office.db --related Survey_series.xml:variable:v-region
    -> codelist    Survey_series.xml:codelist:cl-region
    -> wave        Survey_series.xml:wave:pi-2025
    ```

    The typo is matched to `region`. `cl-region` has two codes, `N` and `S`,
    and is used by the variable `v-region`, which is in the 2025 wave only.

**Exercise 3 (O4).** The team searches `employment` and always wants the
variable, not a code. In `office.db`, record that choice, train, and check
the first three results. What became of the code `Employed`?

??? success "Answer"
    ```console
    $ ddi2sdmx search employment --db office.db --limit 3
      5.06  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
      5.05  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
      5.00  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
    $ ddi2sdmx search employment --db office.db --chose LFS.xml:variable:V_EMPSTAT
    Recorded: 'LFS.xml:variable:V_EMPSTAT' for 'employment'.
    $ ddi2sdmx search --db office.db --train
    Learned from 5 pairs: bm25=5.16, coverage=3.00, name=2.00, fuzzy=0.67, vector=2.00, bias=0.00
    $ ddi2sdmx search employment --db office.db --limit 3
     10.43  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
      9.61  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
      8.70  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
    ```

    The variable is first. `Employed` went from first to third: it was one
    of the 5 results the variable had to beat, and the new weights trust word
    counts (`bm25`) much more and spelling (`fuzzy`) less. They apply to
    every query now, which is why the team should keep recording choices
    before they rely on the order.

**Exercise 4 (O5).** From Python, with `office.db`, print the key of each
variable that matches `sex`, and the waves it is in.

??? success "Answer"
    ```python
    from ddi2sdmx.search.engine import Catalog

    with Catalog("office.db") as catalog:
        for hit in catalog.search("sex", kinds=["variable"]):
            waves = [key for _, kind, key in catalog.neighbours(hit.key) if kind == "wave"]
            print(hit.key, waves)
    ```

    Expected output:

    ```text
    Survey_series.xml:variable:v-sex ['Survey_series.xml:wave:pi-2024', 'Survey_series.xml:wave:pi-2025']
    LFS.xml:variable:V_SEX ['LFS.xml:wave:PI_LFS_2020']
    ```

    The series' sex variable is in both waves, and the Labour Force Survey's
    in its one wave: a variable the office has kept from one wave to the
    next, and a good one to reuse.

---

## Quiz

???+ question "Question 1 (O1): You run `ddi2sdmx search sex` with no `--file` and no `--db`, and it stops with `Nothing to search`. Why?"
    **A.** None of the files in the folder has a sex variable.

    **B.** There is no index: without `--db` it would live in memory, and no
    file was given to fill it.

    **C.** You must add `--kind variable`.

    **D.** The `search` extra is not installed.

    ??? success "Answer"
        **B.** `search` only looks in its index. Give the files with `--file`,
        or an index you built earlier with `--db`.

???+ question "Question 2 (O1): What does the key `LFS.xml:code:CL_SEX/2` name?"
    **A.** The second variable of `LFS.xml`.

    **B.** Code `2` of the codelist `CL_SEX`, in `LFS.xml`.

    **C.** Line 2 of `LFS.xml`.

    **D.** The second result of the last search.

    ??? success "Answer"
        **B.** A key is `file:kind:ID`, and a code's ID is its codelist and
        its value.

???+ question "Question 3 (O2): `sexe` finds the sex variable of the English-only `LFS.xml`, but `femme` does not find its code `Female`. Why?"
    **A.** `femme` is spelt wrong.

    **B.** The index learns a pair of words only from at least two items
    labelled in both languages: `Sex`/`Sexe` labels two, `Female`/`Femme`
    only one.

    **C.** Codes are never searched in French.

    **D.** `LFS.xml` must be indexed with `--lang fr`.

    ??? success "Answer"
        **B.** Nothing is translated by a model: the pairs come from your own
        bilingual labels. Index more bilingual files and the index learns
        more pairs.

???+ question "Question 4 (O2): A script must tell a search with results from one without. What does it check?"
    **A.** The exit code: 1 when nothing matches.

    **B.** With `--json`, whether the list is empty (`[]`).

    **C.** Whether `--limit 0` prints anything.

    **D.** Standard error.

    ??? success "Answer"
        **B.** No match is not an error: the exit code is 0 either way.

???+ question "Question 5 (O3): `--related LFS.xml:codelist:CL_SEX` prints `<- codelist of LFS.xml:variable:V_SEX`. What does that line tell you?"
    **A.** `CL_SEX` uses the variable `V_SEX`.

    **B.** The variable `V_SEX` uses the codelist `CL_SEX`.

    **C.** `V_SEX` is a codelist.

    **D.** `V_SEX` is in another file.

    ??? success "Answer"
        **B.** `<-` means the other item links to this one, and
        `codelist of` says how: `CL_SEX` is the codelist of the variable
        `V_SEX`.

???+ question "Question 6 (O4): You record one choice for `sex` and train. Why does a search for `employment` now give a different order?"
    **A.** Training removed some items from the index.

    **B.** Training sets how much each clue counts, and those weights apply
    to every query, not only to `sex`.

    **C.** `--train` indexed the files again.

    **D.** A recorded choice expires after one search.

    ??? success "Answer"
        **B.** Training does not store an answer per query: it changes the six
        weights that rank every search. Record many choices, over many
        queries, before you train. Training again on the same choices gives
        the same weights: each run starts from the defaults.

???+ question "Question 7 (O5): Which `Catalog` method shows which other words a query word also matches?"
    **A.** `search()`

    **B.** `neighbours()`

    **C.** `expand()`

    **D.** `train()`

    ??? success "Answer"
        **C.** `expand()` gives each query word with its close spellings and
        learned translations: `{'sexe': ['sex']}`.

---

## Check yourself

- [ ] I can index several DDI files with `--file`, keep the index with
  `--db`, and read a result's score, kind, name, label and key. (O1)
- [ ] I can search in English or French, with typos, and narrow the results
  with `--kind`, `--limit` and `--json`. (O2)
- [ ] I can show what an item links to with `--related`, and draw it with
  `--dot`. (O3)
- [ ] I can record a choice with `--chose`, train with `--train`, and say
  why one choice can change other searches. (O4)
- [ ] I can search, expand a query and follow links with `Catalog`. (O5)

---

!!! tip "Instructor notes"
    - **Start from a real question.** Ask the room which variable they look
      for most often, then search the course files for it in French. A
      French word finding an English-only label shows the point of the index
      at once.
    - **Common mistake:** learners leave out `--db` on the second command,
      or misspell the index file name. The first stops with
      `Nothing to search`, the second with `No index at`: point them back
      to the file the first command wrote.
    - **Common mistake:** learners copy a key with its brackets, or without
      the file name. `--related` then stops with `No item ... in the index`.
    - **Common mistake:** learners record a choice with `--chose` and expect
      the order to change at once. Nothing changes until `--train`.
    - **Common mistake:** learners compare the scores of two searches.
      Scores rank the results of one search, and change when files are
      added.
    - **Discussion:** who in your office would keep the shared index, and
      when would it be indexed again? Recorded choices and trained weights
      live in the index file, so everyone who uses it shares them.
    - **Extension activity:** fast finishers can index a DDI file of their
      own office's, with `--vectors`, and look for its concepts with
      `--kind concept`.
