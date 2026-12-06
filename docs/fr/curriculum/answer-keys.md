---
description: >-
  Toutes les solutions des exercices et les réponses des quiz du cours
  ddi2sdmx sur une page, pour les instructeurs.
---

# Corrigés

Toutes les solutions des exercices et les réponses des quiz du cours, sur
une page, pour les instructeurs. Les apprenants qui suivent un module
peuvent plutôt ouvrir la réponse sous chaque exercice et question.

Cette page est générée à partir des modules par `scripts/gen_answer_keys.py`
: elle leur correspond toujours.

<!-- docs-test: skip-page each answer runs on its module page -->

## [Module 1 : DDI et SDMX](module-01-ddi-and-sdmx.md)

### Exercices

#### Exercice 1 (O1)

- une **étude** : l'enquête sur les finances des ménages ;
- trois **variables** : HH_SIZE, TENURE et PROVINCE ;
- deux **listes de codes** : le mode d'occupation et la province ;
- trois **questions**, une par variable ;
- deux **vagues** (PhysicalInstances) : 2024 et 2025. Le fichier est une
  série.

#### Exercice 2 (O2, O3)

- Dimensions : Province, Mode d'occupation, Année (Année est la dimension
  temporelle, `TIME_PERIOD`).
- Attribut : Qualité.
- Mesure : Ménages (`OBS_VALUE`).

La colonne Province est décrite par une liste de codes (les provinces),
un concept dans le schéma de concepts (ce que veut dire « province ») et
une dimension dans la DSD qui pointe vers les deux.

#### Exercice 3 (O4)

- la variable : un concept `TENURE` et une dimension (ou un attribut) qui
  l'utilise ;
- le libellé : le nom du concept, « Mode d'occupation du logement » ;
- la question : la description du concept ;
- les codes : une liste de codes `CL_TENURE` avec les codes `1` et `2`,
  nommés Propriétaire et Locataire.

Les ménages interrogés (l'univers) et les instructions à l'intervieweur
n'ont pas de place dans la DSD. `ddi2sdmx` peut les consigner dans la
provenance.

### Quiz

#### Question 1 (O1) : Dans DDI-L, qu'est-ce qu'un PhysicalInstance ?

**B.** Un fichier de série contient un PhysicalInstance par vague, et
chacun liste ses propres variables.

#### Question 2 (O2) : Quel artefact SDMX dit quelles colonnes identifient un chiffre ?

**C.** La DSD liste les dimensions, les attributs et la mesure. Une
liste de codes donne les valeurs, le schéma de concepts les
significations, et un flux de données est un jeu de données qui suit
une DSD.

#### Question 3 (O3) : Dans un tableau de l'emploi par sexe et région, une colonne indique si chaque chiffre est provisoire. Qu'est-ce que cette colonne dans la DSD ?

**B.** Elle décrit un chiffre sans l'identifier : deux chiffres ne
peuvent pas différer seulement par leur statut.

#### Question 4 (O3) : Un tableau a les colonnes Sexe, Région, Année et Personnes. Laquelle est la mesure ?

**D.** La mesure contient le chiffre. Sexe et Région sont des
dimensions, et Année est la dimension temporelle.

#### Question 5 (O4) : Où `ddi2sdmx` met-il le texte de la question d'une variable ?

**B.** Le concept dit ce que signifie une colonne, et la question en
est la meilleure description.

#### Question 6 (O4) : Le fichier DDI-L dit à qui chaque question a été posée (l'univers). Que devient cette information ?

**C.** Une DSD décrit le tableau publié, pas l'enquête.
L'enregistrement de provenance relie chaque artefact SDMX aux objets
DDI dont il vient.

---

## [Module 2 : Installer ddi2sdmx](module-02-install.md)

### Exercices

#### Exercice 1 (O1, O2)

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

L'option est `--write-config FILE`.

#### Exercice 2 (O3)

`prov query` a besoin de `sparql`, et `prove` a besoin de `proofs` :

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[sparql,proofs]"
```

#### Exercice 3 (O4)

```console
$ ddi2sdmx demo --with-inputs
Wrote LFS.xml
Wrote Ireland_LabourSurvey.xml
Wrote Survey_series.xml
...
```

`Survey_series.xml` : c'est le seul fichier à deux vagues (2024 et 2025).
`LFS.xml` n'en a qu'une.

### Quiz

#### Question 1 (O1) : Quelles versions de Python peuvent exécuter `ddi2sdmx` ?

**C.** Python 3.11 ou plus récent, sous Linux, macOS et Windows.

#### Question 2 (O2) : Comment voir toutes les options de la commande `convert` ?

**B.** Chaque commande a son propre `--help`. La
[référence de la ligne de commande](../reference/cli.md) donne le même
texte.

#### Question 3 (O3) : Vous lancez `ddi2sdmx prov query` et il demande un extra. Quelle installation règle le problème ?

**B.** L'extra `sparql` installe Oxigraph, qu'utilisent `prov load`,
`prov query` et `prov trace`.

#### Question 4 (O3) : Que change l'extra `fast` dans le SDMX que vous obtenez ?

**A.** Il ajoute un lecteur écrit en Rust. Les tests vérifient que les
deux lecteurs donnent la même sortie, octet pour octet.

#### Question 5 (O4) : Vous lancez `ddi2sdmx demo` sans `--with-inputs`. Quels fichiers obtenez-vous ?

**B.** Seulement les sorties. `--with-inputs` ajoute les trois fichiers
d'entrée.

---

## [Module 3 : Regarder dans un fichier DDI](module-03-inspect.md)

### Exercices

#### Exercice 1 (O1, O2)

```console
$ ddi2sdmx inspect Survey_series.xml
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 3

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Survey 2024
  pi-2025                                      2  Survey 2025
...
  attr      INCOME                       Numeric      -      1  Total income
...
```

Deux vagues de deux variables chacune. Sans `--lang`, les libellés sont
dans la première langue trouvée, ici l'anglais. La variable `INCOME` serait
un attribut : elle est numérique, sans liste de codes, et seules les
variables codées sont des dimensions par défaut.

#### Exercice 2 (O2)

Cinq codes, d'après la colonne CODES. Son ID SDMX est `EDUCATION_LEVEL` :
le nom, en majuscules, avec un trait de soulignement à la place de
l'espace (`inspect --json` l'affiche sous `"id"`). Le sexe et la région
donnent 2 × 8 = 16 cellules.

#### Exercice 3 (O3)

```console
$ ddi2sdmx inspect Survey_series.xml --lang fr --json
{
...
      "label": "Enquête 2025",
...
}
```

« Enquête 2025 ».

#### Exercice 4 (O4)

```python
from ddi2sdmx.inspection import inspect_file

info = inspect_file("Survey_series.xml")
print([w.id for w in info.waves])
print([c.name for c in info.components if c.codelist_id])
```

Sortie attendue :

```text
['pi-2024', 'pi-2025']
['SEX', 'REGION']
```

### Quiz

#### Question 1 (O1) : Quelle commande affiche les vagues de `survey.xml` ?

**B.** `inspect` liste les vagues et les composantes, et n'écrit
rien.

#### Question 2 (O2) : La ligne d'une composante indique `attr  Age  Numeric  -  1  Age`. Pourquoi est-ce un attribut ?

**B.** Les variables non codées deviennent des attributs. Vous pouvez
quand même choisir n'importe quelle variable codée comme dimension,
ou la laisser comme attribut.

#### Question 3 (O2) : Que vous apprend une valeur MERGED de 2 ?

**B.** Le fichier contient deux fois la même variable, par exemple une
fois par vague. `ddi2sdmx` l'écrit une seule fois.

#### Question 4 (O3) : Vous lancez `inspect --lang fr` sur un fichier aux libellés français. Qu'est-ce qui change dans la colonne NAME ?

**B.** NAME est le nom de la variable, celui que prend `--dimension` ;
LABEL est dans la langue choisie.

#### Question 5 (O4) : Quelle ligne liste les IDs SDMX des dimensions candidates ?

**A.** `id` est l'ID SDMX, `name` le nom DDI-L, et `role` dit ce
qu'une conversion par défaut fait de la composante.

---

## [Module 4 : Votre première conversion](module-04-first-conversion.md)

### Exercices

#### Exercice 1 (O1, O2)

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_EMP.xml \
    --dimension EMPLOYMENT_STATUS --dimension SEX

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 0
```

Trois attributs : `AGE`, `REGION` et `EDUCATION_LEVEL`, c'est-à-dire
chaque variable qui n'est pas une dimension.

#### Exercice 2 (O3, O4)

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_EMP.xml \
    --dimension EMPLOYMENT_STATUS --dimension SEX \
    --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

`Questions linked: 3` montre que le texte des questions a été trouvé pour
trois variables, et `SDMX validation passed.` montre que le fichier a été
vérifié. L'agence n'apparaît pas dans le résumé : elle est dans le
fichier, sous la forme `agencyID="IE_CSO"` sur chaque artefact.

#### Exercice 3 (O5)

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",
    agency_id="IE_CSO",
    dimensions=["EMPLOYMENT_STATUS", "SEX"],
    output_sdmx="LFS_EMP.xml",
    validate=True,
)
print(result.stats.n_dimensions, result.stats.n_questions_linked)
```

Sortie attendue :

```text
2 3
```

### Quiz

#### Question 1 (O1) : Vous lancez `ddi2sdmx convert --physical LFS.xml` sans `--output-sdmx`. Où va le SDMX ?

**B.** Sans `--output-sdmx`, le XML va dans la sortie standard : vous
pouvez donc le canaliser. Le résumé va dans l'erreur standard et ne
s'y mêle pas.

#### Question 2 (O2) : `LFS.xml` a cinq variables. Vous le convertissez avec `--dimension SEX` seulement. Combien d'attributs la DSD a-t-elle ?

**D.** Chaque variable qui n'est pas une dimension devient un
attribut : 5 − 1 = 4.

#### Question 3 (O2) : Vous tapez `--dimension Sex` au lieu de `--dimension SEX`. Que se passe-t-il ?

**B.** Les noms sont comparés sans tenir compte de la casse ni des
espaces. Seul un nom qui ne correspond à aucune variable arrête la
conversion.

#### Question 4 (O3) : Le résumé indique `Questions linked: 0`. Qu'avez-vous oublié ?

**C.** Le texte des questions est dans un fichier à part, donné avec
`--questionnaire`.

#### Question 5 (O4) : Laquelle de ces vérifications `--validate` ne fait-il pas ?

**C.** La validation vérifie que le fichier est du SDMX correct. Savoir
si la clé convient à vos données, c'est à vous de le décider ;
[Règles de correspondance](../guide/mapping-rules.md) montre comment la
vérifier avec un fichier de données.

#### Question 6 (O5) : Comment un script Python apprend-il qu'une conversion a échoué ?

**B.** En Python, un échec lève `Ddi2SdmxError` ; la ligne de commande
le transforme en message et en code de sortie.

---

## [Module 5 : Langues, formats et fichiers de configuration](module-05-languages-formats-config.md)

### Exercices

#### Exercice 1 (O1, O2)

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --lang en --lang fr --agency EXAMPLE \
    --format sdmx-ml-2.1 --output-sdmx series_21.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
```

Une dimension, `SEX`, et un attribut, `INCOME` : la vague 2024 n'a pas de
région. `Codelists` compte les listes de codes écrites : seulement
`CL_SEX`, puisque la vague 2024 n'a pas de région.

#### Exercice 2 (O1)

Le français est la langue principale : il vient en premier. Mais `LFS.xml`
n'a pas de français, donc chaque nom de code est écrit en anglais
seulement. `ddi2sdmx` ne traduit pas.

