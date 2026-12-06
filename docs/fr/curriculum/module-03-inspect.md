---
description: >-
  Module 3 du cours ddi2sdmx : regarder dans un fichier DDI-L avec inspect,
  lire ses vagues et ses composantes, et faire de même en Python.
---

# Module 3 : Regarder dans un fichier DDI

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Lister les vagues et les composantes SDMX d'un fichier DDI-L avec
      `ddi2sdmx inspect`.
    - **O2.** Lire la ligne d'une composante : son rôle, son nom, son type, son
      nombre de codes, ses variables fusionnées et son libellé.
    - **O3.** Afficher les libellés dans une autre langue avec `--lang`, et
      obtenir le même rapport en JSON avec `--json`.
    - **O4.** Inspecter un fichier en Python avec `inspect_file()`, et lister
      les dimensions candidates.

**Prérequis :** [Module 2](module-02-install.md)

**Durée :** 30 min en autonomie / 40 min avec instructeur.

**Nouveau dans ce module :** `ddi2sdmx inspect`, `--lang`, `--json`,
`inspect_file()`, `Inspection`, `ComponentInfo`

---

## 1. Pourquoi regarder d'abord

Un fichier DDI-L venu d'une équipe d'enquête peut contenir des centaines de
variables et plusieurs vagues. Si vous le convertissez à l'aveugle, chaque
variable codée devient une dimension de la DSD : du SDMX correct, mais pas le
tableau que l'on veut publier.

`inspect` montre ce qu'une conversion ferait du fichier, avant que vous le
convertissiez. Ce qu'il montre vous sert à choisir les dimensions (module 4) et
la vague (module 6).

---

## 2. Inspecter un fichier

Travaillez dans le dossier du cours créé au [module 2](module-02-install.md) :

```console
$ ddi2sdmx inspect LFS.xml
File      : LFS.xml (DDI-L 3.3)
Agency    : ie.cso
Variables : 5

Waves (1) — use with --physical-instance
  ID                                        VARS  LABEL
  PI_LFS_2020                                  5  Ireland Labour Force Survey 2020

Components (5, 4 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       Employment Status            Code         3      1  Employment Status
  dim       Sex                          Code         2      1  Sex
  attr      Age                          Numeric      -      1  Age
  dim       Region                       Code         8      1  Region
  dim       Education Level              Code         5      1  Education Level
```

Le rapport a trois parties :

- **Le fichier :** son format et sa version (DDI-L 3.3), l'organisme qui en est
  propriétaire et son nombre de variables.
- **Les vagues :** chaque vague (PhysicalInstance), avec son ID, le nombre de
  variables qu'elle contient et son titre. Ce fichier en a une seule.
- **Les composantes :** une ligne par dimension ou attribut SDMX qu'une
  conversion par défaut écrirait.

`inspect` lit aussi les fichiers DDI-Codebook 2.5 et 2.6 ; la première ligne
indique alors `DDI-Codebook`, et un fichier qui contient des tableaux agrégés
(`nCube`) obtient une liste *Aggregate tables*, à utiliser avec `--ncube`.

---

## 3. Lire la ligne d'une composante

Chaque colonne du tableau des composantes vous apprend quelque chose :

| Colonne | Signification | `Region` |
| --- | --- | --- |
| ROLE | Ce qu'une conversion par défaut en fait : `dim` (dimension), `attr` (attribut) ou `time` (la dimension temporelle) | `dim` |
| NAME | Le nom de la variable DDI-L : c'est lui que prend `--dimension` | `Region` |
| TYPE | `Code` pour une variable codée ; sinon `Numeric`, `Text` ou `DateTime` | `Code` |
| CODES | Le nombre de codes de sa liste de codes | 8 |
| MERGED | Le nombre de variables DDI-L fusionnées en cette seule composante | 1 |
| LABEL | Le libellé de la variable, dans la langue choisie | `Region` |

Par défaut, chaque variable codée est une dimension. C'est un point de départ,
pas une recommandation : ici, la clé par défaut aurait quatre dimensions et
3 × 2 × 8 × 5 = 240 cellules par période.

