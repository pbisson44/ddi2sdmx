---
description: >-
  Module 13 du cours ddi2sdmx : indexer de nombreux fichiers DDI, trouver des
  variables, des codes et des questions en anglais ou en français, suivre leurs
  liens, et indiquer au classement quel résultat était le bon.
---

# Module 13 : Trouver des variables, des codes et des concepts

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Indexer plusieurs fichiers DDI avec `ddi2sdmx search --file`,
      garder l'index dans un fichier avec `--db`, et lire une ligne de
      résultat : le score, le type, le nom, le libellé et la clé.
    - **O2.** Trouver des variables, des codes et des questions en anglais ou
      en français, avec ou sans accents et malgré les fautes de frappe, et
      restreindre les résultats avec `--kind`, `--limit` et `--json`.
    - **O3.** Afficher ce à quoi un élément est lié (sa liste de codes, sa
      question, ses vagues ou ses codes) avec `--related`, et le dessiner avec
      `--dot`.
    - **O4.** Indiquer au classement quel résultat était le bon avec `--chose`
      et `--train`, et dire pourquoi un seul choix peut changer d'autres
      recherches.
    - **O5.** Chercher, développer une requête et suivre des liens en Python
      avec `Catalog`.

**Prérequis :** [Module 3](module-03-inspect.md)

**Durée :** 20 min en autonomie / 30 min avec instructeur.

Ce module est facultatif : suivez-le si vous cherchez des variables, des
listes de codes ou des questions dans de nombreux fichiers DDI, par exemple
pour trouver la variable et la liste de codes qu'utilisent déjà d'autres
enquêtes avant d'en créer une nouvelle.

**Nouveau dans ce module :** `ddi2sdmx search`, `--file`, `--db`, `--kind`,
`--limit`, `--json`, `--related`, `--dot`, `--chose`, `--train`,
`--vectors`, `Catalog`, `Catalog.search()`, `Catalog.expand()`,
`Catalog.neighbours()`

---

## 1. Un seul index pour de nombreux fichiers

Un bureau de statistique garde les fichiers DDI de chaque enquête et de chaque
vague. Avant de créer une liste de codes pour le sexe ou la région, vous voulez
celle que votre bureau publie déjà. `inspect` ([Module 3](module-03-inspect.md))
montre un fichier à la fois ; `search` cherche dans plusieurs à la fois.

`search` construit d'abord un **index** : la liste de chaque variable, liste de
codes, code, concept et question des fichiers, avec leurs libellés, prête pour
la recherche. Donnez chaque fichier avec `--file`, et le fichier d'index avec
`--db` pour le garder en vue des recherches suivantes. Travaillez dans le
dossier du cours :

```console
$ ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --db catalog.db
Indexed 27 items from LFS.xml.
Indexed 3 items from Ireland_LabourSurvey.xml.
Indexed 9 items from Survey_series.xml.
```

Sans mots à chercher, la commande ne fait qu'indexer. Le compte est bon :

- `LFS.xml` : 5 variables, 4 listes de codes et 18 codes ;
- `Ireland_LabourSurvey.xml` : 3 questions ;
- `Survey_series.xml` : 3 variables, 2 listes de codes et 4 codes.

Les vagues sont gardées aussi, pour les liens de la section 5, mais elles ne
sont pas comptées, et la recherche ne les renvoie pas.

`catalog.db` est un fichier SQLite. Les commandes suivantes le lisent avec
`--db catalog.db` et n'ont pas besoin de `--file`. Sans `--db`, l'index reste
en mémoire et disparaît à la fin de la commande. Indexer de nouveau un fichier
remplace ses éléments : relancez donc la même commande quand une équipe
d'enquête envoie une nouvelle version.

Chaque élément est rangé sous le nom de son fichier, sans le dossier. Un
fichier nommé `survey.xml` venant d'un autre dossier remplace les éléments du
premier, et la commande vous en avertit en nommant les deux dossiers. Donnez à
chaque fichier son propre nom pour garder les deux.