#### Exercice 3 (O3, O4)

```console
$ ddi2sdmx inspect Survey_series.xml --write-config series_2024.toml
Starter config written to series_2024.toml
...
```

```toml title="series_2024.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2024"
dimensions = ["SEX"]
validate = true
output_sdmx = "series_2024_DSD.xml"
```

```console
$ ddi2sdmx convert --config series_2024.toml
SDMX validation passed.
...
Dimensions     : 1
Attributes     : 1
...
$ ddi2sdmx convert --config series_2024.toml \
    --format sdmx-json-2.0 --output-sdmx series_2024.json
SDMX validation passed.
...
```

#### Exercice 4 (O4)

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("series_2024.toml")
settings["output_sdmx"] = "from_python.xml"
result = convert(**settings)
print(result.stats.n_dimensions, result.stats.n_attributes)
```

Sortie attendue :

```text
1 1
```

### Quiz

#### Question 1 (O1) : Vous donnez `--lang fr --lang en`. Quelle est la langue principale ?

**B.** Le premier `--lang` donne la langue principale.

#### Question 2 (O1) : Un code a un nom anglais, mais pas de nom français. Vous demandez `--lang en --lang fr`. Qu'est-ce qui est écrit ?

**A.** `ddi2sdmx` n'invente jamais de traduction. Ajoutez le libellé
français au fichier DDI.

#### Question 3 (O2) : Votre registre ne lit que SDMX 2.1. Quelle option choisir ?

**B.** `--validate` vérifie alors la sortie avec le schéma
SDMX-ML 2.1.

#### Question 4 (O3) : Que met `inspect --write-config` en commentaires dans le fichier ?

**B.** Vous choisissez en décommentant : une vague, et les dimensions.

#### Question 5 (O4) : `series.toml` demande l'anglais et le français. Vous lancez `convert --config series.toml --lang en`. Quelles langues sont écrites ?

**B.** Une option donnée en ligne de commande l'emporte sur le fichier.

#### Question 6 (O4) : Un fichier de configuration dans `configs/` lit son fichier DDI à `../data/survey.xml`. De quel dossier devez-vous le lancer ?

**C.** Les chemins d'un fichier de configuration sont relatifs au
fichier lui-même.

---

## [Module 6 : Vagues d'enquête et séries](module-06-waves.md)

### Exercices

#### Exercice 1 (O1)

```console
$ ddi2sdmx inspect Survey_series.xml --physical-instance pi-2024
...
Variables : 2
...
  dim       SEX                          Code         2      1  Sex of person
  attr      INCOME                       Numeric      -      1  Total income
$ ddi2sdmx inspect Survey_series.xml --physical-instance pi-2025
...
Variables : 2
...
  dim       SEX                          Code         2      1  Sex of person
  dim       REGION                       Code         2      1  Region
```

2024 a `SEX` et `INCOME` ; 2025 a `SEX` et `REGION`. Un simple `inspect`
liste les IDs des vagues à utiliser, mais son tableau des composantes mêle
les deux vagues.

#### Exercice 2 (O2)

```console
$ ddi2sdmx convert --physical Survey_series.xml \
    --physical-instance "Enquête 2024" --lang en --lang fr \
    --agency EXAMPLE --output-sdmx svy_2024.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
```

L'ID de la DSD est `SURVEY_2024`. Elle a deux noms, un par langue : les
libellés de la vague.

<!-- docs-test: excerpt svy_2024.xml -->

```xml
<str:DataStructure id="SURVEY_2024" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Survey 2024</com:Name>
  <com:Name xml:lang="fr">Enquête 2024</com:Name>
  ...
</str:DataStructure>
```

```python
from ddi2sdmx import convert

by_id = convert(
    "Survey_series.xml",
    physical_instance="pi-2024",
    lang=["en", "fr"],
    agency_id="EXAMPLE",
    validate=True,
)
with open("svy_2024.xml", "rb") as file:
    print(file.read() == by_id.sdmx_bytes)
print(by_id.structure.dsd_id)
```

Sortie attendue :

```text
True
SURVEY_2024
```

`True` suppose une heure d'en-tête fixée, comme dans le dossier du cours ;
sinon, les deux fichiers diffèrent par leur heure `Prepared` (module 10).

#### Exercice 3 (O3)

```console
$ ddi2sdmx convert --physical Survey_series.xml --agency EXAMPLE \
    --output-sdmx survey.xml --validate
Warning: Survey_series.xml has 2 waves (PhysicalInstances); all their variables go into one DSD. ...
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 3
...
```

La ligne `Warning:` le dit : la DSD `SURVEY_SERIES` mêle les deux vagues,
avec `REGION` comme dimension et `INCOME` comme attribut. Les données
d'aucune des deux années n'y correspondent. La validation réussit parce que
le fichier est du SDMX correct ; elle ne sait pas à quoi ressemblent vos
données. La correction : une conversion par vague, avec
`--physical-instance pi-2024` et `--physical-instance pi-2025`.

#### Exercice 4 (O4)

```toml title="svy_2025.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
dataflow = true
dataflow_id = "DF_SVY_2025"
validate = true
output_sdmx = "svy_2025.xml"
```

```console
$ ddi2sdmx convert --config svy_2025.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Le résumé ne montre pas le flux de données ; le fichier, oui :

```python
with open("svy_2025.xml", encoding="utf-8") as file:
    print('<str:Dataflow id="DF_SVY_2025"' in file.read())
```

Sortie attendue :

```text
True
```

Gardez `dataflow = true` à côté de `dataflow_id` : le fichier fonctionne
alors de la même façon en Python, avec
`convert(**load_config("svy_2025.toml"))`.

#### Exercice 5 (O5)

```python
from ddi2sdmx import convert
from ddi2sdmx.inspection import inspect_file

for wave in inspect_file("Survey_series.xml").waves:
    year = wave.id[-4:]
    result = convert(
        "Survey_series.xml",
        physical_instance=wave.id,
        lang=["en", "fr"],
        agency_id="EXAMPLE",
        dataflow=True,
        dataflow_id=f"DF_SVY_{year}",
        output_sdmx=f"svy_{year}.xml",
        validate=True,
    )
    print(result.structure.dsd_id, result.structure.dataflow_id)
```

Sortie attendue :

```text
SURVEY_2024 DF_SVY_2024
SURVEY_2025 DF_SVY_2025
```

Quand une vague 2026 est ajoutée au fichier, avec un ID qui se termine par
son année, la même boucle la convertit aussi, sans aucun changement.

### Quiz

#### Question 1 (O1) : Qu'est-ce qui fait de `Survey_series.xml` un fichier de série ?

**B.** Un fichier de série a un PhysicalInstance par vague, par année
ou par trimestre, côte à côte ou dans un Group DDI-L. `inspect` les
liste dans son tableau des vagues.

#### Question 2 (O1) : `inspect Survey_series.xml` affiche `Variables : 3`, mais avec `--physical-instance pi-2024` il affiche `Variables : 2`. Pourquoi ?

**B.** Le fichier a trois variables ; chaque vague en utilise deux.

#### Question 3 (O2) : Vous convertissez la vague `pi-2025`, dont le libellé est Survey 2025, sans `--dsd-id`. Quel est l'ID de la DSD ?

**C.** Avec une vague, la DSD prend le libellé de la vague comme nom
et, transformé en ID SDMX, comme ID. `SURVEY_SERIES`, tiré du nom du
fichier, est l'ID sans vague.

#### Question 4 (O2) : Laquelle de ces options ne choisit pas la vague 2025 ?

**C.** L'ID doit correspondre exactement, casse comprise. Un libellé
correspond dans n'importe quelle langue du fichier, sans tenir compte
de la casse.

#### Question 5 (O2) : Vous convertissez la vague 2024 avec `--dimension SEX --dimension REGION`. Que se passe-t-il ?

**B.** Seules les variables de la vague sont utilisées, donc `REGION`
est inconnue : `Unknown dimension variable(s): REGION.` C'est pourquoi
chaque vague a besoin de ses propres paramètres.

#### Question 6 (O3) : Vous convertissez `Survey_series.xml` sans `--physical-instance`. Que se passe-t-il ?

**D.** C'est un avertissement, pas une erreur : un script continue
donc. La DSD ne convient aux données d'aucune des deux vagues.

#### Question 7 (O4) : En ligne de commande, vous donnez `--dataflow-id DF_SVY_2025` sans `--dataflow`. Que contient la sortie ?

**B.** En ligne de commande, `--dataflow-id` écrit le flux de données
même sans `--dataflow`. En Python, passez aussi `dataflow=True`.

#### Question 8 (O4) : La vague 2026 arrive. Vous gardez un fichier de configuration par vague. Que faites-vous ?

**B.** Le fichier 2025 reste tel quel : la structure 2025 peut donc
être reconstruite de la même façon, et les choix de 2026 sont
consignés eux aussi.

#### Question 9 (O5) : En Python, où trouvez-vous les IDs des vagues à parcourir dans la boucle ?

**A.** `inspect_file()` lit le fichier et liste chaque vague. Donnez
chaque `wave.id` à `convert(physical_instance=...)`.

---

## [Module 7 : Réutiliser des listes de codes et des concepts existants](module-07-reuse.md)

### Exercices

#### Exercice 1 (O1, O2)

```toml title="series_2024.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2024"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_2024_DSD.xml"
```

```console
$ ddi2sdmx suggest --config series_2024.toml
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)

# Paste into the config, keeping the ones you agree with:
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
$ ddi2sdmx suggest --config series_2024.toml --reuse-from LFS_DSD.xml
1.00  codelist  CL_SEX -> IE_CSO:CL_SEX(1.0.0)  (all 2 codes are in it, exactly; 2 of 2 names agree)
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)
1.00  concept   SEX -> IE_CSO:CS_LFS(1.0.0).SEX  (same ID)
...
```

Les références intégrées sont l'ensemble commun SDMX. `CL_DECIMALS` a les
codes `1` et `2`, mais nommés One et Two : aucun nom ne concorde, elle
n'est donc pas proposée. La liste de codes de LFS a les mêmes codes avec
les mêmes noms : elle est donc proposée dès que `LFS_DSD.xml` fait partie
des références. `INCOME` n'obtient aucune proposition : la variable n'a
pas de liste de codes, et aucun concept de référence n'a son ID ni son
nom.

#### Exercice 2 (O3, O4)

```console
$ ddi2sdmx convert --config series_2024.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)" \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 0
Dimensions     : 1
Attributes     : 1
Questions linked: 0
```

Listez ensuite ce que contient le fichier, avec `show()` de la section 4 :

```python
show("series_2024_DSD.xml")
```

Sortie attendue :

```text
Codelists: []
SEX: concept EXAMPLE:CS_SURVEY_2024(1.0.0).SEX, codelist IE_CSO:CL_SEX(1.0.0)
INCOME: concept EXAMPLE:CS_SURVEY_2024(1.0.0).INCOME
OBS_VALUE: concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE
```

Aucune. La vague 2024 a une seule variable codée, `SEX`, et sa liste de
codes est maintenant une référence. Le résumé le dit aussi :
`Codelists: 0` compte les listes de codes écrites.

