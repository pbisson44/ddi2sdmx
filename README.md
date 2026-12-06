# ddi2sdmx

[![PyPI](https://img.shields.io/pypi/v/ddi2sdmx?logo=pypi&logoColor=white)](https://pypi.org/project/ddi2sdmx/)
[![Python](https://img.shields.io/pypi/pyversions/ddi2sdmx?logo=python&logoColor=white)](https://pypi.org/project/ddi2sdmx/)
[![Downloads](https://img.shields.io/pypi/dm/ddi2sdmx?logo=pypi&logoColor=white)](https://pypi.org/project/ddi2sdmx/)
[![Development status](https://img.shields.io/pypi/status/ddi2sdmx)](https://pypi.org/project/ddi2sdmx/)
[![Typed](https://img.shields.io/pypi/types/ddi2sdmx)](https://peps.python.org/pep-0561/)
[![Rust reader](https://img.shields.io/pypi/v/ddi2sdmx-core?label=ddi2sdmx-core&logo=rust&logoColor=white)](https://pypi.org/project/ddi2sdmx-core/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/pbisson44/ddi2sdmx/blob/main/LICENSE)

[![DDI](https://img.shields.io/badge/DDI-Lifecycle%203.1%20%7C%203.2%20%7C%203.3%20%C2%B7%20Codebook%202.5%20%7C%202.6-6a4c93)](https://ddialliance.org/)
[![SDMX](https://img.shields.io/badge/SDMX-ML%203.0%20%7C%202.1%20%C2%B7%20JSON%202.0-1f6feb)](https://sdmx.org/)
[![Provenance](https://img.shields.io/badge/provenance-W3C%20PROV--O-0b7285)](https://www.w3.org/TR/prov-o/)
[![UNECE](https://img.shields.io/badge/follows-UNECE%20HLG--MOS%20report-009edb)](https://pbisson44.github.io/ddi2sdmx/concepts/unece-report/)

[![CI](https://img.shields.io/github/actions/workflow/status/pbisson44/ddi2sdmx/ci.yml?branch=main&label=CI&logo=github)](https://github.com/pbisson44/ddi2sdmx/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/github/actions/workflow/status/pbisson44/ddi2sdmx/docs.yml?branch=main&label=docs%20EN%20%7C%20FR&logo=readthedocs&logoColor=white)](https://pbisson44.github.io/ddi2sdmx/)
[![Coverage](https://img.shields.io/badge/coverage-%E2%89%A598%25%20lines%2Bbranches%20%28CI%20gate%29-brightgreen.svg)](https://github.com/pbisson44/ddi2sdmx/blob/main/scripts/check.sh)

[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Type checking](https://img.shields.io/badge/type%20checking-mypy%20strict-1678be?logo=mypy&logoColor=white)](https://mypy-lang.org/)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/pbisson44)

[Documentation](https://pbisson44.github.io/ddi2sdmx/) |
[Documentation en français](https://pbisson44.github.io/ddi2sdmx/fr/) |
[Getting started](https://pbisson44.github.io/ddi2sdmx/curriculum/module-02-install/) |
[Training curriculum](https://pbisson44.github.io/ddi2sdmx/curriculum/) |
[PyPI](https://pypi.org/project/ddi2sdmx/) |
[Changelog](https://github.com/pbisson44/ddi2sdmx/blob/main/CHANGELOG.md)

*[Français plus bas](#documentation-en-français)*

---

## What it does

`ddi2sdmx` turns DDI-Lifecycle survey metadata into SDMX structures that a
registry or dissemination system can load.

- **Reads** DDI-L 3.1, 3.2 and 3.3, both Colectica-style `FragmentInstance` files
  and standard nested `DDIInstance` files, and DDI-Codebook 2.5 and 2.6,
  aggregate tables (`nCube`) included.
- **Writes** one structure message with the codelists, a concept scheme, a Data
  Structure Definition (DSD) and, if you ask, a Dataflow: SDMX-ML 3.0 by default,
  or SDMX-ML 2.1 or SDMX-JSON 2.0 with `--format`.
- **Reference metadata:** from a DDI-Codebook file or a DDI-L study,
  `--output-msd` and `--output-metadata` also write the study's documentation
  as an SDMX metadata structure and metadata report (SDMX-ML 3.0).
- **Bilingual:** labels in English, French or both, taken from the DDI-L file.
  A missing translation is never faked.
- **Checked:** `--validate` tests the output against the official schema of its
  format, and for duplicate IDs and broken references.
- **Reproducible:** the same input and settings give identical bytes.
- **Traceable:** optional PROV-O file (Turtle or JSON-LD) linking every SDMX code,
  concept and component to the DDI item, file and line it came from.

## Install

<!-- docs-test: skip installs a package -->

```bash
pip install ddi2sdmx
```

Python 3.11 or newer. For large files, add the Rust reader, which converts the
66 MB demo series about twice as fast with the same result:
`pip install 'ddi2sdmx[fast]'`.

## Try it now

```bash
ddi2sdmx demo
```

This writes `LFS_DSD.xml` (the SDMX structure) and `LFS_provenance.ttl` (its
provenance) to the current folder, from a small bundled Labour Force Survey file.

## Convert your own file in three steps

**1. Look inside the file.** `inspect` lists the survey waves and every variable,
with the role it would get:

<!-- docs-test: given my_survey.xml tests/data/household_survey.xml -->

```bash
ddi2sdmx inspect my_survey.xml
```

<!-- docs-test: output -->

```text
File      : my_survey.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 4

Waves (1) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-hs-2025                                   4  Household Survey 2025

Components (4, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sex of person
  attr      AGE                          Numeric      -      1  Age in years
  dim       REGION                       Code         4      1  Region of residence
  attr      INCOME                       Numeric      -      1  Total household income
```

**2. Choose the dimensions.** By default every coded variable becomes a
dimension; a survey can have hundreds, which does not make a usable DSD. Name the
ones that identify a row. Every other variable becomes an attribute.

**3. Convert and validate:**

```bash
ddi2sdmx convert --physical my_survey.xml \
    --dimension SEX --dimension REGION \
    --agency CA_STATCAN --lang en --lang fr \
    --output-sdmx my_survey_DSD.xml --validate
```

### Save your choices in a config file

For a conversion you will repeat, let `inspect` write a starter config:

```bash
ddi2sdmx inspect my_survey.xml --write-config my_survey.toml
```

Edit it, for example to:

```toml title="my_survey.toml"
physical = "my_survey.xml"     # paths are relative to this file
agency = "CA_STATCAN"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
time_dimension = true
dataflow = true
validate = true
output_sdmx = "my_survey_DSD.xml"
```

and convert from it:

```bash
ddi2sdmx convert --config my_survey.toml
```

Flags given on the command line override the file.

### One wave of a series

A series file holds several waves (PhysicalInstances), for example one per
quarter. `inspect` lists them; convert one by its ID or title:

<!-- docs-test: given lfs_series.xml demo/Ireland_LFS_Series.xml -->

```bash
ddi2sdmx convert --physical lfs_series.xml --physical-instance "Q3 2022 LFS"
```

Only that wave's variables are used, and its title names the DSD.

## Python

```python
from ddi2sdmx import convert

result = convert(
    "my_survey.xml",
    agency_id="CA_STATCAN",
    lang=["en", "fr"],
    dimensions=["SEX", "REGION"],
    time_dimension=True,
    dataflow=True,
    output_sdmx="my_survey_DSD.xml",
    validate=True,
)
print(result.stats)
```

From a config file: `convert(**ddi2sdmx.config.load_config("my_survey.toml"))`.
To look before converting: `ddi2sdmx.inspection.inspect_file("my_survey.xml")`.

## Command-line options

`ddi2sdmx convert`:

| Flag | Description |
| --- | --- |
| `--physical FILE` | The DDI-L file. Required unless `--config` sets it. |
| `--config FILE` | Read settings from a TOML file. Flags given here win. |
| `--questionnaire FILE` | Optional second file with question text. |
| `--agency ID` | Owner of the structures (e.g. `CA_STATCAN`). Default: the DDI-L agency. |
| `--dsd-id ID` | ID of the DSD. Default: the wave title or the file name. |
| `--dimension NAME` | Variable to use as a dimension. Repeat for several. |
| `--time-dimension` | Add a `TIME_PERIOD` time dimension. |
| `--physical-instance ID` | Use one wave of a series file (ID or title). |
| `--lang CODE` | Label language. Repeat for several (`--lang en --lang fr`). Default: `en`. |
| `--dataflow` | Also write a Dataflow for the DSD. |
| `--dataflow-id ID` | ID of the Dataflow. Default: `DF_` + DSD ID. |
| `--artefact-version V` | Version of every artefact. Default: `1.0.0`. |
| `--format F` | `sdmx-ml-3.0` (default), `sdmx-ml-2.1` or `sdmx-json-2.0`. |
| `--prepared TIME` | Header time (ISO 8601). Default: `SOURCE_DATE_EPOCH` if set, else now. Same input and time give identical bytes. |
| `--study-urn URN` | Persistent identifier of the study, stored as an annotation. |
| `--output-sdmx FILE` | Write the SDMX here. Default: standard output. |
| `--output-prov FILE` | Write PROV-O provenance here: Turtle, or JSON-LD for a `.jsonld` name. |
| `--validate` | Check the output; exit with an error if it is not valid. |

`ddi2sdmx inspect FILE` takes `--lang`, `--physical-instance`, `--json` and
`--write-config FILE`. `ddi2sdmx --version` prints the version.

### Publish to a registry

`ddi2sdmx plan --config FILE --registry URL --registry-type fmr|dotstat` shows
what would change in a Fusion Metadata Registry or a .Stat Suite and proposes
the next version by SDMX semantic versioning; `ddi2sdmx apply ... --yes`
publishes it. See [Publish to a registry](https://pbisson44.github.io/ddi2sdmx/guide/registries/).
Needs `pip install 'ddi2sdmx[registry]'`.

## What is supported

| Input | Supported |
| --- | --- |
| DDI-L 3.1, 3.2, 3.3 | Yes |
| `FragmentInstance` (Colectica) and `DDIInstance` layouts | Yes |
| DDI-Codebook 2.5, 2.6 | Yes; each `fileDscr` is a wave |
| DDI-Codebook aggregate tables (`nCube`) | Yes; `--ncube` makes the DSD of one table |
| Hierarchical codelists | Yes, written with `Parent` codes |
| Other DDI-Codebook versions, DDI-L 3.0 | No — named clearly in the error |

| Output | Validated against |
| --- | --- |
| SDMX-ML 3.0 (default) | the official SDMX-ML 3.0.0 XSD |
| SDMX-ML 2.1 | the official SDMX-ML 2.1 XSD |
| SDMX-JSON 2.0 | the official SDMX-JSON 2.0.0 JSON Schema |
| SDMX-ML 3.0 reference metadata (`--output-msd`, `--output-metadata`) | the official SDMX-ML 3.0.0 XSD, and the report against its metadata structure |

The schemas are bundled with the package, so validation needs no extra install
or network access. For a second opinion
from the `sdmx1` library: `pip install 'ddi2sdmx[validate]'`.

## Search your metadata

<!-- docs-test: given Health.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx search "sexe" --file LFS.xml --file Health.xml --db catalog.db
ddi2sdmx search "employmnet" --db catalog.db --kind variable   # typos are fine
ddi2sdmx search --db catalog.db --related "LFS.xml:variable:V_SEX" --dot
```

The catalog (`ddi2sdmx.search.engine.Catalog`) indexes the variables, codes,
concepts and questions of many files. It matches English and French with or
without accents, forgives typos, learns which words translate each other from
your bilingual labels, can rank with vectors (`--vectors`), links each variable
to its codelist, concept, question and waves, and learns from the results you
pick (`--chose KEY`, then `--train`). The older in-memory index stays available:

```python
from ddi2sdmx import MetadataIndex

idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
idx.search("employment status")          # free-text search
idx.concept_discovery("unemployment")    # theme-based search
idx.quarter_diff("Q1 2020", "Q4 2020")   # what changed between quarters
idx.codelist_reuse_ranking()             # most-used codelists first
```

## Background

`ddi2sdmx` follows the report *Towards practical interoperability of SDMX
and DDI for data integration* (UNECE, November 2026), written by a task team
of the High-Level Group for the Modernisation of Official Statistics
(HLG-MOS). It converts in the direction two of the report's use cases take,
from DDI to SDMX: data structures, and study documentation as reference
metadata. [The report, the task team's work, and what ddi2sdmx
follows](https://pbisson44.github.io/ddi2sdmx/concepts/unece-report/).

## More

- [Documentation](https://pbisson44.github.io/ddi2sdmx/): the guides in
  English and French, how DDI-L maps to SDMX step by step, and the API
  reference. The same pages are in
  [`docs/`](https://github.com/pbisson44/ddi2sdmx/tree/main/docs).
- Sister packages: [ddi-l](https://github.com/pbisson44/ddi-l) writes, edits,
  validates and lints DDI-L files, and
  [ddigraph](https://github.com/pbisson44/ddigraph) loads DDI into Neo4j, RDF,
  SQL tables, NetworkX or pandas. See [Use ddi2sdmx with ddi-l and
  ddigraph](https://pbisson44.github.io/ddi2sdmx/guide/sister-packages/).
- [Changelog](https://github.com/pbisson44/ddi2sdmx/blob/main/CHANGELOG.md)
- [Contributing](https://github.com/pbisson44/ddi2sdmx/blob/main/CONTRIBUTING.md)
  and [security policy](https://github.com/pbisson44/ddi2sdmx/blob/main/SECURITY.md)
- License: MIT

---

## Documentation en français

### Ce que fait ddi2sdmx

`ddi2sdmx` transforme les métadonnées d'enquête DDI-Lifecycle en structures
SDMX qu'un registre ou un système de diffusion peut charger.

- **Lit** DDI-L 3.1, 3.2 et 3.3, aussi bien les fichiers `FragmentInstance`
  (Colectica) que les fichiers `DDIInstance` imbriqués standards, et
  DDI-Codebook 2.5 et 2.6, tableaux agrégés (`nCube`) compris.
- **Écrit** un message de structure avec les listes de codes, un schéma de
  concepts, une définition de structure de données (DSD) et, sur demande, un
  Dataflow : SDMX-ML 3.0 par défaut, ou SDMX-ML 2.1 ou SDMX-JSON 2.0 avec
  `--format`.
- **Métadonnées de référence :** d'un fichier DDI-Codebook ou d'une étude
  DDI-L, `--output-msd` et `--output-metadata` écrivent aussi la documentation
  de l'étude en structure de métadonnées et en rapport de métadonnées SDMX
  (SDMX-ML 3.0).
- **Bilingue :** libellés en anglais, en français ou les deux, tirés du fichier
  DDI-L. Une traduction manquante n'est jamais inventée.
- **Vérifié :** `--validate` contrôle la sortie avec le schéma officiel de son
  format, et détecte les IDs en double et les références brisées.
- **Reproductible :** la même entrée avec les mêmes paramètres donne les mêmes
  octets.
- **Traçable :** fichier PROV-O optionnel (Turtle ou JSON-LD) qui relie chaque
  code, concept et composante SDMX à l'élément DDI, au fichier et à la ligne
  d'origine.

### Installation

<!-- docs-test: env LANG=fr_CA.UTF-8 -->
<!-- docs-test: skip installs a package -->

```bash
pip install ddi2sdmx
```

Python 3.11 ou plus récent. Pour les gros fichiers, ajoutez le lecteur Rust, qui
convertit la série de démonstration de 66 Mo environ deux fois plus vite, avec le
même résultat : `pip install 'ddi2sdmx[fast]'`.

### Essayez maintenant

```bash
ddi2sdmx demo
```

Cette commande écrit `LFS_DSD.xml` (la structure SDMX) et `LFS_provenance.ttl`
(sa provenance) dans le dossier courant, à partir d'un petit fichier d'enquête
sur la population active fourni avec le paquet.

### Convertir votre fichier en trois étapes

**1. Regardez dans le fichier.** `inspect` liste les vagues d'enquête et chaque
variable, avec le rôle qu'elle recevrait :

<!-- docs-test: given mon_enquete.xml tests/data/household_survey.xml -->

```bash
ddi2sdmx inspect mon_enquete.xml
```

<!-- docs-test: output -->

```text
File      : mon_enquete.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 4

Waves (1) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-hs-2025                                   4  Household Survey 2025

Components (4, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sex of person
  attr      AGE                          Numeric      -      1  Age in years
  dim       REGION                       Code         4      1  Region of residence
  attr      INCOME                       Numeric      -      1  Total household income
```

**2. Choisissez les dimensions.** Par défaut, chaque variable codée devient une
dimension ; une enquête peut en avoir des centaines, ce qui ne donne pas une DSD
utilisable. Nommez celles qui identifient une ligne. Toute autre variable devient
un attribut.

**3. Convertissez et validez :**

```bash
ddi2sdmx convert --physical mon_enquete.xml \
    --dimension SEX --dimension REGION \
    --agency CA_STATCAN --lang fr --lang en \
    --output-sdmx mon_enquete_DSD.xml --validate
```

#### Garder vos choix dans un fichier de configuration

Pour une conversion à refaire, laissez `inspect` écrire une configuration de
départ :

```bash
ddi2sdmx inspect mon_enquete.xml --write-config mon_enquete.toml
```

Modifiez-la, par exemple ainsi :

```toml title="mon_enquete.toml"
physical = "mon_enquete.xml"   # chemins relatifs à ce fichier
agency = "CA_STATCAN"
lang = ["fr", "en"]
dimensions = ["SEX", "REGION"]
time_dimension = true
dataflow = true
validate = true
output_sdmx = "mon_enquete_DSD.xml"
```

puis convertissez à partir d'elle :

```bash
ddi2sdmx convert --config mon_enquete.toml
```

Les clés sont les mêmes que les options (`physical`, `agency`, `lang`,
`dimensions`, `time_dimension`, `physical_instance`, `dataflow`, `validate`,
`output_sdmx`…). Les indicateurs de la ligne de commande l'emportent sur le
fichier.

#### Une vague d'une série

Un fichier de série contient plusieurs vagues (PhysicalInstances), par exemple une
par trimestre. `inspect` les liste ; convertissez-en une par son ID ou son titre :

<!-- docs-test: given epa_serie.xml demo/Ireland_LFS_Series.xml -->

```bash
ddi2sdmx convert --physical epa_serie.xml --physical-instance "Q3 2022 LFS"
```

Seules les variables de cette vague sont utilisées, et son titre nomme la DSD.

### Python

```python
from ddi2sdmx import convert

resultat = convert(
    "mon_enquete.xml",
    agency_id="CA_STATCAN",
    lang=["fr", "en"],
    dimensions=["SEX", "REGION"],
    time_dimension=True,
    dataflow=True,
    output_sdmx="mon_enquete_DSD.xml",
    validate=True,
)
print(resultat.stats)
```

À partir d'un fichier de configuration :
`convert(**ddi2sdmx.config.load_config("mon_enquete.toml"))`. Pour regarder
avant de convertir : `ddi2sdmx.inspection.inspect_file("mon_enquete.xml")`.

### Options de la ligne de commande

Les options de `ddi2sdmx convert` sont décrites dans le tableau anglais plus
haut ; `ddi2sdmx convert --help` les affiche en français si votre système est
en français. `ddi2sdmx inspect FICHIER` accepte `--lang`, `--physical-instance`,
`--json` et `--write-config FICHIER`.

`ddi2sdmx plan --config FICHIER --registry URL --registry-type fmr|dotstat`
montre ce qui changerait dans un Fusion Metadata Registry ou une .Stat Suite et
propose la version suivante selon le versionnage sémantique SDMX ;
`ddi2sdmx apply ... --yes` publie. Voir
[Publier dans un registre](https://pbisson44.github.io/ddi2sdmx/fr/guide/registries/).
Nécessite `pip install 'ddi2sdmx[registry]'`.

### Ce qui est pris en charge

| Entrée | Prise en charge |
| --- | --- |
| DDI-L 3.1, 3.2, 3.3 | Oui |
| Dispositions `FragmentInstance` (Colectica) et `DDIInstance` | Oui |
| DDI-Codebook 2.5, 2.6 | Oui ; chaque `fileDscr` est une vague |
| Tableaux agrégés DDI-Codebook (`nCube`) | Oui ; `--ncube` construit la DSD d'un tableau |
| Listes de codes hiérarchiques | Oui, avec des codes `Parent` |
| Autres versions de DDI-Codebook, DDI-L 3.0 | Non — nommés clairement dans l'erreur |

| Sortie | Validée avec |
| --- | --- |
| SDMX-ML 3.0 (défaut) | le XSD officiel SDMX-ML 3.0.0 |
| SDMX-ML 2.1 | le XSD officiel SDMX-ML 2.1 |
| SDMX-JSON 2.0 | le schéma JSON officiel SDMX-JSON 2.0.0 |
| Métadonnées de référence SDMX-ML 3.0 (`--output-msd`, `--output-metadata`) | le XSD officiel SDMX-ML 3.0.0, et le rapport avec sa structure de métadonnées |

Les schémas sont fournis avec le paquet : la validation n'a besoin ni
d'installation supplémentaire ni d'accès réseau. Pour un
second avis de la bibliothèque `sdmx1` : `pip install 'ddi2sdmx[validate]'`.

### Rechercher dans vos métadonnées

<!-- docs-test: given Sante.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx search "sexe" --file LFS.xml --file Sante.xml --db catalogue.db
ddi2sdmx search "employmnet" --db catalogue.db --kind variable   # les fautes de frappe passent
ddi2sdmx search --db catalogue.db --related "LFS.xml:variable:V_SEX" --dot
```

Le catalogue (`ddi2sdmx.search.engine.Catalog`) indexe les variables, codes,
concepts et questions de plusieurs fichiers. Il trouve l'anglais et le français,
avec ou sans accents, pardonne les fautes de frappe, apprend de vos libellés
bilingues quels mots se traduisent, peut classer avec des vecteurs
(`--vectors`), relie chaque variable à sa liste de codes, son concept, sa
question et ses vagues, et apprend des résultats que vous choisissez
(`--chose CLÉ`, puis `--train`). L'ancien index en mémoire reste disponible :

```python
from ddi2sdmx import MetadataIndex

idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
idx.search("employment status")          # recherche en texte libre
idx.concept_discovery("unemployment")    # recherche par thème
idx.quarter_diff("Q1 2020", "Q4 2020")   # ce qui a changé entre deux trimestres
idx.codelist_reuse_ranking()             # listes de codes les plus utilisées d'abord
```

### Contexte

`ddi2sdmx` suit le rapport *Towards practical interoperability of SDMX and
DDI for data integration* (CEE-ONU, novembre 2026), rédigé par une équipe du
Groupe de haut niveau sur la modernisation de la statistique officielle
(HLG-MOS). Il convertit dans le sens que prennent deux des cas d'usage du
rapport, de DDI vers SDMX : les structures de données, et la documentation
de l'étude en métadonnées de référence. [Le rapport, le travail de l'équipe,
et ce que suit
ddi2sdmx](https://pbisson44.github.io/ddi2sdmx/fr/concepts/unece-report/).

### Pour en savoir plus

- [Documentation](https://pbisson44.github.io/ddi2sdmx/fr/) : les guides en
  anglais et en français, la correspondance DDI-L vers SDMX étape par étape
  et la référence de l'API. Les mêmes pages sont dans
  [`docs/`](https://github.com/pbisson44/ddi2sdmx/tree/main/docs).
- Paquets frères : [ddi-l](https://github.com/pbisson44/ddi-l) écrit, modifie,
  valide et analyse les fichiers DDI-L, et
  [ddigraph](https://github.com/pbisson44/ddigraph) charge le DDI dans Neo4j,
  en RDF, dans des tables SQL, avec NetworkX ou pandas. Voir [Utiliser
  ddi2sdmx avec ddi-l et
  ddigraph](https://pbisson44.github.io/ddi2sdmx/fr/guide/sister-packages/).
- [Journal des modifications](https://github.com/pbisson44/ddi2sdmx/blob/main/CHANGELOG.md)
- [Contribuer](https://github.com/pbisson44/ddi2sdmx/blob/main/CONTRIBUTING.md)
  et [politique de sécurité](https://github.com/pbisson44/ddi2sdmx/blob/main/SECURITY.md)
- Licence : MIT