---

## 2. Lire un résultat

Donnez les mots à chercher après `search` :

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

Les deux fichiers ont une variable et une liste de codes pour le sexe, et le
questionnaire a la question. Chaque ligne a cinq parties :

| Partie | Signification | Première ligne |
| --- | --- | --- |
| Score | La qualité de la correspondance ; plus il est élevé, mieux c'est | 7.26 |
| Type | `variable`, `codelist`, `code`, `concept` ou `question` | `variable` |
| Nom | Le nom de la variable, l'ID de la liste de codes, la valeur du code ou l'ID de la question | `SEX` |
| Libellé | Son libellé, ou le texte d'une question | `Sex of person` |
| Clé | `file:kind:ID`, entre crochets : c'est elle que prennent `--related` et `--chose` | `Survey_series.xml:variable:v-sex` |

L'ID d'un code est fait de sa liste de codes et de sa valeur :
`LFS.xml:code:CL_SEX/2` est le code `2` de `CL_SEX`.

Une recherche lit les noms, les libellés et d'autres textes, comme le texte
d'une question ou le libellé de la liste de codes d'un code, et ce sont les
noms qui comptent le plus. C'est pourquoi `sex` trouve `Male` et `Female` :
leur liste de codes a le libellé `Sex`. Un score ne fait que classer les
résultats d'une seule recherche. Il change quand vous ajoutez des fichiers : ne
comparez donc pas les scores de deux recherches.
[Rechercher dans vos métadonnées](../guide/search.md) résume ce que fait
l'index.

---

## 3. Anglais, français et fautes de frappe

Une recherche ne tient compte ni de la casse ni des accents, et elle comprend
un peu de français, même dans un fichier dont les libellés sont en anglais
seulement. `LFS.xml` n'a pas de français, et pourtant :

```console
$ ddi2sdmx search sexe --db catalog.db
  5.82  codelist  cl-sex               Sex  [Survey_series.xml:codelist:cl-sex]
  5.38  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
  5.27  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
  5.03  codelist  CL_SEX               Sex  [LFS.xml:codelist:CL_SEX]
...
```

Rien n'a été traduit par un modèle. L'index apprend des paires de mots à partir
des éléments que vos fichiers décrivent dans les deux langues. Dans
`Survey_series.xml`, deux éléments ont `Sex` dans leur libellé anglais et
`Sexe` dans leur libellé français (la variable et sa liste de codes) : l'index
a donc appris que `sexe` va avec `sex`, et trouve aussi les libellés en anglais
seulement de `LFS.xml`.

Un seul élément ne suffit pas pour apprendre une paire :

```console
$ ddi2sdmx search femme --db catalog.db
  5.66  code      2                    Female  [Survey_series.xml:code:cl-sex/2]
```

Un seul élément a les libellés `Female` et `Femme` : l'index ne les a donc pas
associés. `femme` trouve le code qui a le libellé français, mais pas le
`Female` anglais de `LFS.xml`. Plus vous indexez de fichiers bilingues, plus
l'index apprend de paires.

Les accents ne comptent pas : `région` et `region` donnent les mêmes résultats.
Un mot qui n'est pas dans l'index est associé aux mots les plus proches qui y
sont :

```console
$ ddi2sdmx search employmnet --db catalog.db
  5.06  code      1                    Employed  [LFS.xml:code:CL_EMPSTAT/1]
  5.05  variable  Employment Status    Employment Status  [LFS.xml:variable:V_EMPSTAT]
  4.97  code      2                    Unemployed  [LFS.xml:code:CL_EMPSTAT/2]
  4.92  codelist  CL_EMPSTAT           Employment Status  [LFS.xml:codelist:CL_EMPSTAT]
  4.16  code      3                    Inactive  [LFS.xml:code:CL_EMPSTAT/3]
  3.97  question  Q_EMPSTAT            What is your current employment status? Are you employed, unemployed and looking for work, or not in the labour force?  [Ireland_LabourSurvey.xml:question:Q_EMPSTAT]
```