#### Exercice 3 (O4)

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_REGION=IE_CSO:CL_REGION(1.0.0)"
Cannot reuse codelist IE_CSO:CL_REGION(1.0.0) for CL_REGION: it lacks codes N, S that CL_REGION uses.
```

La conversion s'arrête avec le code de sortie 1 et n'écrit rien de
nouveau. Les régions irlandaises vont de `01` à `08` ; la série utilise
`N` et `S`. `suggest` avec `--reuse-from LFS_DSD.xml` n'a jamais proposé
`CL_REGION` : c'était l'avertissement. Une liste de codes des régions
partagée doit contenir chaque région de chaque enquête qui l'utilise.

#### Exercice 4 (O5)

```toml title="series_2024.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2024"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_2024_DSD.xml"
reuse_from = ["LFS_DSD.xml"]
reuse_codelists = { CL_SEX = "IE_CSO:CL_SEX(1.0.0)" }
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

```console
$ ddi2sdmx convert --config series_2024.toml
SDMX validation passed.
...
Dimensions     : 1
Attributes     : 1
...
```

La sortie est la même qu'à l'exercice 2, et la prochaine personne qui
lance le fichier l'obtient aussi.

### Quiz

#### Question 1 (O1) : Pourquoi faire référence à `SDMX:CL_FREQ(1.0)` au lieu d'écrire votre propre liste de codes des fréquences ?

**B.** La réutilisation est une question de sens : une seule liste de
codes partagée, et non dix copies qu'il faut comparer à la main. Une
liste de codes locale reste du SDMX valide.

#### Question 2 (O1) : Lequel de ces éléments n'est pas intégré à `ddi2sdmx` ?

**D.** Aucune liste de codes pour le sexe n'est intégrée. L'ensemble
intégré comprend `CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`,
`CL_OBS_STATUS`, `CL_UNIT_MULT` et les concepts transversaux. Toute
autre liste de codes vient d'un fichier donné avec `--reuse-from`.

#### Question 3 (O2) : `suggest` affiche `0.50 codelist CL_STATUS -> ...` avec la justification `all 4 codes are in it, exactly; 0 of 4 names agree`. Qu'est-ce que cela veut dire ?

**B.** Les IDs des codes sont les mêmes, mais aucun nom ne concorde.
Des IDs de codes identiques comptent pour la moitié du score, les noms
qui concordent pour le reste. `1` peut vouloir dire « homme » dans une
liste et « en emploi » dans une autre.

#### Question 4 (O3) : Vous convertissez en donnant `CL_SEX=IE_CSO:CL_SEX(1.0.0)` à `--reuse`. Que contient la sortie ?

**C.** La liste de codes réutilisée est omise du message, et la
référence de la composante à sa liste de codes pointe vers la cible.

#### Question 5 (O3) : Vous tapez `--reuse-concept OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE` dans bash sans guillemets. Que se passe-t-il ?

**B.** Bash s'arrête avec une erreur de syntaxe : les parenthèses ont
un sens pour le shell, et `ddi2sdmx` ne s'exécute donc jamais. Mettez
tout le `LOCAL=REF` entre guillemets doubles.

#### Question 6 (O4) : Avec `CL_SEX=IE_CSO:CL_SEX(1.0.0)` donné à `--reuse`, la conversion s'arrête sur `is not in the references`. Que manque-t-il ?

**B.** `--reuse-from` avec le fichier qui la définit. Seul l'ensemble
commun SDMX est intégré ; toute autre liste de codes doit venir d'un
fichier SDMX-ML, comme la sortie de la conversion de LFS.

#### Question 7 (O4) : Pourquoi `ddi2sdmx` refuse-t-il de réutiliser une liste de codes à laquelle manque un code qu'utilise la variable ?

**A.** Des données avec ce code ne pourraient pas être vérifiées avec
la liste de codes. Une liste de codes réutilisée doit contenir chaque
code qu'utilise la variable, sinon la structure ne conviendrait pas
aux données mêmes de l'enquête.

#### Question 8 (O5) : `series.toml` définit `reuse_concepts` pour `OBS_VALUE`. Vous le lancez avec `--reuse-concept` pour `SEX` en ligne de commande. Quels concepts sont réutilisés ?

**B.** Comme pour `--dimension`, une option donnée en ligne de
commande remplace le réglage du fichier. Mettez toutes les
réutilisations en ligne de commande, ou aucune.

---

## [Module 8 : Règles de correspondance, clé tirée des données et preuves](module-08-mapping-rules.md)

### Exercices

#### Exercice 1 (O1, O2)

La règle précise doit venir en premier : une variable prend la première
règle qu'elle remplit.

```toml title="office.toml"
# La scolarité est publiée à part, jamais dans la clé.
[[rule]]
when = { name = "education*" }
role = "attribute"

# Toute autre variable codée identifie une ligne.
[[rule]]
when = { coded = true }
role = "dimension"
```

```console
$ ddi2sdmx mapping office.toml --physical LFS.xml
Employment Status    dimension  rule 2
Sex                  dimension  rule 2
Age                  attribute  no rule
Region               dimension  rule 2
Education Level      attribute  rule 1
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --mapping office.toml --output-sdmx LFS_office.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 0
```

Trois dimensions : `Employment Status`, `Sex` et `Region`. Aucune règle ne
correspond à `Age` : il devient donc un attribut.

#### Exercice 2 (O2)

```toml title="swapped.toml"
[[rule]]
when = { coded = true }
role = "dimension"

[[rule]]
when = { name = "education*" }
role = "attribute"
```

```console
$ ddi2sdmx mapping swapped.toml --physical LFS.xml
Employment Status    dimension  rule 1
Sex                  dimension  rule 1
Age                  attribute  no rule
Region               dimension  rule 1
Education Level      dimension  rule 1
Rules that match no variable: 2
```

`Education Level` est maintenant une dimension : elle est codée, donc la
règle 1 la prend avant que la règle 2 soit essayée.
`Rules that match no variable: 2` montre que la règle 2 ne décide jamais
rien. Une règle précédente la cache.

#### Exercice 3 (O3)

Les cibles sont dans `series_2024.xml` : donnez-le donc avec
`--reuse-from` :

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --mapping rules.toml --reuse-from series_2024.xml \
    --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 3
Dimensions     : 2
Attributes     : 3
Questions linked: 0
```

```python
import xml.etree.ElementTree as ET

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"
root = ET.parse("LFS_DSD.xml").getroot()
print([cl.get("id") for cl in root.iter(f"{STR}Codelist")])
```

Sortie attendue :

```text
['CL_EMPLOYMENT_STATUS', 'CL_REGION', 'CL_EDUCATION_LEVEL']
```

`CL_SEX` n'est pas écrite : la dimension `SEX` fait référence à
`EXAMPLE:CL_SEX(1.0.0)`, dont les codes 1 et 2 sont ceux qu'utilise
l'enquête. Les attributs gardent leurs propres listes de codes. Pas
d'avertissement cette fois : chacune des trois règles correspond à une
variable de `LFS.xml`.

#### Exercice 4 (O4)

`Sex` et `Region` n'identifient plus une ligne : `1,01` apparaît deux fois,
une fois pour les personnes en emploi et une fois pour les chômeurs. Les
trois colonnes codées sont nécessaires, données dans l'ordre du fichier
DDI.

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_2020_status.csv --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 0
Key from data  : Employment Status, Sex, Region
```

#### Exercice 5 (O5)

```console
$ ddi2sdmx prove
...
codelist-ids     NCNameIDType         proved
...
```

`codelist-ids` prouve que chaque ID de liste de codes de la forme
qu'écrit `ddi2sdmx`, `CL_` suivi de majuscules, de chiffres, de `_` ou de
`-`, est un `NCNameIDType` valide, pour tous les IDs possibles.

```python
from ddi2sdmx.proofs import Theorem, prove

for both_ways in (False, True):
    result = prove(
        Theorem(
            "upload-ids",
            r"[A-Z][A-Z0-9_]*",
            "NCNameIDType",
            "colleague's script",
            both_ways=both_ways,
        )
    )
    print(result.proved, result.direction, result.counterexample)
```

Sortie attendue :

```text
True None None
False too strict ...
```

Dans un sens, c'est prouvé : chaque ID que le script accepte est valide.
Dans les deux sens, la preuve échoue avec `too strict` : Z3 trouve un ID
valide que le script refuse, comme `a`, parce que SDMX permet les
minuscules. Le script ne laisse jamais passer un ID non valide, mais il
peut refuser un ID valide venant d'une autre agence.

### Quiz

#### Question 1 (O1) : Une variable remplit les conditions de la règle 2 et de la règle 4. Quelle règle décide de ce qu'elle devient ?

**B.** Les règles sont essayées à partir du haut, et une variable
prend la première qu'elle remplit. Mettez les règles précises avant
les règles générales.

#### Question 2 (O1) : Votre fichier de règles fait de `SEX` une dimension. Aucune règle ne correspond à `Education Level`. Que devient cette variable ?

**B.** Dès que le fichier fait d'une variable une dimension, chaque
variable à laquelle aucune règle ne correspond devient un attribut.

#### Question 3 (O2) : `ddi2sdmx mapping` se termine par `Rules that match no variable: 2`. Qu'est-ce que cela veut dire ?

**C.** C'est une remarque dans l'erreur standard, et la commande
réussit. La règle peut viser une autre enquête, être cachée par une
règle précédente, ou avoir une faute de frappe dans son motif :
essayez-la sur les autres fichiers auxquels elle est destinée.

#### Question 4 (O3) : Une règle correspond à chaque variable numérique et a une clé `codelist`. Que se passe-t-il quand vous convertissez `LFS.xml` ?

**C.** Seule une variable codée peut faire référence à une liste de
codes. Le message nomme la règle par sa place dans le fichier, par
exemple : `Rule 2 reuses codelist ... for Age, which has no
codelist.`

#### Question 5 (O3) : Une règle réutilise `EXAMPLE:CL_SEX(1.0.0)`, et vous convertissez sans `--reuse-from series_2024.xml`. Que se passe-t-il ?

**A.** La cible doit être dans l'ensemble commun SDMX intégré ou dans
un fichier donné avec `--reuse-from`. `ddi2sdmx` ne remplace jamais un
artefact par un autre qu'il ne peut pas vérifier.

#### Question 6 (O4) : Dans un fichier de données, `Age` diffère sur chaque ligne, tout comme `Sex` et `Region` pris ensemble. Quelles dimensions `--key-from` choisit-il ?

**B.** `Age` seul est une clé, mais il n'a pas de liste de codes.
`--key-from` prend la plus petite clé faite de variables codées.

#### Question 7 (O4) : Vous donnez `--dimension SEX` et `--key-from lfs_2020.csv`. Quelles sont les dimensions ?

**B.** `--key-from` n'est utilisé que si vous ne donnez aucune
dimension, ni avec `--dimension` ni par une règle. Un avertissement dit
qu'il n'est pas utilisé, et le résumé n'a pas de ligne `Key from data`.

#### Question 8 (O5) : Que montre `ddi2sdmx prove` que `--validate` ne montre pas ?

**B.** `--validate` vérifie le fichier que vous avez. Une preuve
couvre toutes les chaînes, y compris celles qu'aucun test n'a
essayées.

#### Question 9 (O5) : Une preuve affiche `FAILS (too strict: 'a')`. Qu'est-ce qui ne va pas dans la vérification ?

**B.** `too strict` veut dire qu'une valeur valide est refusée ;
`too loose`, qu'une valeur non valide est acceptée. Les deux sont des
échecs, et `prove` se termine avec le code 1.

---

## [Module 9 : Provenance : d'où vient chaque partie](module-09-provenance.md)

### Exercices

#### Exercice 1 (O1, O2)

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
    --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.ttl --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Dans `LFS_EMP_prov.ttl`, la dimension pointe vers sa variable DDI, et
l'entité de la variable donne sa place dans `LFS.xml` :

<!-- docs-test: excerpt LFS_EMP_prov.ttl -->