**MERGED** dépasse 1 quand un fichier contient plusieurs fois la même variable,
par exemple une fois par vague, avec un ID différent. `ddi2sdmx` l'écrit une
seule fois.

Une variable que le fichier marque comme temporelle (`isTemporal` en DDI-L,
`temporal="Y"` en DDI-Codebook) est listée en premier, avec le rôle `time` :
elle devient `TIME_PERIOD`.

---

## 4. Autres langues et JSON

Les libellés de `Survey_series.xml` sont en anglais et en français. `--lang`
choisit la langue des libellés affichés :

```console
$ ddi2sdmx inspect Survey_series.xml --lang fr
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 3

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Enquête 2024
  pi-2025                                      2  Enquête 2025

Components (3, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sexe de la personne
  attr      INCOME                       Numeric      -      1  Revenu total
  dim       REGION                       Code         2      1  Région
```

Sans `--lang`, `inspect` utilise la première langue qu'il trouve. La colonne
NAME ne change pas : les noms ne sont pas traduits.

Pour un script, `--json` affiche le même rapport en JSON :

```console
$ ddi2sdmx inspect LFS.xml --json
{
  "path": "LFS.xml",
  "ddi_version": "3.3",
  "agency": "ie.cso",
  "n_variables": 5,
...
}
```

---

## 5. Inspecter en Python

`inspect_file()` renvoie le même rapport sous forme d'objets Python :

```python
from ddi2sdmx.inspection import inspect_file

info = inspect_file("LFS.xml")
print(info.ddi_version, info.agency, info.n_variables)
for c in info.components:
    print(c.role, c.id, c.n_codes)
```

Sortie attendue :

```text
3.3 ie.cso 5
dimension EMPLOYMENT_STATUS 3
dimension SEX 2
attribute AGE 0
dimension REGION 8
dimension EDUCATION_LEVEL 5
```

Chaque composante est un `ComponentInfo` : `id` est l'ID SDMX que la
conversion écrirait, et `name` le nom DDI-L. Demandez les dimensions
candidates :

```python
print([c.name for c in info.components if c.role == "dimension"])
```

Sortie attendue :

```text
['Employment Status', 'Sex', 'Region', 'Education Level']
```

La [référence de l'API de lecture](../reference/api/reading.md) liste chaque
champ.

---

## Exercices

!!! example "Scénario"
    Une équipe d'enquête vous envoie deux fichiers DDI-L et vous demande quels
    tableaux vous pourriez publier à partir de ces fichiers. Avant de promettre
    quoi que ce soit, vous regardez dedans.

**Exercice 1 (O1, O2).** Inspectez `Survey_series.xml`. Combien de vagues
a-t-il, et combien de variables chacune contient-elle ? Quelle variable ne
serait pas une dimension dans une conversion par défaut, et pourquoi ?

??? success "Réponse"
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

**Exercice 2 (O2).** Dans `LFS.xml`, combien de codes a le niveau de
scolarité, et quel est son ID SDMX ? Si vous ne gardiez que `Sex` et `Region`
comme dimensions, combien de cellules la clé aurait-elle par période ?

??? success "Réponse"
    Cinq codes, d'après la colonne CODES. Son ID SDMX est `EDUCATION_LEVEL` :
    le nom, en majuscules, avec un trait de soulignement à la place de
    l'espace (`inspect --json` l'affiche sous `"id"`). Le sexe et la région
    donnent 2 × 8 = 16 cellules.

**Exercice 3 (O3).** Obtenez les libellés français de `Survey_series.xml` en
JSON. Quel est le libellé de la vague de 2025 ?

??? success "Réponse"
    ```console
    $ ddi2sdmx inspect Survey_series.xml --lang fr --json
    {
    ...
          "label": "Enquête 2025",
    ...
    }
    ```

    « Enquête 2025 ».

