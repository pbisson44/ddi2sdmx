---
description: >-
  Module 5 du cours ddi2sdmx : écrire une structure SDMX bilingue, choisir le
  format de sortie et garder une conversion dans un fichier de configuration.
---

# Module 5 : Langues, formats et fichiers de configuration

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Écrire une structure bilingue avec `--lang en --lang fr`, et dire
      ce qui arrive à un libellé qui n'a pas de français.
    - **O2.** Choisir le format de sortie avec `--format` : SDMX-ML 3.0,
      SDMX-ML 2.1 ou SDMX-JSON 2.0.
    - **O3.** Écrire un fichier de configuration de départ avec
      `inspect --write-config`, et le modifier.
    - **O4.** Lancer une conversion à partir d'un fichier de configuration avec
      `convert --config`, remplacer un paramètre en ligne de commande, et faire
      de même en Python avec `load_config()`.

**Prérequis :** [Module 4](module-04-first-conversion.md)

**Durée :** 30 min en autonomie / 45 min avec instructeur.

**Nouveau dans ce module :** `--lang`, `--format`, `--physical-instance` (un
premier aperçu), `inspect --write-config`, `convert --config`, `load_config()`

---

## 1. Deux langues dans une seule structure

Au Canada, en Belgique ou en Suisse, un tableau publié doit porter ses libellés
dans plus d'une langue. SDMX le permet : chaque nom porte une étiquette de
langue, et une liste de codes peut nommer ses codes en anglais et en français,
côte à côte.

`Survey_series.xml` a ses libellés dans les deux langues. Donnez `--lang` une
fois par langue ; la première est la langue principale :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --lang en --lang fr --agency EXAMPLE \
    --output-sdmx series_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

`--physical-instance pi-2025` choisit l'une des deux vagues du fichier : sans
cette option, `ddi2sdmx` met les deux vagues dans une seule structure et vous
avertit. Le module 6 porte sur les vagues.

Chaque liste de codes et chaque code ont maintenant deux noms :

<!-- docs-test: excerpt series_DSD.xml -->

```xml
<str:Codelist id="CL_SEX" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Sex</com:Name>
  <com:Name xml:lang="fr">Sexe</com:Name>
  <str:Code id="1">
    <com:Name xml:lang="en">Male</com:Name>
    <com:Name xml:lang="fr">Homme</com:Name>
  </str:Code>
  ...
</str:Codelist>
```

---

## 2. Quand un libellé n'a pas de traduction

`LFS.xml` est en anglais seulement. Demandez quand même les deux langues :

```console
$ ddi2sdmx convert --physical LFS.xml --lang en --lang fr --agency IE_CSO \
    --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.
...
```

La conversion fonctionne. Un nom sans français est écrit en anglais seulement :
`ddi2sdmx` n'invente jamais de traduction. Les seuls noms français du fichier
sont ceux qu'il écrit lui-même, comme « Concepts pour LFS » pour le schéma de
concepts. Un français manquant se corrige dans le fichier DDI, à la source.

---

## 3. Choisir le format de sortie

SDMX-ML 3.0 est le format par défaut. Les registres qui ne sont pas encore
passés à SDMX 3.0 lisent SDMX-ML 2.1, et les applications Web préfèrent
SDMX-JSON. `--format` fait le choix :

| `--format` | Écrit | Validé avec |
| --- | --- | --- |
| `sdmx-ml-3.0` (défaut) | XML SDMX-ML 3.0 | le schéma officiel SDMX-ML 3.0 |
| `sdmx-ml-2.1` | XML SDMX-ML 2.1 | le schéma officiel SDMX-ML 2.1 |
| `sdmx-json-2.0` | SDMX-JSON 2.0 | le schéma officiel SDMX-JSON 2.0 |

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --lang en --lang fr --agency EXAMPLE \
    --format sdmx-json-2.0 --output-sdmx series.json --validate
SDMX validation passed.
...
```

Le JSON porte le même contenu. Lisez-le comme n'importe quel fichier JSON :

```python
import json

with open("series.json", encoding="utf-8") as file:
    doc = json.load(file)