```turtle
<urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).EMPLOYMENT_STATUS> a prov:Entity ;
    prov:wasDerivedFrom <urn:ddi:ie.cso:V_EMPSTAT:1.0.0> ;
    prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
    ddi2sdmx:sdmxType "Dimension" .

<urn:ddi:ie.cso:V_EMPSTAT:1.0.0> a prov:Entity ;
    ddi2sdmx:byteEnd 3186 ;
    ddi2sdmx:byteStart 2525 ;
    ddi2sdmx:ddiId "V_EMPSTAT" ;
    ddi2sdmx:ddiType "Variable" ;
    ddi2sdmx:inFile ddi2sdmx:source_LFS ;
    ddi2sdmx:line 38 .
```

La variable est `urn:ddi:ie.cso:V_EMPSTAT:1.0.0`, à la ligne 38 de
`LFS.xml`, octets 2525 à 3186. La DSD s'appelle toujours `LFS` : son ID
vient du nom du fichier d'entrée, et non de celui de la sortie.

#### Exercice 2 (O1, O3)

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
    --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.jsonld
...
```

```python
from rdflib import Graph
from rdflib.compare import isomorphic

turtle = Graph().parse("LFS_EMP_prov.ttl")
jsonld = Graph().parse("LFS_EMP_prov.jsonld")
print(len(turtle) == len(jsonld), isomorphic(turtle, jsonld))
```

Sortie attendue :

```text
True True
```

Les deux fichiers sont deux écritures des mêmes énoncés : le nom en
`.jsonld` est la seule différence.

#### Exercice 3 (O2, O3)

```python
import hashlib

from rdflib import Graph, Literal, Namespace

PROV = Namespace("http://www.w3.org/ns/prov#")
DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

graph = Graph().parse("LFS_EMP_prov.ttl")
source = graph.value(predicate=PROV.value, object=Literal("LFS.xml"))
with open("LFS.xml", "rb") as file:
    archived = hashlib.sha256(file.read()).hexdigest()
print(archived == str(graph.value(source, DDI2SDMX.sha256)))

for code in sorted(graph.subjects(DDI2SDMX.sdmxType, Literal("Code"))):
    if "CL_SEX(1.0.0)." in code:
        ddi = graph.value(code, PROV.wasDerivedFrom)
        print(code.split(".")[-1], graph.value(ddi, DDI2SDMX.ddiId),
              "line", graph.value(ddi, DDI2SDMX.line))
```

Sortie attendue :

```text
True
1 CL_SEX/1 line 156
2 CL_SEX/2 line 157
```

Le SHA-256 correspond : c'est donc le même fichier, à l'octet près. Les
codes `1` et `2` sont aux lignes 156 et 157.

#### Exercice 4 (O4)

```console
$ ddi2sdmx prov load --db prov_db LFS_EMP_prov.ttl
file:///LFS_EMP_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)"
CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_EMP_prov.ttl
CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N"
Code cl-region/N  Survey_series.xml:37 bytes 4755-5020  in file:///series_2025_prov.ttl
```

Deux conversions de `LFS.xml` sont dans le magasin, et les deux ont écrit
`CL_SEX`. Seule la vague 2025 de `Survey_series.xml` a une région : seule
sa conversion a donc écrit `CL_REGION`. Les codes de `Survey_series.xml`
ont un ID propre : ils ont donc une plage d'octets.

#### Exercice 5 (O5)

```console
$ ddi2sdmx prov query --db prov_db \
    "SELECT ?graph ?sdmx WHERE { \
       GRAPH ?graph { ?sdmx prov:wasDerivedFrom/ddi2sdmx:ddiId ?id } \
       FILTER(STRSTARTS(?id, 'cl-region')) \
     } ORDER BY ?graph ?sdmx"
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).S
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_REGION(1.0.0)
```

Trois éléments, tous dans la conversion de 2025 : la liste de codes et ses
deux codes. La diffusion de 2024 n'a pas de région et ne change pas.

### Quiz

#### Question 1 (O1) : Un utilisateur demande de quelle liste de codes DDI vient la `CL_EDUCATION_LEVEL` publiée. Où se trouve la réponse ?

**B.** La DSD n'a que des IDs SDMX. Le fichier de provenance relie
`CL_EDUCATION_LEVEL` à la liste de codes DDI `CL_EDLEVEL`, avec sa
ligne et ses octets dans `LFS.xml`.

#### Question 2 (O1) : Vous lancez `convert` avec `--output-prov LFS_prov.jsonld`. Qu'est-ce qui est écrit ?

**C.** Un nom qui se termine par `.jsonld` donne du JSON-LD ; un nom
qui se termine par `.ttl` donne du Turtle. `--format` choisit le format
de la sortie SDMX, et non celui de la provenance.

#### Question 3 (O2) : Dans le graphe de provenance, à quoi `prov:wasDerivedFrom` relie-t-il une dimension SDMX ?

**A.** Chaque artefact SDMX pointe vers l'objet DDI à partir duquel il
a été fait. Une dimension ou un attribut pointe vers sa variable (ou
vers chaque variable, quand plusieurs ont été fusionnées).

#### Question 4 (O2) : Pourquoi la provenance enregistre-t-elle deux empreintes de chaque fichier d'entrée, mais pas son chemin ?

**B.** Un octet modifié change les empreintes : elles identifient donc
le contenu. La provenance n'enregistre que le nom du fichier, jamais
son chemin.

#### Question 5 (O3) : Vous découpez un élément DDI dans `Survey_series.xml` avec ses `byteStart` et `byteEnd`, mais le texte est décalé de quelques caractères. Qu'est-ce qui n'a pas marché ?

**B.** En mode texte, Python compte des caractères, et un caractère
comme le `ê` d'`Enquête` prend deux octets en UTF-8. Lisez le fichier en mode
binaire, découpez, puis décodez.

#### Question 6 (O4) : `prov trace` affiche deux lignes pour le même URN SDMX. Pourquoi ?

**C.** Une ligne par graphe qui mentionne l'élément. Charger un fichier
du même nom remplace son graphe : le magasin ne contient donc jamais
deux fois le même fichier.

#### Question 7 (O5) : Vous voulez que chaque réponse d'une requête `prov query` dise de quelle conversion elle vient. Qu'ajoutez-vous à la requête ?

**B.** Chaque fichier de provenance est un graphe nommé ;
`GRAPH ?graph` lie son nom. `SERVICE` est refusé : les requêtes
restent locales.

---

## [Module 10 : Versions reproductibles et magasin](module-10-store.md)

### Exercices

#### Exercice 1 (O1, O2)

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --format sdmx-json-2.0 --canonical \
    --prepared 2025-01-02T09:00:00Z --output-sdmx survey_a.json
...
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --format sdmx-json-2.0 --canonical \
    --prepared 2025-01-02T09:00:00Z --output-sdmx survey_b.json
...
```

```python
from pathlib import Path

from ddi2sdmx import convert

print(Path("survey_a.json").read_bytes() == Path("survey_b.json").read_bytes())
as_json = convert(
    "Survey_series.xml",
    physical_instance="pi-2025",
    agency_id="EXAMPLE",
    output_format="sdmx-json-2.0",
)
as_xml = convert("Survey_series.xml", physical_instance="pi-2025", agency_id="EXAMPLE")
print(as_json.content_ids().root == as_xml.content_ids().root)
```

Sortie attendue :

```text
True
True
```

L'heure fixe rend les octets reproductibles ; l'identifiant de contenu ne
tient compte ni du format ni de l'en-tête : il est donc le même pour les
deux formats.

#### Exercice 2 (O3)

```toml title="series_1.0.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en"]
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.0"
prepared = 2025-01-02T09:00:00Z
validate = true
```

```toml title="series_1.0.1.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.1"
prepared = 2025-04-01T09:00:00Z
validate = true
```

```console
$ ddi2sdmx store record --db survey.db --config series_1.0.toml \
    --subject EXAMPLE:SURVEY --valid-from 2025-01-01
lineage 048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d
517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
$ ddi2sdmx store record --db survey.db --config series_1.0.1.toml \
    --subject EXAMPLE:SURVEY --valid-from 2025-04-01
lineage aabf7fcfaa94da8449a0ef2a5e7b26abbd1722bd49d08c6df777db135ca0ec29
ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
$ ddi2sdmx store history --db survey.db --subject EXAMPLE:SURVEY
517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. ...  recorded ...  superseded ...
517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. 2025-04-01T00:00:00+00:00  recorded ...
ff18de3ed8da9cd3  valid 2025-04-01T00:00:00+00:00 .. ...  recorded ...
```

La deuxième ligne : 1.0.0 (`517067746324ffb0`) est valide du 2025-01-01
jusqu'au 2025-04-01. La première ligne, sans fin, a été remplacée quand
1.0.1 a été enregistrée.

#### Exercice 3 (O4)

```console
$ ddi2sdmx store diff --db survey.db \
    517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891 \
    ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
changed  codelist/CL_REGION
changed  codelist/CL_SEX
changed  conceptscheme
changed  context
changed  datastructure
```

Les deux listes de codes, le schéma de concepts et la DSD ont reçu des noms
français ; `context` contient les langues et la version. Rien n'a été
ajouté ni retiré. Seuls des noms ont changé ; selon le versionnage
sémantique SDMX, c'est donc un correctif, et 1.0.0 devient 1.0.1 (le
[Module 11](module-11-batch-and-registry.md) enseigne les règles).

```console
$ ddi2sdmx store as-of --db survey.db --subject EXAMPLE:SURVEY \
    --valid-at 2025-02-15 --output-sdmx audit.xml
517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
```

```python
from pathlib import Path

print(b'xml:lang="fr"' in Path("audit.xml").read_bytes())
```

Sortie attendue :

```text
False
```

La racine est celle de 1.0.0, la version en anglais seulement.

#### Exercice 4 (O5)

Utilisez la ligne `lineage` que `record` a affichée pour 1.0.0 :

```console
$ ddi2sdmx store lineage --db survey.db \
    048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d \
    --check Survey_series.xml
048e4f4e16527bf0  output    ...
a6bdf85959df00d4  message   {"id": "517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891"}
...
matches       Survey_series.xml
$ ddi2sdmx store verify --db survey.db
All objects match their hashes.
```

`matches` : le fichier est celui à partir duquel 1.0.0 a été faite, et
`series_1.0.toml` contient les paramètres ; la version peut donc être
reconstruite. `verify` montre que rien n'a changé dans le magasin depuis
l'enregistrement.

### Quiz

#### Question 1 (O1) : Vous lancez la même conversion deux fois, à une minute d'intervalle, sans `--prepared` ni `SOURCE_DATE_EPOCH`. Qu'est-ce qui diffère entre les deux fichiers ?

**B.** L'ID du message est une empreinte des structures : il reste
donc le même. Seule l'heure d'écriture diffère ; `--prepared` la fixe.

#### Question 2 (O1) : `SOURCE_DATE_EPOCH` est définie, et vous donnez aussi `--prepared 2027-01-01T00:00:00Z`. Quelle heure est écrite ?

**B.** `--prepared` (ou `prepared` dans un fichier de configuration)
passe en premier, puis `SOURCE_DATE_EPOCH`, puis l'horloge.

#### Question 3 (O2) : Lequel de ces changements modifie la racine des identifiants de contenu d'une structure ?

**D.** Un identifiant de contenu est l'empreinte du seul contenu des
artefacts : ni le format, ni l'en-tête, ni la mise en forme du
fichier. Les libellés français changent le contenu.

#### Question 4 (O3) : Une ligne de `store history` se termine par `superseded` et une heure. Qu'est-ce que cela veut dire ?