**Exercice 4 (O4).** Avec `inspect_file()`, affichez les IDs des vagues de
`Survey_series.xml` et les noms de ses variables codées.

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Quelle commande affiche les vagues de `survey.xml` ?"
    **A.** `ddi2sdmx convert --physical survey.xml`

    **B.** `ddi2sdmx inspect survey.xml`

    **C.** `ddi2sdmx demo survey.xml`

    **D.** `ddi2sdmx waves survey.xml`

    ??? success "Réponse"
        **B.** `inspect` liste les vagues et les composantes, et n'écrit
        rien.

???+ question "Question 2 (O2) : La ligne d'une composante indique `attr  Age  Numeric  -  1  Age`. Pourquoi est-ce un attribut ?"
    **A.** Son nom est trop court.

    **B.** Elle n'a pas de liste de codes : par défaut, seules les variables
    codées sont des dimensions.

    **C.** Elle n'apparaît que dans une seule vague.

    **D.** Les âges ne peuvent pas être des dimensions en SDMX.

    ??? success "Réponse"
        **B.** Les variables non codées deviennent des attributs. Vous pouvez
        quand même choisir n'importe quelle variable codée comme dimension,
        ou la laisser comme attribut.

???+ question "Question 3 (O2) : Que vous apprend une valeur MERGED de 2 ?"
    **A.** La variable a deux codes.

    **B.** Deux variables DDI-L ont été fusionnées en cette seule composante.

    **C.** La variable est en deux langues.

    **D.** La conversion va échouer.

    ??? success "Réponse"
        **B.** Le fichier contient deux fois la même variable, par exemple une
        fois par vague. `ddi2sdmx` l'écrit une seule fois.

???+ question "Question 4 (O3) : Vous lancez `inspect --lang fr` sur un fichier aux libellés français. Qu'est-ce qui change dans la colonne NAME ?"
    **A.** Les noms sont traduits.

    **B.** Rien : les noms ne sont pas traduits, seulement les libellés.

    **C.** Les noms sont écrits en majuscules.

    **D.** La colonne disparaît.

    ??? success "Réponse"
        **B.** NAME est le nom de la variable, celui que prend `--dimension` ;
        LABEL est dans la langue choisie.

???+ question "Question 5 (O4) : Quelle ligne liste les IDs SDMX des dimensions candidates ?"
    **A.** `[c.id for c in info.components if c.role == "dimension"]`

    **B.** `[c.name for c in info.waves]`

    **C.** `info.dimensions`

    **D.** `[c.label for c in info.components]`

    ??? success "Réponse"
        **A.** `id` est l'ID SDMX, `name` le nom DDI-L, et `role` dit ce
        qu'une conversion par défaut fait de la composante.

---

## Faites le point

- [ ] Je peux lister les vagues et les composantes d'un fichier DDI-L avec
  `ddi2sdmx inspect`. (O1)
- [ ] Je peux lire le rôle, le nom, le type, les codes, le nombre de variables
  fusionnées et le libellé d'une composante. (O2)
- [ ] Je peux afficher les libellés dans une autre langue avec `--lang` et
  obtenir du JSON avec `--json`. (O3)
- [ ] Je peux appeler `inspect_file()` et lister les dimensions candidates. (O4)

---

!!! tip "Notes pour l'instructeur"
    - **Rendez le défaut visible.** Multipliez à voix haute les CODES des
      quatre dimensions par défaut (240 cellules pour un seul trimestre). Cela
      explique, avant le module 4, pourquoi le choix des dimensions compte.
    - **Confusion fréquente :** NAME et ID. `inspect` affiche le NAME DDI-L,
      que prend `--dimension` ; l'ID SDMX (`EMPLOYMENT_STATUS`) apparaît dans
      `--json`, en Python et dans le fichier converti. Les deux fonctionnent
      avec `--dimension`.
    - **Erreur fréquente :** des apprenants lancent `inspect` depuis un autre
      dossier et obtiennent « File not found ». Vérifiez que tout le monde est
      dans le dossier du cours.
    - **Activité d'enrichissement :** les plus rapides peuvent inspecter un
      fichier DDI de leur propre organisme, s'ils en ont un, et compter ses
      variables codées.