Les mots de moins de quatre lettres ne sont pas corrigés : écrivez `sex`
correctement. Avec l'extra `search` ([Module 2](module-02-install.md)), les
graphies proches viennent de rapidfuzz ; sans lui, du module `difflib` de
Python, plus lent sur un gros index et qui peut retenir des mots légèrement
différents.

La recherche porte aussi sur le texte des questions : vous pouvez donc chercher
les mots qu'a entendus un répondant :

```console
$ ddi2sdmx search "how old" --db catalog.db
  5.25  question  Q_AGE                How old are you? Please give your age in completed years.  [Ireland_LabourSurvey.xml:question:Q_AGE]
```

---

## 4. Restreindre les résultats

Dans les fichiers d'un bureau, `region` peut renvoyer des centaines de codes.
`--kind` ne garde qu'un type d'élément ; répétez l'option pour en garder
plusieurs :

```console
$ ddi2sdmx search region --db catalog.db --kind variable
  6.70  variable  REGION               Region  [Survey_series.xml:variable:v-region]
  6.69  variable  Region               Region  [LFS.xml:variable:V_REGION]
```

`--limit` fixe le nombre de résultats affichés, 10 par défaut :

```console
$ ddi2sdmx search region --db catalog.db --kind code --limit 3
  3.91  code      01                   Border  [LFS.xml:code:CL_REGION/01]
  3.91  code      02                   Dublin  [LFS.xml:code:CL_REGION/02]
  3.89  code      04                   Midland  [LFS.xml:code:CL_REGION/04]
```

Les fichiers du cours n'ont pas de concepts (pas de schéma de concepts),
donc :

```console
$ ddi2sdmx search sex --db catalog.db --kind concept
No match.
```

Dans un fichier qui en a, la recherche porte sur le nom, le libellé et la
description de chaque concept, comme pour le reste.

Pour un script, `--json` affiche les résultats sous forme de liste :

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

L'absence de résultat n'est pas une erreur : le code de sortie est 0 dans les
deux cas. Avec `--json`, un script distingue les deux cas par la liste vide :

```console
$ ddi2sdmx search salary --db catalog.db --json
[]
```