**B.** Le magasin n'efface jamais un fait. Un enregistrement qui le
contredit le marque comme remplacé, et enregistre de nouveau la partie
qui reste vraie.

#### Question 5 (O4) : Une nouvelle version ne change que `artefact_version`, de 1.0.0 à 1.1.0. Que liste `store diff` ?

**B.** La version est gardée dans `context`. Les listes de codes, le
schéma de concepts et la DSD ont le même contenu, donc les mêmes
empreintes, et n'apparaissent pas.

#### Question 6 (O4) : Un vérificateur demande quelle structure vous avez publiée comme valide pour juin 2020, telle que vous la connaissiez en janvier 2021. Quelles options répondent ?

**B.** `--valid-at` est le moment, dans le monde réel, auquel la
version s'applique ; `--known-at` est le moment de ce que vous
croyiez. Sans `--known-at`, `as-of` répond avec ce que vous croyez
aujourd'hui, ce qui peut inclure des corrections faites plus tard.

#### Question 7 (O5) : `store lineage ... --check LFS.xml` affiche `changed LFS.xml` et se termine avec le code 1. Qu'est-ce que cela vous apprend ?

**B.** La lignée garde l'empreinte de chaque fichier d'entrée. Un
fichier qui n'était pas une entrée est signalé comme `not an input` ;
un magasin abîmé, c'est ce que trouve `store verify`.

#### Question 8 (O5) : Que vérifie `store verify` ?

**B.** Il recalcule l'empreinte de chaque objet. Une modification sur
le disque apparaît comme `changed:` suivi de l'empreinte, avec le code
de sortie 1.

---

## [Module 11 : Plusieurs conversions, et la publication dans un registre](module-11-batch-and-registry.md)

### Exercices

#### Exercice 1 (O1, O2)

```toml title="survey_en.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en"]
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "survey_en.xml"
```

```toml title="survey_bi.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "survey_bi.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx batch survey_en.toml survey_bi.toml lfs_emp.toml \
    --workers 2 --cache-dir cache
3 conversions (auto: processes).
ok      ...s  survey_en.toml  survey_en.xml
ok      ...s  survey_bi.toml  survey_bi.xml
FAIL    ...s  lfs_emp.toml  Unknown dimension variable(s): EMPLOYMNET_STATUS. Use the DDI-L variable names.
2 done, 1 failed.
```

`lfs_emp.toml` a échoué : `EMPLOYMNET_STATUS` est une faute de frappe pour
`EMPLOYMENT_STATUS`. Les deux configurations de l'enquête ont quand même
été lancées et ont écrit leurs fichiers, et le code de sortie est 1.
Corrigez la dimension :

```toml title="lfs_emp.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "EMPLOYMENT_STATUS"]
validate = true
output_sdmx = "lfs_emp.xml"
```

```console
$ ddi2sdmx batch survey_en.toml survey_bi.toml lfs_emp.toml \
    --workers 2 --cache-dir cache
3 conversions (auto: processes).
ok      ...s  survey_en.toml  survey_en.xml
ok      ...s  survey_bi.toml  survey_bi.xml
ok      ...s  lfs_emp.toml  lfs_emp.xml
3 done, 0 failed.
```

#### Exercice 2 (O3)

```python
from collections import Counter
from pathlib import Path

from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

changes = compare(
    snapshot(Path("survey_en.xml").read_bytes()),
    snapshot(Path("survey_bi.xml").read_bytes()),
)
print(Counter(change.level for change in changes))
print(changes[0])
print(bump("1.0.0", level_of(changes)))
```

Sortie attendue :

```text
Counter({'patch': 11, 'minor': 1})
minor  Dataflow EXAMPLE:DF_SURVEY_2025: new artefact
1.1.0
```

Les onze correctifs sont les noms français des listes de codes, des codes,
des concepts et de la DSD. Le nouveau Dataflow est un artefact entièrement
nouveau : un changement mineur. Le changement le plus grave fixe le
niveau ; la version suivante est donc 1.1.0. Sans le Dataflow, ce serait
1.0.1.

#### Exercice 3 (O4)

<!-- docs-test: registry survey_en.xml -->

```console
$ ddi2sdmx plan --config survey_bi.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --json
{
  "registry": "fmr https://fmr.example.org/ws/public/sdmxapi/rest",
  "dsd": "EXAMPLE:SURVEY_2025",
  "remote_version": "1.0.0",
  "level": "minor",
  "proposed_version": "1.1.0",
  "changes": [
    {
      "level": "minor",
      "artefact": "Dataflow EXAMPLE:DF_SURVEY_2025",
      "what": "new artefact"
    },
    ...
  ]
}
```

`level` vaut `minor` et `proposed_version` vaut `1.1.0`, comme à
l'exercice 2, mais par rapport à ce que le registre contient vraiment.
`survey_bi.toml` ne donne pas de version : son `artefact_version` est donc
1.0.0, ce qui ne compte que pour une première publication. Ici, le
registre a la DSD : `plan` augmente donc la version du registre,
`remote_version`.

#### Exercice 4 (O5)

<!-- docs-test: skip reads a token from the keyboard -->
<!-- docs-test: env DDI2SDMX_REGISTRY_TOKEN=example -->

```bash
read -rs DDI2SDMX_REGISTRY_TOKEN   # collez le jeton, puis Entrée
export DDI2SDMX_REGISTRY_TOKEN
```

D'abord sans `--yes`, pour voir ce qui serait envoyé :

```console
$ ddi2sdmx apply --config survey_bi.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest
Registry : dotstat https://nsi.example.org/rest
DSD      : EXAMPLE:SURVEY_2025 (registry has 1.0.0)
Changes  : 12 (minor)
  minor  Dataflow EXAMPLE:DF_SURVEY_2025: new artefact
...
Version  : 1.0.0 -> 1.1.0

Nothing sent. Run again with --yes to submit 5014 bytes to https://nsi.example.org/rest/structure.
```

Puis pour de vrai, et retirez le jeton :

```console
$ ddi2sdmx apply --config survey_bi.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest --yes
...
Version  : 1.0.0 -> 1.1.0
...
Published EXAMPLE:SURVEY_2025 1.1.0 to https://nsi.example.org/rest/structure.
```

```bash
unset DDI2SDMX_REGISTRY_TOKEN
```

Pour une .Stat Suite, `apply` envoie du SDMX-ML 2.1, le format qu'accepte
son service web NSI, à `https://nsi.example.org/rest/structure`. Le jeton
a été saisi en réponse à `read` : il n'est donc dans aucun fichier, sur
aucune ligne de commande, ni dans l'historique du shell.

### Quiz

#### Question 1 (O1) : Vous lancez `ddi2sdmx batch` avec `--executor auto` sur le Python habituel, qui a le GIL. Comment les conversions sont-elles lancées ?

**C.** `auto` n'utilise des fils d'exécution que sur un Python sans
GIL. Avec le GIL, un seul fil à la fois exécute du code Python :
`batch` utilise donc des processus.

#### Question 2 (O1) : Avec `--cache-dir cache`, quel changement fait relire le fichier DDI à la conversion suivante ?

**D.** La clé du cache est une empreinte des octets de l'entrée, avec
les paramètres de lecture, les limites et la version de `ddi2sdmx`.
Les dimensions, le format et une deuxième langue ne changent pas ce
qui est lu. Changer la première langue ferait aussi relire le fichier.

#### Question 3 (O2) : Vous lancez `batch` sur quatre configurations, et la deuxième nomme une vague qui n'est pas dans son fichier. Que se passe-t-il ?

**B.** Une conversion qui échoue n'arrête pas les autres, et les
résultats sont affichés dans l'ordre donné. Le moindre échec donne le
code de sortie 1.

#### Question 4 (O2) : `ddi2sdmx batch a.toml b.toml` se termine avec le code 2 et ne convertit rien. Quelle est la cause probable ?

**B.** Le code de sortie 2 veut dire que la ligne de commande elle-même
était incorrecte, par exemple parce qu'un fichier de configuration
n'existe pas. Un paramètre mal orthographié arrête aussi tout, mais
avec le code 1 ; une dimension inconnue ou une validation échouée ne
fait échouer qu'une seule conversion.

#### Question 5 (O3) : Le registre a une DSD en version 2.3.1. Votre nouvelle version retire un code d'une liste de codes et ajoute des noms français. Quelle version publiez-vous ?

**C.** Retirer un code est un changement majeur : les données qui
l'utilisent ne sont plus valides. Le changement le plus grave fixe le
niveau, et un changement majeur donne 3.0.0.

#### Question 6 (O3) : Que fait `compare(old, new)` d'un Dataflow qui est dans `old` et pas dans `new` ?

**B.** `ddi2sdmx` publie et ne supprime jamais : seul ce qui est dans
la nouvelle version est comparé avec le registre.

#### Question 7 (O4) : Qu'est-ce que `ddi2sdmx plan` envoie au registre ?

**B.** `plan` ne fait que lire. C'est `apply` qui envoie, et seulement
avec `--yes`.

#### Question 8 (O4) : `plan` dit `not in the registry yet` pour une structure que vous avez publiée le mois dernier. Que vérifiez-vous d'abord ?

**A.** Le registre répond « introuvable » pour une DSD qu'il n'a pas.
Un chemin faux qui répond par une page Web arrête `plan` avec
`check --registry`, mais un chemin qui atteint un autre service SDMX,
ou le mauvais registre, ressemble en tout point à une DSD absente.
`artefact_version` ne joue aucun rôle dans la recherche, qui utilise
l'agence et l'ID de la DSD.

#### Question 9 (O5) : Où donnez-vous le mot de passe FMR à `apply` ?

**C.** Les identifiants ne viennent que de l'environnement. Un fichier
de configuration est partagé et gardé sous contrôle de version ; une
ligne de commande, URL comprise, est gardée dans l'historique du shell
et visible dans la liste des processus. Il n'y a ni paramètre
`password` ni option `--password`.

#### Question 10 (O5) : `apply --yes` s'arrête avec `The registry already has different content at these versions`. Que s'est-il passé ?

**B.** Une version publiée ne change jamais. Retirez ou renommez dans le
registre l'artefact que nomme le message, puis relancez `apply`.

---

## [Module 12 : Projet de synthèse : trois versions, du début à la fin](module-12-capstone.md)

### Exercices

#### Exercice 1 (O1)

Regardez d'abord. `LFS.xml` a une vague et cinq variables, dont quatre
codées :

```console
$ ddi2sdmx inspect LFS.xml
File      : LFS.xml (DDI-L 3.3)
Agency    : ie.cso
Variables : 5
...
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       Employment Status            Code         3      1  Employment Status
  dim       Sex                          Code         2      1  Sex
  attr      Age                          Numeric      -      1  Age
  dim       Region                       Code         8      1  Region
  dim       Education Level              Code         5      1  Education Level
```

L'agence du fichier, `ie.cso`, est sous la forme de domaine inversé que
demande DDI. L'agence SDMX de la CSO est `IE_CSO` : chaque commande
ci-dessous donne donc `--agency IE_CSO`.