print(doc["meta"]["contentLanguages"])
print([cl["id"] for cl in doc["data"]["codelists"]])
```

Sortie attendue :

```text
['en', 'fr']
['CL_SEX', 'CL_REGION']
```

---

## 4. Un fichier de configuration de départ

Une conversion avec une vague, deux langues, une agence et quelques dimensions
donne une longue commande, et il faut la retaper de la même façon au prochain
trimestre. Gardez-la plutôt dans un **fichier de configuration**.
`inspect --write-config` en écrit un de départ, avec les vagues et les
variables codées du fichier listées en commentaires :

```console
$ ddi2sdmx inspect Survey_series.xml --write-config series.toml
Starter config written to series.toml
...
```

Le fichier écrit ressemble à ceci :

<!-- docs-test: excerpt series.toml -->

```toml
#:schema https://raw.githubusercontent.com/pbisson44/ddi2sdmx/main/src/ddi2sdmx/schemas/config.schema.json
# ddi2sdmx configuration for Survey_series.xml (DDI-L 3.3),
# written by 'ddi2sdmx inspect' on 2026-10-27.
# Edit it, then run:  ddi2sdmx convert --config <this file>
# Paths are relative to this file.

physical = "Survey_series.xml"
agency = "ca.example"
lang = ["en"]            # e.g. ["en", "fr"] for a bilingual DSD

# This file has 2 waves. Pick one (ID or label):
# physical_instance = "pi-2024"  # Survey 2024 (2 variables)
# physical_instance = "pi-2025"  # Survey 2025 (2 variables)

# Dimensions: list the variables that identify a row. 2 coded variables found; uncomment the ones you want.
dimensions = [
  # "SEX",  # Sex of person (2 codes)
  # "REGION",  # Region (2 codes)
]
time_dimension = false

dataflow = false
validate = true
output_sdmx = "Survey_series_DSD.xml"
```

La première ligne indique le schéma du fichier aux éditeurs comme VS Code : ils
complètent alors le nom des clés et signalent une faute de frappe pendant la
saisie.

Modifiez-le : un ID d'agence SDMX, les deux langues, la vague 2025, les deux
dimensions et un nom de sortie plus court. Les lignes qui commencent par `#`
sont des commentaires :

```toml title="series.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "series_DSD.xml"
```

Chaque clé est décrite dans la [référence de la configuration](../reference/configuration.md).

---

## 5. Convertir à partir du fichier de configuration

```console
$ ddi2sdmx convert --config series.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Une option donnée en ligne de commande l'emporte sur le fichier. Pour obtenir
la même structure en JSON, sans toucher au fichier :

```console
$ ddi2sdmx convert --config series.toml \
    --format sdmx-json-2.0 --output-sdmx series.json
SDMX validation passed.
...
```

Les chemins d'un fichier de configuration sont relatifs au fichier lui-même, et
non au dossier d'où vous lancez la commande : le fichier fonctionne encore
quand vous le lancez d'ailleurs.

En Python, `load_config()` lit le fichier comme les arguments de `convert()` :

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("series.toml")
print(settings["lang"], settings["dimensions"])
result = convert(**settings)
print(result.stats.n_dimensions)
```

Sortie attendue :

```text
['en', 'fr'] ['SEX', 'REGION']
2
```

Le guide [Fichiers de configuration](../guide/config.md) en dit plus, par
exemple sur un fichier par vague.

---

## Exercices

!!! example "Scénario"
    Votre bureau publie l'enquête en anglais et en français, dans un registre
    qui lit SDMX-ML 2.1 et sur une page Web qui lit SDMX-JSON. Vous voulez une
    conversion que n'importe qui dans l'équipe peut relancer l'an prochain,
    sans la retaper.

**Exercice 1 (O1, O2).** Convertissez la vague 2024 de `Survey_series.xml` en
anglais et en français, avec l'agence `EXAMPLE`, en SDMX-ML 2.1 dans
`series_21.xml`, avec validation. Combien a-t-elle de dimensions et
d'attributs ?

??? success "Réponse"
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

**Exercice 2 (O1).** Vous convertissez `LFS.xml` avec `--lang fr --lang en`.
Quelle est la langue principale, et dans quelle langue les noms des codes
sont-ils écrits ?

??? success "Réponse"
    Le français est la langue principale : il vient en premier. Mais `LFS.xml`
    n'a pas de français, donc chaque nom de code est écrit en anglais
    seulement. `ddi2sdmx` ne traduit pas.

**Exercice 3 (O3, O4).** Écrivez un fichier de configuration de départ pour la
vague 2024 de `Survey_series.xml`, modifiez-le pour en faire
`series_2024.toml` (les deux langues, `SEX` comme seule dimension, sortie
`series_2024_DSD.xml`), et lancez-le. Lancez-le ensuite une seconde fois pour
obtenir du SDMX-JSON dans `series_2024.json`, sans modifier le fichier.

??? success "Réponse"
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