La [référence de la ligne de commande](../reference/cli.md#ddi2sdmx-search)
liste chaque option de `search`.

---

## 5. Ce à quoi un élément est lié

Vous avez trouvé une variable. Quelle liste de codes utilise-t-elle, de quelle
question vient-elle, et dans quelles vagues se trouve-t-elle ? `--related`
prend une clé, copiée entre les crochets d'un résultat, et liste les éléments
auxquels elle est liée :

```console
$ ddi2sdmx search --db catalog.db --related LFS.xml:variable:V_SEX
-> codelist    LFS.xml:codelist:CL_SEX
-> question    Ireland_LabourSurvey.xml:question:Q_SEX
-> wave        LFS.xml:wave:PI_LFS_2020
```

Chaque ligne a un sens, le type de lien, et la clé de l'autre élément. `->` se
lit « a » : la variable a la liste de codes `CL_SEX`. `<-` se lit « est ... de »
(`of`) : sur la liste de codes, `<- codelist of` nomme une variable dont elle
est la liste de codes.
La variable du sexe de `LFS.xml` utilise `CL_SEX`, vient de la question
`Q_SEX`, et se trouve dans l'unique vague, `PI_LFS_2020`.

La question elle-même est dans `Ireland_LabourSurvey.xml`. `LFS.xml` nomme
`Q_SEX` sans la contenir : le lien va donc à la question de cet ID dans l'autre
fichier indexé. Il fonctionne dans les deux sens : `--related` sur la question
montre la variable qui pointe vers elle :

```console
$ ddi2sdmx search --db catalog.db --related Ireland_LabourSurvey.xml:question:Q_SEX
<- question of LFS.xml:variable:V_SEX
```

Quand aucun fichier indexé ne contient la cible, le lien garde la clé qu'il a
reçue, qui commence par le fichier de la variable. Indexez aussi le
questionnaire, et le lien trouve la question.

Une liste de codes pointe vers ses codes, et les lignes `<-` montrent les
variables de son fichier qui l'utilisent :

```console
$ ddi2sdmx search --db catalog.db --related LFS.xml:codelist:CL_SEX
-> code        LFS.xml:code:CL_SEX/1
-> code        LFS.xml:code:CL_SEX/2
<- codelist of LFS.xml:variable:V_SEX
```

Une clé absente de l'index arrête la commande sur une erreur. Copiez-la en
entier, nom de fichier compris, sans les crochets :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx search --db catalog.db --related "[LFS.xml:codelist:CL_SEX]"
No item [LFS.xml:codelist:CL_SEX] in the index. Keys look like FILE:KIND:ID; search first and copy one from the brackets at the end of a result.
```

`--dot` affiche les mêmes liens sous forme de graphe Graphviz, à dessiner ou à
coller dans un rapport :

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

Enregistrez-le dans un fichier et dessinez-le avec le programme `dot` de
Graphviz :

```bash
ddi2sdmx search --db catalog.db --related Survey_series.xml:variable:v-sex --dot > v-sex.dot
```

<!-- docs-test: skip needs Graphviz, which the tests do not install -->

```bash
dot -Tsvg v-sex.dot -o v-sex.svg
```

Une fois dessiné, le graphe montre que la variable du sexe est dans les deux
vagues de la série :

```mermaid
flowchart LR
    V["variable:v-sex<br>Sex of person"] -->|codelist| C["codelist:cl-sex<br>Sex"]
    V -->|wave| W1["wave:pi-2024<br>Survey 2024"]
    V -->|wave| W2["wave:pi-2025<br>Survey 2025"]
```

Pour réutiliser dans votre propre conversion la liste de codes trouvée, voyez
le [Module 7](module-07-reuse.md).

---

## 6. Entraîner le classement

Le score additionne six indices, chacun avec un poids : la qualité de la
correspondance des mots (`bm25`), la part des mots de la requête qui sont
trouvés (`coverage`), si la requête est le nom exact de l'élément (`name`), la
proximité de l'orthographe (`fuzzy`), la similarité vectorielle (`vector`,
avec `--vectors`), et une constante (`bias`). Les poids par défaut sont un
point de départ raisonnable. Quand votre équipe choisit sans cesse un résultat
qui n'est pas le premier, enregistrez ce choix avec `--chose`, et ajustez les
poids aux choix avec `--train`.

Les poids sont gardés dans le fichier d'index : l'entraînement change donc
l'ordre pour tous ceux qui l'utilisent. Essayez-le sur un index à part :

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

`--train` a refait la recherche `sex`, avec les poids par défaut, et a appris
de 8 paires : la variable choisie contre chacun des 8 autres résultats. La
variable de `LFS.xml` est maintenant la première : son libellé, `Sex`, est le
mot exact de la requête et plus proche par l'orthographe que `Sex of person` ;
les poids se fient donc maintenant plus au nom exact (`name`) et à
l'orthographe (`fuzzy`), et moins à la fréquence des mots (`bm25`). Un poids
peut passer sous zéro ; seul l'ordre des résultats compte. `coverage` et
`vector` ont gardé leur valeur par défaut : chaque résultat contenait l'unique
mot de la requête, et il n'y avait pas de vecteurs ; ils ne départageaient
donc en rien les résultats. Chaque `--train` repart des poids par défaut et
reste près d'eux : entraîner deux fois sur les mêmes choix donne les mêmes
poids.

Les six poids s'appliquent à chaque requête : un seul choix peut donc
bouleverser d'autres recherches. Comparez `employment` sur l'index aux poids
par défaut et sur l'index entraîné :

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

La variable `Employment Status` devait son rang à la fréquence des mots, à
laquelle le choix pour `sex` a appris à l'index à moins se fier : elle est
sortie des trois premiers. L'entraînement apprend combien compte chaque indice,
pour toutes les requêtes ; il ne garde pas une réponse par requête. Enregistrez
les choix au fil des recherches, sur de nombreuses requêtes différentes, et
entraînez quand vous en avez un bon nombre.

`--vectors` ajoute l'indice `vector` : il compare l'orthographe de la requête
au texte de chaque élément, par groupes de trois lettres, sans modèle et sans
rien à télécharger. Donnez l'option à l'indexation et à la recherche ; un index
construit sans elle n'a pas de vecteurs. En une seule commande, les deux se
font à la fois :

```console
$ ddi2sdmx search sex --vectors --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --limit 2
Indexed 27 items from LFS.xml.
Indexed 3 items from Ireland_LabourSurvey.xml.
Indexed 9 items from Survey_series.xml.
  9.08  variable  Sex                  Sex  [LFS.xml:variable:V_SEX]
  8.81  variable  SEX                  Sex of person  [Survey_series.xml:variable:v-sex]
```

Comparez avec la section 2 : la variable qui a pour seul libellé `Sex` arrive
maintenant en tête.

---

## 7. Chercher en Python

La commande repose sur `Catalog`, que vous pouvez utiliser dans un script, par
exemple pour vérifier une liste de noms de variables dans l'index du bureau.
Ouvrez le fichier d'index, et fermez-le à la fin avec un bloc `with` :

```python
from ddi2sdmx.search.engine import Catalog

with Catalog("catalog.db") as catalog:
    for hit in catalog.search("sexe", limit=4, kinds=["variable", "codelist"]):
        print(f"{hit.score:.2f} {hit.kind} {hit.name} {hit.file}")
```

Sortie attendue :

```text
5.82 codelist cl-sex Survey_series.xml
5.38 variable SEX Survey_series.xml
5.27 variable Sex LFS.xml
5.03 codelist CL_SEX LFS.xml
```

Chaque résultat est un `Hit`, avec les parties d'une ligne de résultat
(`score`, `kind`, `name`, `label`, `key`) et le fichier d'où il vient,
`file`. `expand()` montre à quels autres mots correspond aussi chaque mot de la
requête : les graphies proches et les traductions apprises. `neighbours()`
donne les liens de `--related` :

```python
with Catalog("catalog.db") as catalog:
    print(catalog.expand("sexe femme employmnet"))
    for direction, kind, key in catalog.neighbours("Survey_series.xml:variable:v-sex"):
        print(direction, kind, key)
```

Sortie attendue :

```text
{'sexe': ['sex'], 'femme': [], 'employmnet': ['employment']}
out codelist Survey_series.xml:codelist:cl-sex
out wave Survey_series.xml:wave:pi-2024
out wave Survey_series.xml:wave:pi-2025
```

`Catalog()` sans fichier garde l'index en mémoire, et `add_file()` indexe un
fichier et renvoie le nombre d'éléments ajoutés :

```python
with Catalog() as catalog:
    print(catalog.add_file("Survey_series.xml"))
    print(catalog.search("revenu")[0].key)
```

Sortie attendue :

```text
9
Survey_series.xml:variable:v-income
```

La [référence de la recherche](../reference/api/search.md) liste chaque
méthode, dont `record_choice()`, `train()` et `to_dot()`, ainsi que
`MetadataIndex`, un index plus ancien d'un fichier DDI et de son
questionnaire, gardé en mémoire.

---

## Exercices

!!! example "Scénario"
    Votre bureau conçoit une nouvelle enquête. Son équipe vous demande quelles
    variables et quelles listes de codes pour le sexe et la région le bureau
    utilise déjà, et dans quelles vagues, pour que la nouvelle enquête les
    réutilise au lieu d'en créer de nouvelles. Certains membres de l'équipe
    cherchent en français, et d'autres tapent vite.

**Exercice 1 (O1, O2).** Indexez les trois fichiers du cours dans `office.db`.
Trouvez ensuite les variables sur le sexe avec le mot français `sexe`, et
seulement des variables. Quels fichiers en ont une, et quelles sont leurs
clés ?

??? success "Réponse"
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

**Exercice 2 (O2, O3).** Un collègue tape `regoin`. Trouvez avec ce mot les
listes de codes des régions dans `office.db`. Listez les codes de celle de
`Survey_series.xml`, et dites dans quelles vagues se trouve sa variable.

??? success "Réponse"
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

**Exercice 3 (O4).** L'équipe cherche `employment` et veut toujours la
variable, pas un code. Dans `office.db`, enregistrez ce choix, entraînez, et
vérifiez les trois premiers résultats. Qu'est devenu le code `Employed` ?

??? success "Réponse"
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

**Exercice 4 (O5).** En Python, avec `office.db`, affichez la clé de chaque
variable qui correspond à `sex`, et les vagues où elle se trouve.

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Vous lancez `ddi2sdmx search sex` sans `--file` ni `--db`, et la commande s'arrête sur `Nothing to search`. Pourquoi ?"
    **A.** Aucun des fichiers du dossier n'a de variable du sexe.

    **B.** Il n'y a pas d'index : sans `--db`, il serait en mémoire, et aucun
    fichier n'a été donné pour le remplir.

    **C.** Il faut ajouter `--kind variable`.

    **D.** L'extra `search` n'est pas installé.

    ??? success "Réponse"
        **B.** `search` ne cherche que dans son index. Donnez les fichiers avec
        `--file`, ou un index construit plus tôt avec `--db`.

???+ question "Question 2 (O1) : Que désigne la clé `LFS.xml:code:CL_SEX/2` ?"
    **A.** La deuxième variable de `LFS.xml`.

    **B.** Le code `2` de la liste de codes `CL_SEX`, dans `LFS.xml`.

    **C.** La ligne 2 de `LFS.xml`.

    **D.** Le deuxième résultat de la dernière recherche.

    ??? success "Réponse"
        **B.** Une clé s'écrit `file:kind:ID`, et l'ID d'un code est fait de
        sa liste de codes et de sa valeur.

???+ question "Question 3 (O2) : `sexe` trouve la variable du sexe de `LFS.xml`, en anglais seulement, mais `femme` ne trouve pas son code `Female`. Pourquoi ?"
    **A.** `femme` est mal écrit.

    **B.** L'index n'apprend une paire de mots qu'à partir d'au moins deux
    éléments qui ont des libellés dans les deux langues : `Sex`/`Sexe` en
    décrit deux, `Female`/`Femme` un seul.

    **C.** Les codes ne sont jamais cherchés en français.

    **D.** `LFS.xml` doit être indexé avec `--lang fr`.

    ??? success "Réponse"
        **B.** Aucun modèle ne traduit quoi que ce soit : les paires viennent
        de vos propres libellés bilingues. Indexez plus de fichiers bilingues,
        et l'index apprend plus de paires.

???+ question "Question 4 (O2) : Un script doit distinguer une recherche qui a des résultats d'une recherche qui n'en a pas. Que vérifie-t-il ?"
    **A.** Le code de sortie : 1 quand rien ne correspond.

    **B.** Avec `--json`, si la liste est vide (`[]`).

    **C.** Si `--limit 0` affiche quelque chose.

    **D.** L'erreur standard.

    ??? success "Réponse"
        **B.** L'absence de résultat n'est pas une erreur : le code de sortie
        est 0 dans les deux cas.

???+ question "Question 5 (O3) : `--related LFS.xml:codelist:CL_SEX` affiche `<- codelist of LFS.xml:variable:V_SEX`. Que vous apprend cette ligne ?"
    **A.** `CL_SEX` utilise la variable `V_SEX`.

    **B.** La variable `V_SEX` utilise la liste de codes `CL_SEX`.

    **C.** `V_SEX` est une liste de codes.

    **D.** `V_SEX` est dans un autre fichier.

    ??? success "Réponse"
        **B.** `<-` veut dire que l'autre élément pointe vers celui-ci, et
        `codelist of` dit comment : `CL_SEX` est la liste de codes de la
        variable `V_SEX`.

???+ question "Question 6 (O4) : Vous enregistrez un seul choix pour `sex` et vous entraînez. Pourquoi une recherche de `employment` donne-t-elle maintenant un autre ordre ?"
    **A.** L'entraînement a retiré des éléments de l'index.

    **B.** L'entraînement fixe combien compte chaque indice, et ces poids
    s'appliquent à chaque requête, pas seulement à `sex`.

    **C.** `--train` a indexé de nouveau les fichiers.

    **D.** Un choix enregistré expire après une recherche.

    ??? success "Réponse"
        **B.** L'entraînement ne garde pas une réponse par requête : il change
        les six poids qui classent chaque recherche. Enregistrez de nombreux
        choix, sur de nombreuses requêtes, avant d'entraîner. Entraîner de
        nouveau sur les mêmes choix donne les mêmes poids : chaque exécution
        repart des poids par défaut.

???+ question "Question 7 (O5) : Quelle méthode de `Catalog` montre à quels autres mots correspond aussi un mot de la requête ?"
    **A.** `search()`

    **B.** `neighbours()`

    **C.** `expand()`

    **D.** `train()`

    ??? success "Réponse"
        **C.** `expand()` donne chaque mot de la requête avec ses graphies
        proches et ses traductions apprises : `{'sexe': ['sex']}`.

---

## Faites le point

- [ ] Je peux indexer plusieurs fichiers DDI avec `--file`, garder l'index
  avec `--db`, et lire le score, le type, le nom, le libellé et la clé d'un
  résultat. (O1)
- [ ] Je peux chercher en anglais ou en français, malgré les fautes de frappe,
  et restreindre les résultats avec `--kind`, `--limit` et `--json`. (O2)
- [ ] Je peux afficher ce à quoi un élément est lié avec `--related`, et le
  dessiner avec `--dot`. (O3)
- [ ] Je peux enregistrer un choix avec `--chose`, entraîner avec `--train`, et
  dire pourquoi un seul choix peut changer d'autres recherches. (O4)
- [ ] Je peux chercher, développer une requête et suivre des liens avec
  `Catalog`. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Partez d'une vraie question.** Demandez au groupe quelle variable il
      cherche le plus souvent, puis cherchez-la en français dans les fichiers
      du cours. Un mot français qui trouve un libellé en anglais seulement
      montre tout de suite l'intérêt de l'index.
    - **Erreur fréquente :** les apprenants oublient `--db` à la deuxième
      commande, ou font une faute dans le nom du fichier d'index. La première
      s'arrête sur `Nothing to search`, la seconde sur `No index at` :
      renvoyez-les au fichier que la première commande a écrit.
    - **Erreur fréquente :** les apprenants copient une clé avec ses crochets,
      ou sans le nom du fichier. `--related` s'arrête alors sur
      `No item ... in the index`.
    - **Erreur fréquente :** les apprenants enregistrent un choix avec
      `--chose` et s'attendent à ce que l'ordre change aussitôt. Rien ne change
      avant `--train`.
    - **Erreur fréquente :** les apprenants comparent les scores de deux
      recherches. Les scores classent les résultats d'une seule recherche, et
      changent quand des fichiers sont ajoutés.
    - **Discussion :** qui, dans votre bureau, tiendrait à jour l'index
      partagé, et quand faudrait-il indexer de nouveau les fichiers ? Les
      choix enregistrés et les poids entraînés sont dans le fichier d'index :
      tous ceux qui l'utilisent les partagent donc.
    - **Activité d'approfondissement :** les plus rapides peuvent indexer un
      fichier DDI de leur propre bureau, avec `--vectors`, et y chercher les
      concepts avec `--kind concept`.