Dans le tableau, aucune paire parmi `Sex`, `Region` et `Employment Status`
n'identifie une ligne : `Sex` et `Region` donnent deux fois `1,01`, une
fois par situation d'emploi, et les autres paires se répètent aussi. Les
trois ensemble, oui. `Education Level` n'est pas dans le tableau, et `Age`
n'a pas de liste de codes. Vérifiez-le avec les données, sans donner de
dimensions :

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_table.csv --output-sdmx key_check.xml
...
Dimensions     : 3
Attributes     : 2
Questions linked: 0
Key from data  : Employment Status, Sex, Region
```

Mettez chaque choix dans le fichier de configuration. Vous pourriez écrire
`key_from = "lfs_table.csv"` au lieu de la liste, mais pas les deux :
avec les deux, la liste l'emporte et un avertissement dit que `key_from`
n'est pas utilisé. La liste garde la décision même quand l'extrait de l'an
prochain aura d'autres colonnes.

```toml title="lfs_release.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
dataflow = true
validate = true
output_sdmx = "lfs_release.xml"
```

```console
$ ddi2sdmx convert --config lfs_release.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 3
$ ddi2sdmx convert --config lfs_release.toml \
    --format sdmx-json-2.0 --output-sdmx lfs_release.json
SDMX validation passed.
...
Questions linked: 3
```

Comptez les noms par langue, et lisez le JSON comme le fera le portail du
partenaire :

```python
import json
import xml.etree.ElementTree as ET

COM = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"

names = list(ET.parse("lfs_release.xml").getroot().iter(f"{COM}Name"))
print(sum(name.get(LANG) == "en" for name in names), "names in English")
print([name.text for name in names if name.get(LANG) == "fr"])

with open("lfs_release.json", encoding="utf-8") as file:
    doc = json.load(file)
dsd = doc["data"]["dataStructures"][0]
dimensions = dsd["dataStructureComponents"]["dimensionList"]["dimensions"]
print(doc["meta"]["contentLanguages"], [d["id"] for d in dimensions])
print([flow["id"] for flow in doc["data"]["dataflows"]])
```

Sortie attendue :

```text
31 names in English
['Concepts pour LFS', "Valeur de l'observation"]
['en', 'fr'] ['EMPLOYMENT_STATUS', 'SEX', 'REGION']
['DF_LFS']
```

Pour la note : les seuls noms en français sont les deux qu'écrit
`ddi2sdmx` lui-même. `LFS.xml` n'a pas de français, et `ddi2sdmx` ne
traduit jamais : le partenaire voit donc chaque autre nom en anglais. La
solution est à la source : l'équipe d'enquête ajoute des libellés français
au fichier DDI, et la même configuration les écrit alors. Les dimensions
suivent l'ordre des variables dans `LFS.xml`, et non l'ordre de la liste
([Comment fonctionne la correspondance](../concepts/mapping.md)).

#### Exercice 2 (O2, O3)

Les règles du [Module 8](module-08-mapping-rules.md), avec la
réutilisation sur la règle du sexe :

```toml title="rules.toml"
# Le sexe identifie chaque tableau, avec les codes et le concept de l'enquête 2024.
[[rule]]
when = { name = "sex" }
role = "dimension"
codelist = "EXAMPLE:CL_SEX(1.0.0)"
concept = "EXAMPLE:CS_SURVEY_2024(1.0.0).SEX"