**Exercice 4 (O4).** En Python, lancez `series_2024.toml` avec `load_config()`,
mais écrivez plutôt la sortie dans `from_python.xml`.

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Vous donnez `--lang fr --lang en`. Quelle est la langue principale ?"
    **A.** L'anglais, toujours.

    **B.** Le français : la première langue donnée.

    **C.** Celle que le fichier contient le plus.

    **D.** Aucune : SDMX n'a pas de langue principale.

    ??? success "Réponse"
        **B.** Le premier `--lang` donne la langue principale.

???+ question "Question 2 (O1) : Un code a un nom anglais, mais pas de nom français. Vous demandez `--lang en --lang fr`. Qu'est-ce qui est écrit ?"
    **A.** Le nom anglais, marqué comme anglais seulement.

    **B.** Le nom anglais deux fois, marqué anglais et français.

    **C.** Une traduction automatique.

    **D.** Rien : la conversion échoue.

    ??? success "Réponse"
        **A.** `ddi2sdmx` n'invente jamais de traduction. Ajoutez le libellé
        français au fichier DDI.

???+ question "Question 3 (O2) : Votre registre ne lit que SDMX 2.1. Quelle option choisir ?"
    **A.** `--format sdmx-ml-3.0`

    **B.** `--format sdmx-ml-2.1`

    **C.** `--format sdmx-json-2.0`

    **D.** `--version 2.1`

    ??? success "Réponse"
        **B.** `--validate` vérifie alors la sortie avec le schéma
        SDMX-ML 2.1.

???+ question "Question 4 (O3) : Que met `inspect --write-config` en commentaires dans le fichier ?"
    **A.** Rien : le fichier est vide.

    **B.** Les vagues et les variables codées du fichier, que vous pouvez
    décommenter.

    **C.** Tout le fichier DDI.

    **D.** La sortie SDMX.

    ??? success "Réponse"
        **B.** Vous choisissez en décommentant : une vague, et les dimensions.

???+ question "Question 5 (O4) : `series.toml` demande l'anglais et le français. Vous lancez `convert --config series.toml --lang en`. Quelles langues sont écrites ?"
    **A.** L'anglais et le français.

    **B.** L'anglais seulement : la ligne de commande l'emporte.

    **C.** Le français seulement.

    **D.** La commande échoue : les deux ne concordent pas.

    ??? success "Réponse"
        **B.** Une option donnée en ligne de commande l'emporte sur le fichier.

???+ question "Question 6 (O4) : Un fichier de configuration dans `configs/` lit son fichier DDI à `../data/survey.xml`. De quel dossier devez-vous le lancer ?"
    **A.** De `configs/`.

    **B.** De `data/`.

    **C.** De n'importe quel dossier : les chemins sont relatifs au fichier de
    configuration.

    **D.** Du dossier qui contient les deux.

    ??? success "Réponse"
        **C.** Les chemins d'un fichier de configuration sont relatifs au
        fichier lui-même.

---

## Faites le point

- [ ] Je peux écrire une structure bilingue avec `--lang en --lang fr`, et dire
  ce qui arrive à un libellé sans français. (O1)
- [ ] Je peux choisir SDMX-ML 3.0, SDMX-ML 2.1 ou SDMX-JSON 2.0 avec
  `--format`. (O2)
- [ ] Je peux écrire un fichier de configuration de départ avec
  `inspect --write-config`, et le modifier. (O3)
- [ ] Je peux lancer un fichier de configuration avec `convert --config`,
  remplacer un paramètre, et faire de même avec `load_config()`. (O4)

---

!!! tip "Notes pour l'instructeur"
    - **Ouvrez la sortie bilingue.** Montrez `series_DSD.xml` à côté du fichier
      DDI : chaque nom français de la sortie a un libellé français dans
      l'entrée.
    - **Erreur fréquente :** les apprenants écrivent `lang = "en, fr"` dans le
      fichier de configuration. Il faut une liste, une chaîne par langue :
      `lang = ["en", "fr"]`.
    - **Erreur fréquente :** les apprenants gardent `agency = "ca.example"` du
      fichier de départ. C'est l'agence du fichier DDI, et un ID SDMX valide
      (le point marque une sous-agence), mais pas une agence qu'un registre
      connaît. Utilisez l'ID d'agence SDMX de votre bureau.
    - **Éditeurs :** si les apprenants utilisent VS Code, installez l'extension
      *Even Better TOML* avant la séance : la ligne `#:schema` leur donne alors
      la complétion et les vérifications.
    - **Activité d'approfondissement :** les apprenants qui finissent vite
      peuvent écrire un fichier de configuration par vague et lancer les deux
      avec `ddi2sdmx batch` (le module 11 en parle).