# La région aussi, quel que soit le nom de la variable.
[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

# Les nombres décrivent une ligne ; ils ne l'identifient jamais.
[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

```console
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2025
SEX                  dimension  rule 1  concept EXAMPLE:CS_SURVEY_2024(1.0.0).SEX  codelist EXAMPLE:CL_SEX(1.0.0)
REGION               dimension  rule 2
Rules that match no variable: 3
```

La règle 3 ne correspond à rien ici : l'enquête 2025 n'a pas de variable
numérique. Elle est là pour les enquêtes qui en ont une, comme
l'enquête 2024 et son `INCOME`.

Le fichier de configuration nomme le fichier de règles et le fichier qui
définit les cibles :

```toml title="series_2025.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
mapping = "rules.toml"
reuse_from = ["series_2024.xml"]
dataflow = true
validate = true
output_sdmx = "series_2025.xml"
```

```console
$ ddi2sdmx convert --config series_2025.toml
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

L'avertissement est la remarque de la commande `mapping` sur la règle 3.
Comparez maintenant avec ce que contient le registre :

```python
from pathlib import Path

from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

published = snapshot(Path("published_2025.xml").read_bytes())
changes = compare(published, snapshot(Path("series_2025.xml").read_bytes()))
for change in changes:
    print(change)
level = level_of(changes)
version = published.find("DataStructure", "EXAMPLE", "SURVEY_2025").version
print(level, version, "->", bump(version, level))
```

Sortie attendue :

```text
major  ConceptScheme EXAMPLE:CS_SURVEY_2025: concept 'SEX' removed
major  DataStructure EXAMPLE:SURVEY_2025: dimension 'SEX' concept is EXAMPLE:CS_SURVEY_2024.SEX (was EXAMPLE:CS_SURVEY_2025.SEX)
major 1.0.0 -> 2.0.0
```

Deux changements, tous deux majeurs, d'une même cause. La dimension
`SEX` fait maintenant référence au concept de 2024 : la dimension de la
DSD pointe vers un autre concept, et le schéma de concepts de 2025 ne
contient plus de concept `SEX`. Quiconque fait référence à
`EXAMPLE:CS_SURVEY_2025(1.0.0).SEX`, une autre structure ou la
correspondance d'un utilisateur, ne le trouverait pas dans la nouvelle
version. La version du concept n'entre pas dans la comparaison : un
schéma qui passe seulement à une nouvelle version n'est pas un
changement. `CL_SEX` n'est pas listée : elle n'est plus dans le message, et
la dimension fait référence au même `EXAMPLE:CL_SEX` qu'avant. La sortie,
en version 1.0.0, ne doit pas être publiée : ce serait un autre contenu
sous une version que le registre contient déjà. Fixez la version dans le
fichier de configuration :

```toml title="series_2025.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
mapping = "rules.toml"
reuse_from = ["series_2024.xml"]
dataflow = true
artefact_version = "2.0.0"
validate = true
output_sdmx = "series_2025.xml"
```

```console
$ ddi2sdmx convert --config series_2025.toml
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.
...
```

Vérifiez la nouvelle version : ce qu'elle définit, ce à quoi font référence
ses dimensions, et son numéro de version :

```python
import xml.etree.ElementTree as ET

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"

root = ET.parse("series_2025.xml").getroot()
print([codelist.get("id") for codelist in root.iter(f"{STR}Codelist")])
for dim in root.iter(f"{STR}Dimension"):
    concept = dim.find(f"{STR}ConceptIdentity").text.split("=")[1]
    codelist = dim.find(f"{STR}LocalRepresentation/{STR}Enumeration")
    print(dim.get("id"), concept, codelist.text.split("=")[1])

release = snapshot(Path("series_2025.xml").read_bytes())
level = level_of(compare(published, release))
new = release.find("DataStructure", "EXAMPLE", "SURVEY_2025").version
print(level, new, bump(version, level) == new)
```

Sortie attendue :

```text
['CL_REGION']
SEX EXAMPLE:CS_SURVEY_2024(1.0.0).SEX EXAMPLE:CL_SEX(1.0.0)
REGION EXAMPLE:CS_SURVEY_2025(2.0.0).REGION EXAMPLE:CL_REGION(2.0.0)
major 2.0.0 True
```

La version est écrite sur chaque artefact que définit le message :
`CL_REGION` passe donc aussi à 2.0.0, bien que ses codes n'aient pas
changé. Les références aux artefacts de 2024 gardent leur propre version,
1.0.0. Le registre les contient déjà, avec `series_2024.xml` ; un registre
qui ne les contiendrait pas refuserait la nouvelle structure.

#### Exercice 3 (O4, O5)

Partez de la configuration du projet 1, et ajoutez la version, l'heure et
la provenance :

```toml title="lfs_1.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
dataflow = true
artefact_version = "1.0.0"
prepared = 2026-11-02T09:00:00Z
validate = true
output_sdmx = "lfs_1.0.xml"
output_prov = "lfs_1.0_prov.ttl"
```

```console
$ ddi2sdmx convert --config lfs_1.0.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 3
Attributes     : 2
Questions linked: 3
```

Le `prepared` de la configuration l'emporte sur `SOURCE_DATE_EPOCH` et sur
l'horloge :

```python
from pathlib import Path

release = Path("lfs_1.0.xml").read_bytes()
print(b"<mes:Prepared>2026-11-02T09:00:00Z</mes:Prepared>" in release)
```

Sortie attendue :

```text
True
```

Pour la note, remontez de la dimension à sa source, à partir du magasin de
provenance :

<!-- docs-test: needs pyoxigraph -->

```console
$ ddi2sdmx prov load --db prov_db lfs_1.0_prov.ttl
file:///lfs_1.0_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).EMPLOYMENT_STATUS"
Variable V_EMPSTAT  LFS.xml:38 bytes 2525-3186  in file:///lfs_1.0_prov.ttl
```

Enregistrez la version. Elle est valide à partir de l'année que couvrent
les données, et non à partir d'aujourd'hui :

```console
$ ddi2sdmx store record --db releases.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01
lineage 896e955544f0c5306c3bf126fb67cf6537a53e7107756b30cdbd645fb318e074
5d42c54d44ae4c5b083c330806acf408d35eb0a8b84a1c8ef3ce2040268276e5
$ ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
5d42c54d44ae4c5b  valid 2020-01-01T00:00:00+00:00 .. ...  recorded ...
```

La dernière ligne de `record` est la racine de la version, la première
celle de sa lignée. Comparez les entrées avec la lignée, puis vérifiez le
magasin :

```console
$ ddi2sdmx store lineage --db releases.db \
    896e955544f0c5306c3bf126fb67cf6537a53e7107756b30cdbd645fb318e074 \
    --check LFS.xml --check Ireland_LabourSurvey.xml
896e955544f0c530  output    {"blake3": "3ca55cbf3fe1b826c7015fe38df11fc2c2f17acb0ff3ed782e03bc974ddd817f", "format"...
653e6f82ca30fd80  message   {"id": "5d42c54d44ae4c5b083c330806acf408d35eb0a8b84a1c8ef3ce2040268276e5"}
...
matches       LFS.xml
matches       Ireland_LabourSurvey.xml
$ ddi2sdmx store verify --db releases.db
All objects match their hashes.
```

`store record` a de nouveau converti la configuration, de lui-même. Son
empreinte de sortie, sur la ligne `output`, est l'empreinte du fichier
qu'a écrit la conversion : le fichier publié est bien cette version, et la
configuration la reconstruit octet pour octet.

```python
from ddi2sdmx.lineage import file_hash

print(file_hash(Path("lfs_1.0.xml")))
```

Sortie attendue :

```text
3ca55cbf3fe1b826c7015fe38df11fc2c2f17acb0ff3ed782e03bc974ddd817f
```

Passez maintenant à la copie du vérificateur :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store lineage --db releases.db \
    896e955544f0c5306c3bf126fb67cf6537a53e7107756b30cdbd645fb318e074 \
    --check archive/LFS.xml --check archive/Ireland_LabourSurvey.xml
...
changed       LFS.xml
matches       Ireland_LabourSurvey.xml
```

`changed` : le `LFS.xml` des archives n'a pas les octets à partir desquels
la version a été faite. Voilà ce que la lignée peut dire. Savoir si la
version peut être reconstruite à partir de ce fichier est une autre
question : convertissez la copie avec les mêmes paramètres, sans rien
écrire, et comparez sa racine avec celle qui est enregistrée.
`load_config()` donne les arguments de `convert()`, où le fichier DDI est
`physical_path` et les questions, `questionnaire_path`.

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("lfs_1.0.toml")
settings.update(
    physical_path="archive/LFS.xml",
    questionnaire_path="archive/Ireland_LabourSurvey.xml",
    output_sdmx=None,  # write nothing: the release's files stay as they are
    output_prov=None,
)
rebuilt = convert(**settings)
root = "5d42c54d44ae4c5b083c330806acf408d35eb0a8b84a1c8ef3ce2040268276e5"
print(rebuilt.content_ids().root == root)
print(rebuilt.sdmx_bytes == release)
```

Sortie attendue :

```text
True
True
```

Pour la note : la copie ne diffère que par ses fins de ligne, qui changent
les octets, mais pas le contenu que lit `ddi2sdmx`. La version 1.0.0 peut
être reconstruite à partir d'elle, octet pour octet. La copie ne
correspond toutefois plus à la provenance : les empreintes et les plages
d'octets qui y sont enregistrées sont celles du fichier original. Remettez
l'original dans les archives.

### Quiz

#### Question 1 (O1) : `LFS.xml` n'a que des libellés en anglais. Vous le convertissez avec `--lang en --lang fr`. Qu'est-ce qui est en français dans la sortie ?

**C.** `ddi2sdmx` ne traduit jamais : un nom sans français est écrit
en anglais seulement. La solution est un libellé français dans le
fichier DDI.

#### Question 2 (O1) : La sortie du projet 1 a passé `--validate`. Laquelle de ces choses la validation ne vous dit-elle pas ?

**D.** La validation vérifie que le fichier est du SDMX correct. Que la
clé convienne aux données relève de votre décision ; `--key-from` la
vérifie par rapport à un fichier de données.

#### Question 3 (O1) : Votre fichier de configuration liste des `dimensions`, et vous ajoutez `--key-from lfs_table.csv` en ligne de commande. Quelles dimensions la DSD reçoit-elle ?

**B.** `--key-from` n'est utilisé que si aucune dimension n'est
donnée, ni par `--dimension`, ni par `dimensions`, ni par une règle de
correspondance. Le résumé n'a alors pas de ligne `Key from data` :
vérifiez-la.

#### Question 4 (O2) : Un script convertit `Survey_series.xml` sans `--physical-instance`, et se termine avec le code 0. Qu'a-t-il écrit ?

**C.** L'avertissement nomme les vagues, et le code de sortie est 0 :
un script continue donc. Donnez la vague, comme le fait le projet 2
avec `physical_instance`.

#### Question 5 (O2) : Une règle de correspondance fait référence à `EXAMPLE:CL_SEX(1.0.0)`, et la conversion s'arrête avec `is not in the references`. Que manque-t-il ?

**B.** Un artefact réutilisé doit être dans l'ensemble commun SDMX
intégré ou dans un fichier donné avec `reuse_from` (`--reuse-from`).
Le message nomme `reuse_codelists` même quand c'est une règle qui a
demandé la réutilisation.

#### Question 6 (O3) : Le registre contient la version 1.2.0. `compare()` liste un changement mineur et deux correctifs. Quelle version publiez-vous ?

**C.** `level_of()` donne le niveau le plus élevé, mineur, et
`bump("1.2.0", "minor")` donne 1.3.0. Les correctifs sortent avec ce
changement.

#### Question 7 (O3) : Lequel de ces changements est majeur ?

**D.** Quiconque fait référence au concept retiré le perd. Des noms
seuls donnent un correctif ; un code ou un attribut ajouté est mineur.

#### Question 8 (O3) : Qu'est-ce que `ddi2sdmx plan` envoie au registre ?

**B.** `plan` n'envoie rien. `apply` envoie, et seulement avec
`--yes`. Le projet 2 fait ce que fait `plan`, hors ligne.

#### Question 9 (O4) : Le fichier de configuration dit `prepared = 2026-11-02T09:00:00Z`, et `SOURCE_DATE_EPOCH` correspond au 27 octobre 2026. Quelle heure est dans l'en-tête ?

**B.** `prepared` (ou `--prepared`) passe en premier, puis
`SOURCE_DATE_EPOCH`, puis l'horloge.

#### Question 10 (O4) : Un utilisateur demande de quelle variable DDI vient la dimension publiée `EMPLOYMENT_STATUS`. Où se trouve la réponse ?

**B.** La DSD ne contient que des IDs SDMX. La provenance relie chaque
artefact SDMX à l'objet DDI à partir duquel il a été fait.

#### Question 11 (O5) : `store lineage --check` dit `changed` pour une copie de `LFS.xml`, mais une conversion de la copie donne la racine de la version. Que concluez-vous ?

**B.** La lignée compare l'empreinte des octets du fichier ; la racine
est l'identifiant de contenu de ce qu'a fait la conversion. Les fins de
ligne changent la première, et non la seconde. Un magasin abîmé, c'est
ce que trouve `store verify`.

---

## [Module 13 : Trouver des variables, des codes et des concepts](module-13-search.md)

### Exercices

#### Exercice 1 (O1, O2)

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

Les deux fichiers en ont une : `Survey_series.xml:variable:v-sex` et
`LFS.xml:variable:V_SEX`. La variable de `LFS.xml` n'a de libellé qu'en
anglais ; elle est trouvée parce que les libellés bilingues de
`Survey_series.xml` ont appris à l'index que `sexe` va avec `sex`.

#### Exercice 2 (O2, O3)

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

La faute de frappe est associée à `region`. `cl-region` a deux codes, `N`
et `S`, et elle est utilisée par la variable `v-region`, qui n'est que dans
la vague 2025.

#### Exercice 3 (O4)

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

La variable est la première. `Employed` est passé du premier au
troisième rang : c'était l'un des 5 résultats que la variable devait
battre, et les nouveaux poids se fient beaucoup plus à la fréquence des
mots (`bm25`) et moins à l'orthographe (`fuzzy`). Ils s'appliquent
maintenant à chaque requête :
c'est pourquoi l'équipe devrait continuer à enregistrer des choix avant de
se fier à l'ordre.

#### Exercice 4 (O5)

```python
from ddi2sdmx.search.engine import Catalog

with Catalog("office.db") as catalog:
    for hit in catalog.search("sex", kinds=["variable"]):
        waves = [key for _, kind, key in catalog.neighbours(hit.key) if kind == "wave"]
        print(hit.key, waves)
```

Sortie attendue :

```text
Survey_series.xml:variable:v-sex ['Survey_series.xml:wave:pi-2024', 'Survey_series.xml:wave:pi-2025']
LFS.xml:variable:V_SEX ['LFS.xml:wave:PI_LFS_2020']
```

La variable du sexe de la série est dans les deux vagues, et celle de
l'enquête sur la population active dans son unique vague : une variable
que le bureau a gardée d'une vague à l'autre, et une bonne candidate à la
réutilisation.

### Quiz

#### Question 1 (O1) : Vous lancez `ddi2sdmx search sex` sans `--file` ni `--db`, et la commande s'arrête sur `Nothing to search`. Pourquoi ?

**B.** `search` ne cherche que dans son index. Donnez les fichiers avec
`--file`, ou un index construit plus tôt avec `--db`.

#### Question 2 (O1) : Que désigne la clé `LFS.xml:code:CL_SEX/2` ?

**B.** Une clé s'écrit `file:kind:ID`, et l'ID d'un code est fait de
sa liste de codes et de sa valeur.

#### Question 3 (O2) : `sexe` trouve la variable du sexe de `LFS.xml`, en anglais seulement, mais `femme` ne trouve pas son code `Female`. Pourquoi ?

**B.** Aucun modèle ne traduit quoi que ce soit : les paires viennent
de vos propres libellés bilingues. Indexez plus de fichiers bilingues,
et l'index apprend plus de paires.

#### Question 4 (O2) : Un script doit distinguer une recherche qui a des résultats d'une recherche qui n'en a pas. Que vérifie-t-il ?

**B.** L'absence de résultat n'est pas une erreur : le code de sortie
est 0 dans les deux cas.

#### Question 5 (O3) : `--related LFS.xml:codelist:CL_SEX` affiche `<- codelist of LFS.xml:variable:V_SEX`. Que vous apprend cette ligne ?

**B.** `<-` veut dire que l'autre élément pointe vers celui-ci, et
`codelist of` dit comment : `CL_SEX` est la liste de codes de la
variable `V_SEX`.

#### Question 6 (O4) : Vous enregistrez un seul choix pour `sex` et vous entraînez. Pourquoi une recherche de `employment` donne-t-elle maintenant un autre ordre ?

**B.** L'entraînement ne garde pas une réponse par requête : il change
les six poids qui classent chaque recherche. Enregistrez de nombreux
choix, sur de nombreuses requêtes, avant d'entraîner. Entraîner de
nouveau sur les mêmes choix donne les mêmes poids : chaque exécution
repart des poids par défaut.

#### Question 7 (O5) : Quelle méthode de `Catalog` montre à quels autres mots correspond aussi un mot de la requête ?

**C.** `expand()` donne chaque mot de la requête avec ses graphies
proches et ses traductions apprises : `{'sexe': ['sex']}`.

---

## [Module 14 : Les fichiers que vous n'avez pas écrits](module-14-untrusted-files.md)

### Exercices

#### Exercice 1 (O1)

```python
from pathlib import Path

series = Path("Survey_series.xml").read_text(encoding="utf-8")
declaration, rest = series.split("\n", 1)
doctype = '<!DOCTYPE FragmentInstance [\n  <!ENTITY x "' + "x" * 50_000 + '">\n]>\n'
Path("blowup.xml").write_text(
    declaration + "\n" + doctype + rest.replace("Sex of person", "&x;" * 2_000),
    encoding="utf-8",
)
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical blowup.xml --physical-instance pi-2025 \
    --output-sdmx blowup_DSD.xml
blowup.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

Le fichier est refusé aussitôt, avec le code de sortie 1 : son DOCTYPE
déclare une entité, et les 100 Mo de texte ne sont jamais produits.
Rien n'est écrit.

#### Exercice 2 (O2)

Avec 12 objets, le fichier est refusé :

```toml title="partner.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
max_input_mb = 1
max_objects = 12
output_sdmx = "partner_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config partner.toml
The input has more than 12 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

Avec 13, il se convertit :

```toml title="partner.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
max_input_mb = 1
max_objects = 13
output_sdmx = "partner_DSD.xml"
```

```console
$ ddi2sdmx convert --config partner.toml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Les 13 objets sont deux vagues, deux DataRelationship, deux listes de
codes, quatre catégories et trois variables. La vague 2024 compte : la
limite s'applique pendant la lecture de tout le fichier, avant qu'une
vague soit choisie. En usage réel, laissez de la marge au-dessus de votre
plus gros fichier.

#### Exercice 3 (O3, O5)

```toml title="upload.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
sandbox = true
sandbox_memory_mb = 512
sandbox_cpu_seconds = 60
output_sdmx = "upload_DSD.xml"
```

```console
$ ddi2sdmx convert --config upload.toml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

caps = InputLimits(memory_mb=512, cpu_seconds=60)
result = convert(
    "Survey_series.xml", physical_instance="pi-2025", sandbox=True, limits=caps
)
print(result.stats.n_variables)
try:
    convert("bomb.xml", sandbox=True, limits=caps)
except Ddi2SdmxError as exc:
    print(exc.message)
```

Sortie attendue :

```text
2
bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

Les plafonds ne changent pas le résultat pour un bon fichier : l'analyseur
a besoin de bien moins. La bombe est refusée dans le bac à sable dès que
son DOCTYPE est lu, avant qu'aucun plafond soit atteint, et `convert()`
lève `Ddi2SdmxError`, comme pour tout refus en Python.

#### Exercice 4 (O4)

```python
from pathlib import Path

from ddi2sdmx.input_validation import input_errors

names = [
    "LFS.xml",
    "Ireland_LabourSurvey.xml",
    "Survey_series.xml",
    "wrong_agency.xml",
]
for name in names:
    problems = input_errors(Path(name))
    print(name, "valid" if not problems else problems[0])
```

Sortie attendue :

```text
LFS.xml valid
Ireland_LabourSurvey.xml valid
Survey_series.xml valid
wrong_agency.xml line 10: Element '{ddi:reusable:3_3}Agency': [facet 'pattern'] The value 'IE_CSO' is not accepted by the pattern '[a-zA-Z0-9\-]{1,63}(\.[a-zA-Z0-9\-]{1,63})*'.
```

Les trois fichiers du cours passent. `wrong_agency.xml` ne passe pas :
son agence est sous la forme SDMX. `ddi2sdmx` le convertit, mais un
service qui convertit avec `--validate-input` le refuse.

#### Exercice 5 (O5)

La première est une commande incorrecte : code de sortie 2. La faute
vient du script.

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx convert --physical LFS.xml --max-input-mb 0
Usage: ddi2sdmx convert [OPTIONS]
Try 'ddi2sdmx convert --help' for help.

Error: Invalid value for '--max-input-mb': 0 is not in the range x>=1.
```

La deuxième est un fichier refusé : code de sortie 1. La faute vient du
fichier. Dans le bac à sable, le message est le même qu'en dehors :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical bomb.xml --sandbox
bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

La troisième réussit : code de sortie 0. `Survey_series.xml` passe le
schéma et reste dans les limites de `partner.toml`.

```console
$ ddi2sdmx convert --config partner.toml --sandbox --validate-input
...
Variables      : 2
...
```

### Quiz

#### Question 1 (O1) : Un fichier DDI déclare une entité qui pointe vers `file:///etc/passwd` et l'utilise dans un libellé. Qu'est-ce qui se retrouve dans le SDMX qu'écrit `ddi2sdmx` ?

**D.** Les entités ne sont jamais développées : le fichier qu'elles
nomment n'est donc jamais lu, et un fichier qui en déclare est refusé
avec le code de sortie 1 : le lire sans elles ferait perdre le
libellé. B est ce que faisait une version plus ancienne de
`ddi2sdmx`. Un DOCTYPE qui ne fait que nommer une DTD, sans rien
déclarer, n'est pas refusé.

#### Question 2 (O1) : Pourquoi un fichier de 8 Ko avec des entités imbriquées est-il dangereux pour un analyseur imprudent ?

**B.** Neuf niveaux de dix copies font un milliard. Le fichier est
refusé avant qu'aucune entité soit développée, avec le code de
sortie 1 : `ddi2sdmx` refuse un DOCTYPE qui déclare des entités, et
la garde d'amplification de la bibliothèque XML double cette
vérification.

#### Question 3 (O2) : Vous voulez refuser les fichiers de plus de 50 Mo et ceux de plus de 100 000 objets DDI. Qu'écrivez-vous ?

**A.** Les deux mêmes limites s'écrivent `max_input_mb = 50` et
`max_objects = 100000` dans un fichier de configuration. B compte en
Mo : il permet donc 50 To. C laisse la limite de taille à sa valeur
par défaut, 2048 Mo : les deux limites sont distinctes. D compte en
octets : il refuse donc tout fichier de plus de 50 octets.

#### Question 4 (O3) : Contre quoi `--sandbox` protège-t-il, que les limites ne couvrent pas ?

**B.** Les limites sont vérifiées par `ddi2sdmx` ; le bac à sable
contient aussi ce que `ddi2sdmx` ne peut pas vérifier. L'analyseur
tourne dans un processus séparé, plafonné en mémoire et en temps de
calcul, incapable d'écrire des fichiers, et ne renvoie que du JSON
simple.

#### Question 5 (O4) : `wrong_agency.xml` se convertit, mais échoue avec `--validate-input`. Pourquoi ?

**B.** `ddi2sdmx` lit ce dont il a besoin et tolère le reste.
`--validate-input` vérifie les fichiers d'entrée, le fichier
`--physical` et le questionnaire, avec les schémas de la DDI Alliance
fournis avec `ddi2sdmx` ; pour vérifier la sortie, c'est `--validate`.

#### Question 6 (O5) : Une tâche de CI s'arrête avec le code de sortie 2 après une étape `ddi2sdmx convert`. Où regardez-vous d'abord ?

**B.** Le code de sortie 2 veut dire que la ligne de commande
elle-même est incorrecte. Un fichier refusé ou non valide donne 1, et
un succès donne 0, avec ou sans avertissements.

#### Question 7 (O2, O5) : Un script appelle `convert()` en Python sur un fichier qui dépasse la limite de taille. Que se passe-t-il ?

**B.** En Python, chaque refus est un `Ddi2SdmxError` ; interceptez-le
et lisez `message`. Seule la ligne de commande le transforme en code
de sortie 1.

---

## [Module 15 : Signer ce que vous publiez](module-15-signing.md)

### Exercices

#### Exercice 1 (O1, O2)

```console
$ ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 \
    --output-sdmx LFS_1.0.json
SDMX validation passed.
...
Questions linked: 3
```

```python
import base64
import hashlib
from pathlib import Path

digest = hashlib.sha256(Path("LFS_1.0.json").read_bytes()).digest()
print(digest.hex())
print(base64.b64encode(digest).decode())
```

Sortie attendue :

```text
3335242b673f9a77fdf103f0900efa196b18a34f3baa03ee7b23c51cfd577ddb
MzUkK2c/mnf98QPwkA76GWsYo087qgPueyPFHP1Xfds=
```

L'empreinte hexadécimale montre qu'un téléchargement est bien le fichier
que nomme le portail. Mais quiconque peut modifier le fichier sur le
portail peut aussi modifier l'empreinte affichée à côté. Elle ne dit pas
qui a fait le fichier ; une signature, si.

#### Exercice 2 (O2)

```console
$ ddi2sdmx convert --config lfs_1.0.toml --output-sdmx rebuilt.xml
...
$ ddi2sdmx convert --config lfs_1.0.toml --prepared 2027-01-01T00:00:00Z \
    --output-sdmx late.xml
...
```

```python
import hashlib
from pathlib import Path


def sha256(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


print(sha256("rebuilt.xml") == sha256("LFS_1.0.xml"))
print(sha256("late.xml") == sha256("LFS_1.0.xml"))
```

Sortie attendue :

```text
True
False
```

`rebuilt.xml` a les mêmes octets : le paquet publié tient donc pour lui.
`verify-signature rebuilt.xml --bundle LFS_1.0.xml.sigstore.json`, avec
l'identité de l'office, prouve que ce que l'office a publié est bien ce
que donnent les fichiers DDI et la configuration. `late.xml` a une autre
heure `Prepared` dans son en-tête : même identifiant de contenu, autres
octets, et la vérification échouerait avec
`Bundle message digest mismatch`.

#### Exercice 3 (O3)

Les étapes qui convertissent et signent deviennent :

<!-- docs-test: skip part of a GitHub Actions workflow -->

```yaml
      - run: ddi2sdmx convert --config lfs_1.0.toml
      - run: ddi2sdmx convert --config lfs_1.0.toml --format sdmx-json-2.0 --output-sdmx LFS_1.0.json
      - run: ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
```

Le flux de travail garde `permissions: id-token: write` : sans elle, la
tâche ne reçoit pas de jeton d'identité. `sign` affiche un paquet par
fichier :

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```console
$ ddi2sdmx sign LFS_1.0.xml LFS_1.0.json
LFS_1.0.xml.sigstore.json
LFS_1.0.json.sigstore.json
```

```python
from pathlib import Path

from ddi2sdmx.signing import bundle_path

files = [Path("LFS_1.0.xml"), Path("LFS_1.0.json")]
print([str(f) for f in files if not f.is_file()])
for f in files:
    print(bundle_path(f))
```

Sortie attendue :

```text
[]
LFS_1.0.xml.sigstore.json
LFS_1.0.json.sigstore.json
```

L'étape de téléversement liste les quatre : les deux versions et leurs
deux paquets. Une liste vide de fichiers manquants veut dire que `sign`
signera les deux : s'il en manquait un, il n'en signerait aucun, et
dirait lequel il ne trouve pas.

#### Exercice 4 (O4)

La première nuit, la tâche a téléchargé le fichier, mais pas son paquet :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
File not found: LFS_1.0.xml.sigstore.json
```

Téléchargez aussi `LFS_1.0.xml.sigstore.json`, à côté du fichier.

- `Could not check ...` : la tâche n'a pas pu joindre
  Sigstore. Le fichier n'a pas été vérifié. Ne le chargez pas ;
  réessayez quand le réseau est rétabli.
- `Bundle message digest mismatch` : le fichier n'est pas celui que
  l'office a signé. Ne le chargez pas, et prévenez l'office.

Dans les deux cas, la commande se termine avec le code 1 : la tâche
s'arrête donc avant de charger le fichier.

### Quiz

#### Question 1 (O1) : Le portail affiche le SHA-256 de `LFS_1.0.xml` à côté du lien de téléchargement. Que prouve cette empreinte à elle seule ?

**B.** N'importe qui peut calculer une empreinte, y compris quelqu'un
qui a modifié le fichier et l'empreinte affichée à côté. Seule une
signature lie les octets à une identité.

#### Question 2 (O1) : Que prouve une signature Sigstore, et qu'un identifiant de contenu ne prouve pas ?

**C.** Un identifiant de contenu nomme un contenu : n'importe qui peut
le calculer. Une signature ne peut être faite que par l'identité qui
signe, et le journal de transparence enregistre quand. La
reconstruction (D), c'est ce que vérifient le magasin et la lignée du
module 10.

#### Question 3 (O2) : Vous signez `LFS_1.0.xml`, puis vous convertissez de nouveau en ligne de commande, sans `--canonical`, vers le même nom de fichier, et vous le publiez. Que se passe-t-il quand un partenaire le vérifie ?

**B.** Une signature couvre des octets, par leur empreinte SHA-256. Le
fichier indenté a le même contenu, mais d'autres octets. Signez en
dernier, et publiez le fichier que vous avez signé.

#### Question 4 (O3) : Quels fichiers écrit `ddi2sdmx sign LFS_1.0.xml LFS_1.0.json` ?

**C.** Chaque fichier reçoit un paquet à côté de lui, qui porte son nom
suivi de `.sigstore.json`. Le journal contient aussi une entrée, mais
le partenaire a besoin du paquet pour vérifier le fichier.

#### Question 5 (O3) : Où `ddi2sdmx sign` prend-il l'identité avec laquelle il signe ?

**C.** Il n'y a pas de clé à garder : le jeton d'identité est échangé
contre un certificat de courte durée. `ddi2sdmx` n'ouvre pas de
navigateur ; définissez le jeton dans l'environnement, jamais sur la
ligne de commande ni dans un fichier.

#### Question 6 (O4) : Pourquoi `verify-signature` exige-t-il `--identity` et `--issuer` ?

**B.** Un faussaire peut signer un fichier falsifié avec sa propre
identité, et cette signature est valide. Seule la vérification de
l'identité que vous attendez, venant de l'émetteur que vous attendez,
le détecte.

#### Question 7 (O4) : `verify-signature` affiche `Could not check LFS_1.0.xml: Sigstore's trust root could not be fetched, and checking needs the network (Failed to refresh TUF metadata).` Qu'en concluez-vous ?

**C.** La racine de confiance n'a pas pu être téléchargée : c'est un
problème de réseau, pas un verdict sur le fichier. Un verdict commence
par `does not hold` : un fichier modifié donne
`Bundle message digest mismatch`, un autre signataire
`Certificate's SANs do not match`. Un paquet manquant donne
`File not found`.
