---
description: >-
  Module 12 du cours ddi2sdmx, le projet de synthèse : faire trois versions du
  début à la fin, une structure d'enquête bilingue, une vague republiée à sa
  version suivante, et une version tracée et enregistrée, chacune évaluée
  selon une grille.
---

# Module 12 : Projet de synthèse : trois versions, du début à la fin

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Transformer les fichiers DDI-L d'une enquête et un énoncé de
      publication en une version : inspecter le fichier, choisir les
      dimensions à partir du tableau à publier, garder chaque choix dans un
      fichier de configuration, et écrire du SDMX-ML 3.0 et du SDMX-JSON 2.0
      validés.
    - **O2.** Republier une vague d'une série pour qu'elle fasse référence,
      par règle, à la liste de codes et au concept qu'une autre vague a déjà
      publiés.
    - **O3.** Calculer hors ligne la version suivante d'une structure modifiée
      avec `ddi2sdmx.registry.diff`, et expliquer le niveau de chaque
      changement.
    - **O4.** Rendre une version reproductible et tracée : fixer son numéro de
      version et son heure, écrire sa provenance, et remonter d'un élément
      publié à sa source DDI.
    - **O5.** Enregistrer une version dans un magasin, comparer des fichiers
      avec sa lignée et le magasin avec ses empreintes, et distinguer un
      fichier modifié d'une version modifiée.

**Prérequis :** [Module 11](module-11-batch-and-registry.md)

**Durée :** 90 min en autonomie / 120 min avec instructeur.

**Nouveau dans ce module :** aucune nouvelle commande. Les projets
rassemblent ce qu'ont enseigné les modules 3 à 11 : `inspect`,
`convert --config`, `--key-from`, les fichiers de règles et
`ddi2sdmx mapping`, `reuse_from`, `snapshot()`, `compare()`, `level_of()` et
`bump()`, `--output-prov`, `prov trace`, `store record`,
`store lineage --check` et `store verify`.

---

## 1. Comment fonctionne le projet de synthèse

Le projet de synthèse est l'évaluation finale du cours. Il comprend trois
projets. Chacun est une version que publie un bureau de statistique, des
fichiers DDI qu'envoie l'équipe d'enquête jusqu'à une sortie vérifiée :

| Projet | La version | Compétences |
| --- | --- | --- |
| 1 | L'enquête sur la population active, en anglais et en français, pour le portail d'un partenaire et le registre du bureau | O1 |
| 2 | L'enquête 2025, republiée pour partager la liste de codes et le concept du sexe de 2024, à sa version suivante | O2, O3 |
| 3 | L'enquête sur la population active en version 1.0.0, tracée, enregistrée et vérifiée pour un vérificateur | O4, O5 |

Les sections 2 à 4 donnent l'énoncé de chaque projet : la situation, les
fichiers et les règles du jeu. Le travail lui-même est sous
[Exercices](#exercices) : un exercice par projet, avec sa **grille
d'évaluation** (ce qui est évalué) et une solution de référence. Le quiz de la
fin porte sur tout le cours.

**Comment travailler.** Partez d'un nouveau dossier vide, pour que rien des
modules précédents ne vous gêne, et écrivez-y les fichiers du cours :

```bash
mkdir capstone
cd capstone
```

```console
$ ddi2sdmx demo --with-inputs
Wrote LFS.xml
Wrote Ireland_LabourSurvey.xml
Wrote Survey_series.xml
Demo complete!
...
```

Travaillez en duo si vous le pouvez : l'un tape, l'autre lit l'énoncé et
vérifie la grille ; échangez les rôles à chaque projet. Utilisez
l'[aide-mémoire](cheat-sheet.md), les modules et le guide autant que vous le
voulez. N'ouvrez une solution de référence qu'une fois le projet remis : c'est
une solution correcte parmi d'autres. Durées suggérées, seul : 25 minutes pour
le projet 1, 30 pour le projet 2, 30 pour le projet 3, et 5 pour le quiz.

**Ce qui est évalué.** Chaque grille d'évaluation est un tableau : le critère,
ce qui le satisfait, et comment le vérifier. Chaque critère est satisfait, ou
pas encore ; un projet est réussi quand chaque critère est satisfait. Vérifiez
votre propre travail avec la dernière colonne avant de le remettre : c'est ce
que lance la personne qui corrige.

**Ce qu'il faut remettre.** Le dossier, avec les fichiers que nomme chaque
énoncé (fichiers de configuration, règles, sorties, magasins), et une courte
note, quelques lignes par projet, qui répond aux questions de l'énoncé.
N'importe qui doit pouvoir refaire vos versions à partir du dossier seul.

---

## 2. Énoncé du projet 1 : la version de l'enquête sur la population active

L'Office central de statistique (`IE_CSO`) envoie la structure de son enquête
sur la population active de 2020 à un partenaire international. Le portail du
partenaire montre chaque tableau en anglais et en français, lit le
SDMX-JSON 2.0 et charge les données par flux de données (Dataflow). Le registre
du bureau lui-même lit le SDMX-ML 3.0. Les deux veulent le texte des questions.

**Les fichiers.** `LFS.xml` décrit l'enquête ; `Ireland_LabourSurvey.xml`
contient ses questions. L'équipe de la diffusion envoie un extrait du tableau
qu'elle va publier : des personnes, en milliers, pour trois des huit régions.
Écrivez-le dans votre dossier :

```csv title="lfs_table.csv"
Sex,Region,Employment Status,OBS_VALUE
1,01,1,96.4
2,01,1,81.7
1,02,1,382.0
2,02,1,355.9
1,08,1,113.5
2,08,1,98.2
1,01,2,6.1
2,01,2,4.3
1,02,2,24.8
2,02,2,19.5
1,08,2,7.0
2,08,2,5.2
```

**Les règles du jeu.**

- Les dimensions sont les colonnes qui identifient une ligne de ce tableau,
  ni plus ni moins.
- Chaque choix est dans un seul fichier de configuration, `lfs_release.toml` :
  n'importe qui peut le lancer l'an prochain et obtenir la même structure.
- Deux sorties, toutes deux validées : `lfs_release.xml` (SDMX-ML 3.0) et
  `lfs_release.json` (SDMX-JSON 2.0), à partir de ce seul fichier de
  configuration. L'exécution JSON n'ajoute que `--format` et `--output-sdmx`
  en ligne de commande.

**Questions pour votre note.** Quelles variables sont des dimensions, et
pourquoi ? Quels noms le partenaire verra-t-il en français, et que
faudrait-il pour avoir les autres en français ?

---

## 3. Énoncé du projet 2 : la série d'enquêtes, republiée

L'an dernier, le bureau a publié les deux vagues de son enquête auprès des
ménages, qui appartient à `EXAMPLE`, en anglais et en français, en
version 1.0.0. Chaque message contient une copie de la liste de codes du sexe,
et son propre concept du sexe dans son propre schéma de concepts. L'équipe du
registre veut maintenant que chaque enquête fasse référence à ceux qui ont été
publiés avec l'enquête 2024, `EXAMPLE:CL_SEX(1.0.0)` et
`EXAMPLE:CS_SURVEY_2024(1.0.0).SEX`, et qu'elle le fasse par règle, pour que
les enquêtes de l'an prochain suivent sans que personne retape une liste.
L'enquête 2025 est la première à être republiée.

**Les fichiers.** `Survey_series.xml` contient les deux vagues. Faites les deux
structures que contient aujourd'hui le registre, telles qu'elles ont été
publiées l'an dernier :

```bash
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --lang en --lang fr --dataflow \
    --output-sdmx series_2024.xml --validate
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --lang en --lang fr --dataflow \
    --output-sdmx published_2025.xml --validate
```

`series_2024.xml` est l'enquête 2024 ; `published_2025.xml` est l'enquête 2025
telle que le registre la contient, en version 1.0.0, avec `SEX` et `REGION`
comme dimensions.

**Les règles de version.** Une structure que contient le registre n'est jamais
modifiée sur place : un contenu modifié sort sous une nouvelle version, et le
versionnage sémantique de SDMX 3.0 dit laquelle. `ddi2sdmx.registry.diff`
attribue un niveau à chaque changement :

| Niveau | Quand | À partir de 1.2.3 |
| --- | --- | --- |
| majeur (`major`) | Une chose sur laquelle comptent les utilisateurs disparaît ou change de sens : un code, un concept ou une composante est retiré ; le rôle, la représentation ou la position d'une composante change ; une composante pointe vers un autre concept ; une dimension ou la dimension temporelle est ajoutée | 2.0.0 |
| mineur (`minor`) | Une chose est ajoutée sans rien casser : un code, un concept, un attribut, un nouvel artefact | 1.3.0 |
| correctif (`patch`) | Seuls des noms ou des descriptions ont changé | 1.2.4 |

Quatre fonctions font le travail, sans registre :

- `snapshot(data)` lit les octets d'un message de structure SDMX-ML 3.0 ou
  2.1 ; sa méthode `find(kind, agency, id)` donne un artefact, avec sa
  `version` ;
- `compare(old, new)` liste les changements de `old`, ce que contient le
  registre, à `new`, chacun avec son niveau ;
- `level_of(changes)` donne le niveau le plus élevé, ou `none` ;
- `bump(version, level)` donne la version suivante.

`ddi2sdmx plan` fait la même chose avec un registre en service
([Module 11](module-11-batch-and-registry.md),
[Publier dans un registre](../guide/registries.md)). La
[référence du registre](../reference/api/registry.md) documente les
fonctions.

**Les règles du jeu.**

- La réutilisation est dans un fichier de règles, `rules.toml`, et non dans
  des options `--reuse` ou dans `reuse_codelists`.
- L'enquête 2025 republiée est en anglais et en français, avec un flux de
  données, validée, et chaque paramètre est dans `series_2025.toml`. Ce
  fichier écrit `series_2025.xml`.
- Travaillez hors ligne : comparez avec les fichiers ci-dessus.
- La nouvelle structure est publiée à la version que donne la comparaison.

**Questions pour votre note.** Quelle version reçoit l'enquête 2025
republiée, et pourquoi ce niveau ?

---

## 4. Énoncé du projet 3 : une version vérifiable

Le 2 novembre 2026, le bureau publie en version 1.0.0 la structure de
l'enquête sur la population active du projet 1. Désormais, ses règles de
qualité exigent quatre choses de chaque version :

1. **Reproductible :** le numéro de version et l'heure de l'en-tête sont fixés
   dans le fichier de configuration ; la version peut donc être reconstruite
   octet pour octet.
2. **Tracée :** sa provenance est gardée, pour que le bureau puisse dire à un
   utilisateur de quelle variable DDI vient chaque dimension.
3. **Enregistrée :** elle est gardée dans le magasin du bureau, `releases.db`,
   sous le sujet `IE_CSO:LFS`, valide à partir du 1er janvier 2020, l'année
   que couvrent les données.
4. **Vérifiée :** avant son archivage, les fichiers d'entrée sont comparés avec
   la lignée de la version, et le magasin avec ses empreintes.

**Les fichiers.** Les entrées et la configuration du projet 1. Un vérificateur
apporte aussi une copie des deux fichiers d'entrée, tirée des archives du
bureau. Faites-la maintenant : l'un des fichiers a été enregistré par un
éditeur de texte sous Windows avant d'arriver aux archives.

```python
from pathlib import Path

Path("archive").mkdir(exist_ok=True)
for name in ("LFS.xml", "Ireland_LabourSurvey.xml"):
    data = Path(name).read_bytes()
    if name == "LFS.xml":
        data = data.replace(b"\n", b"\r\n")  # Windows line endings
    Path("archive", name).write_bytes(data)
```

**Les règles du jeu.**

- Un seul fichier de configuration, `lfs_1.0.toml`, écrit `lfs_1.0.xml` et sa
  provenance, `lfs_1.0_prov.ttl`. Gardez la provenance dans un magasin à part,
  `prov_db`.
- Gardez les deux racines qu'affiche `store record` : celle de la version et
  celle de sa lignée.
- Rien de ce que vous lancez pour répondre au vérificateur ne doit écraser les
  fichiers de la version.

**Questions pour votre note.** De quelle variable DDI, à quelle ligne de quel
fichier, vient la dimension `EMPLOYMENT_STATUS` ? La version 1.0.0 peut-elle
être reconstruite à partir de la copie du vérificateur ?

---

## Exercices

!!! example "Scénario"
    Vous venez d'arriver à l'unité de la diffusion d'un bureau de statistique.
    Trois versions doivent sortir ce mois-ci : l'enquête sur la population
    active pour un partenaire international, la vague 2025 de l'enquête
    auprès des ménages avec la liste de codes que l'équipe du registre veut
    voir partagée, et la version officielle 1.0.0 de l'enquête sur la
    population active, que l'unité de la qualité va vérifier. Votre chef
    d'unité évaluera chacune selon sa grille avant sa sortie.

**Exercice 1 (O1).** Projet 1 : faites la version de l'enquête sur la
population active décrite à la section 2. Remettez `lfs_release.toml`,
`lfs_release.xml`, `lfs_release.json` et votre note.

| Critère | Ce qui le satisfait | Comment le vérifier |
| --- | --- | --- |
| Le fichier examiné d'abord | La note nomme la vague du fichier et ses cinq variables, et lesquelles sont codées | `ddi2sdmx inspect LFS.xml` |
| Une clé qui convient au tableau | `Sex`, `Region` et `Employment Status` sont les dimensions ; `Age` et `Education Level` sont des attributs | `--key-from lfs_table.csv` trouve les trois mêmes |
| Chaque choix consigné | `lfs_release.toml` contient les deux fichiers, l'agence, les deux langues, les dimensions, le flux de données, la validation et la sortie | `ddi2sdmx convert --config lfs_release.toml`, sans aucune autre option, écrit `lfs_release.xml` |
| Les deux formats, validés | `lfs_release.xml` et `lfs_release.json`, chacun avec `SDMX validation passed.` ; l'exécution JSON n'ajoute que `--format` et `--output-sdmx` | La sortie des deux exécutions, et les deux commandes |
| Bonne agence, questions liées, chargeable | L'agence `IE_CSO`, trois questions liées, un flux de données `DF_LFS` | `Questions linked: 3` dans le résumé ; le flux de données dans le fichier |
| Transparent sur le français | La note nomme les seuls noms en français et dit pourquoi les autres sont en anglais seulement | Comptez les noms par langue dans `lfs_release.xml` |

??? success "Réponse"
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

**Exercice 2 (O2, O3).** Projet 2 : republiez l'enquête 2025 comme le demande
la section 3. Remettez `rules.toml`, `series_2025.toml`, `series_2025.xml` et
votre note.

| Critère | Ce qui le satisfait | Comment le vérifier |
| --- | --- | --- |
| Réutilisation par règle | `rules.toml` fait du sexe et de la région des dimensions par règle, et sa règle du sexe fait référence à `EXAMPLE:CL_SEX(1.0.0)` et à `EXAMPLE:CS_SURVEY_2024(1.0.0).SEX` | `ddi2sdmx mapping rules.toml --physical Survey_series.xml --physical-instance pi-2025` |
| Chaque paramètre consigné | `series_2025.toml` contient la vague, l'agence, les deux langues, le fichier de règles, le fichier de réutilisation, le flux de données et la validation | `ddi2sdmx convert --config series_2025.toml`, seul, passe la validation |
| La réutilisation a eu lieu | `series_2025.xml` ne définit ni `CL_SEX` ni concept `SEX` ; sa dimension `SEX` fait référence à ceux de 2024 | Listez les listes de codes et les références des dimensions |
| La version calculée | `compare()` par rapport à `published_2025.xml` donne deux changements majeurs, tous deux dus au concept `SEX` réutilisé : 1.0.0 devient donc 2.0.0 | Le script de la réponse |
| Publiée à cette version | Chaque artefact que définit `series_2025.xml` est en version 2.0.0 | `bump()` de la version publiée est égal à la nouvelle version, et la `version` de chaque artefact du fichier est 2.0.0 |
| Le niveau expliqué | La note dit ce qui a rendu le changement majeur, et pour qui | Lisez la note |

??? success "Réponse"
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

**Exercice 3 (O4, O5).** Projet 3 : publiez et archivez la version 1.0.0 de
l'enquête sur la population active comme le demande la section 4, puis
répondez au vérificateur. Remettez `lfs_1.0.toml`, `lfs_1.0.xml`,
`lfs_1.0_prov.ttl`, `releases.db` et votre note.

| Critère | Ce qui le satisfait | Comment le vérifier |
| --- | --- | --- |
| Reproductible | `lfs_1.0.toml` fixe `artefact_version` et `prepared` | L'en-tête de `lfs_1.0.xml` a l'heure de la configuration, et la reconstruction faite par `store record` a la même empreinte que le fichier |
| Tracée | Le fichier de provenance est écrit, et la note nomme la variable `V_EMPSTAT`, ligne 38 de `LFS.xml` | `ddi2sdmx prov trace` sur l'URN de la dimension |
| Enregistrée | Une version de `IE_CSO:LFS`, valide à partir du 2020-01-01 ; les deux racines dans la note | `ddi2sdmx store history --db releases.db --subject IE_CSO:LFS` |
| Le fichier publié est la version | L'empreinte de `lfs_1.0.xml` est celle de la ligne `output` de la lignée | `file_hash()` et `store lineage` |
| Entrées et magasin vérifiés | Les deux entrées donnent `matches` ; le magasin n'a aucun objet modifié | `store lineage --check` et `store verify` |
| Le vérificateur a sa réponse | La note dit que le `LFS.xml` des archives a d'autres octets, et si la version 1.0.0 peut être reconstruite à partir de lui, preuves à l'appui | `--check` sur la copie, et la racine d'une conversion de la copie |

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : `LFS.xml` n'a que des libellés en anglais. Vous le convertissez avec `--lang en --lang fr`. Qu'est-ce qui est en français dans la sortie ?"
    **A.** Chaque nom, traduit par `ddi2sdmx`.

    **B.** Rien : la conversion s'arrête, car le français manque.

    **C.** Seulement les quelques noms qu'écrit `ddi2sdmx` lui-même, comme
    celui du schéma de concepts.

    **D.** Les noms des codes, mais pas ceux des listes de codes.

    ??? success "Réponse"
        **C.** `ddi2sdmx` ne traduit jamais : un nom sans français est écrit
        en anglais seulement. La solution est un libellé français dans le
        fichier DDI.

???+ question "Question 2 (O1) : La sortie du projet 1 a passé `--validate`. Laquelle de ces choses la validation ne vous dit-elle pas ?"
    **A.** Que le fichier respecte le schéma officiel de son format.

    **B.** Que deux artefacts n'ont jamais le même ID.

    **C.** Que chaque référence pointe vers quelque chose qui existe.

    **D.** Que les dimensions sont les bonnes pour le tableau.

    ??? success "Réponse"
        **D.** La validation vérifie que le fichier est du SDMX correct. Que la
        clé convienne aux données relève de votre décision ; `--key-from` la
        vérifie par rapport à un fichier de données.

???+ question "Question 3 (O1) : Votre fichier de configuration liste des `dimensions`, et vous ajoutez `--key-from lfs_table.csv` en ligne de commande. Quelles dimensions la DSD reçoit-elle ?"
    **A.** La clé trouvée dans les données : la ligne de commande l'emporte.

    **B.** La liste du fichier de configuration : les dimensions que vous
    donnez l'emportent, et `--key-from` n'est pas utilisé.

    **C.** Les deux ensemble.

    **D.** Aucune : la commande s'arrête, car elles ne concordent pas.

    ??? success "Réponse"
        **B.** `--key-from` n'est utilisé que si aucune dimension n'est
        donnée, ni par `--dimension`, ni par `dimensions`, ni par une règle de
        correspondance. Le résumé n'a alors pas de ligne `Key from data` :
        vérifiez-la.

???+ question "Question 4 (O2) : Un script convertit `Survey_series.xml` sans `--physical-instance`, et se termine avec le code 0. Qu'a-t-il écrit ?"
    **A.** Une DSD par vague.

    **B.** La première vague seulement.

    **C.** Une seule DSD avec les variables des deux vagues, qui ne convient
    aux données d'aucune vague, après un avertissement.

    **D.** Rien : un fichier de série exige une vague.

    ??? success "Réponse"
        **C.** L'avertissement nomme les vagues, et le code de sortie est 0 :
        un script continue donc. Donnez la vague, comme le fait le projet 2
        avec `physical_instance`.

???+ question "Question 5 (O2) : Une règle de correspondance fait référence à `EXAMPLE:CL_SEX(1.0.0)`, et la conversion s'arrête avec `is not in the references`. Que manque-t-il ?"
    **A.** `validate = true`

    **B.** Le fichier qui définit `EXAMPLE:CL_SEX(1.0.0)`, dans `reuse_from`.

    **C.** Une deuxième règle pour la liste de codes.

    **D.** `--dimension SEX`

    ??? success "Réponse"
        **B.** Un artefact réutilisé doit être dans l'ensemble commun SDMX
        intégré ou dans un fichier donné avec `reuse_from` (`--reuse-from`).
        Le message nomme `reuse_codelists` même quand c'est une règle qui a
        demandé la réutilisation.

???+ question "Question 6 (O3) : Le registre contient la version 1.2.0. `compare()` liste un changement mineur et deux correctifs. Quelle version publiez-vous ?"
    **A.** 1.2.0

    **B.** 1.2.2

    **C.** 1.3.0

    **D.** 2.0.0

    ??? success "Réponse"
        **C.** `level_of()` donne le niveau le plus élevé, mineur, et
        `bump("1.2.0", "minor")` donne 1.3.0. Les correctifs sortent avec ce
        changement.

???+ question "Question 7 (O3) : Lequel de ces changements est majeur ?"
    **A.** Des noms français ajoutés à chaque code.

    **B.** Un code ajouté à `CL_REGION`.

    **C.** Un nouvel attribut.

    **D.** Un concept retiré d'un schéma de concepts.

    ??? success "Réponse"
        **D.** Quiconque fait référence au concept retiré le perd. Des noms
        seuls donnent un correctif ; un code ou un attribut ajouté est mineur.

???+ question "Question 8 (O3) : Qu'est-ce que `ddi2sdmx plan` envoie au registre ?"
    **A.** La nouvelle structure, à la version suivante.

    **B.** Rien : il lit la dernière version du registre, liste les
    différences et propose la version suivante.

    **C.** Seulement les artefacts modifiés.

    **D.** Les identifiants de connexion, pour les vérifier.

    ??? success "Réponse"
        **B.** `plan` n'envoie rien. `apply` envoie, et seulement avec
        `--yes`. Le projet 2 fait ce que fait `plan`, hors ligne.

???+ question "Question 9 (O4) : Le fichier de configuration dit `prepared = 2026-11-02T09:00:00Z`, et `SOURCE_DATE_EPOCH` correspond au 27 octobre 2026. Quelle heure est dans l'en-tête ?"
    **A.** Le 27 octobre 2026.

    **B.** Le 2 novembre 2026, à 9 h UTC.

    **C.** L'heure à laquelle la commande a été lancée.

    **D.** Aucune : la commande s'arrête, car les deux ne concordent pas.

    ??? success "Réponse"
        **B.** `prepared` (ou `--prepared`) passe en premier, puis
        `SOURCE_DATE_EPOCH`, puis l'horloge.

???+ question "Question 10 (O4) : Un utilisateur demande de quelle variable DDI vient la dimension publiée `EMPLOYMENT_STATUS`. Où se trouve la réponse ?"
    **A.** Dans la DSD.

    **B.** Dans la provenance : `prov trace` sur l'URN de la dimension donne
    la variable, son fichier, sa ligne et ses octets.

    **C.** Dans `store history`.

    **D.** Dans le résumé de la conversion.

    ??? success "Réponse"
        **B.** La DSD ne contient que des IDs SDMX. La provenance relie chaque
        artefact SDMX à l'objet DDI à partir duquel il a été fait.

???+ question "Question 11 (O5) : `store lineage --check` dit `changed` pour une copie de `LFS.xml`, mais une conversion de la copie donne la racine de la version. Que concluez-vous ?"
    **A.** Le magasin est abîmé.

    **B.** La copie a d'autres octets, mais le même contenu pour `ddi2sdmx` :
    la version peut être reconstruite à partir d'elle.

    **C.** La version ne peut pas être reconstruite.

    **D.** La lignée est fausse et doit être enregistrée de nouveau.

    ??? success "Réponse"
        **B.** La lignée compare l'empreinte des octets du fichier ; la racine
        est l'identifiant de contenu de ce qu'a fait la conversion. Les fins de
        ligne changent la première, et non la seconde. Un magasin abîmé, c'est
        ce que trouve `store verify`.

---

## Faites le point

- [ ] Je peux transformer des fichiers DDI-L et un énoncé en une version
  validée en SDMX-ML 3.0 et en SDMX-JSON 2.0, avec chaque choix dans un
  fichier de configuration. (O1)
- [ ] Je peux republier une vague pour qu'elle fasse référence, par règle, à
  la liste de codes et au concept qu'une autre vague a publiés. (O2)
- [ ] Je peux calculer la version suivante d'une structure avec
  `ddi2sdmx.registry.diff`, et expliquer le niveau de chaque changement. (O3)
- [ ] Je peux rendre une version reproductible et tracée, et remonter d'un
  élément publié à sa source DDI. (O4)
- [ ] Je peux enregistrer une version, vérifier des fichiers et le magasin, et
  distinguer un fichier modifié d'une version modifiée. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Avant la séance :** lancez les commandes de cette page sur le poste
      d'un apprenant. Le projet 3 a besoin de l'extra `sparql` pour
      `prov load` et `prov trace` ; sans lui, ces commandes s'arrêtent avec
      `The SPARQL store needs pyoxigraph`.
    - **Minutage (120 min) :** 10 minutes pour lire ensemble la section 1 et
      préparer les dossiers, 30 pour le projet 1, 35 pour le projet 2, 35 pour
      le projet 3, et 10 pour revoir le quiz. Les duos qui finissent tôt font
      l'activité d'approfondissement ; ceux qui prennent du retard remettent
      ce qu'ils ont, et terminent le reste à la maison.
    - **Duos :** comme dans le reste du cours, l'un tape et l'autre vérifie la
      grille, et ils échangent les rôles à chaque projet. Demandez à chaque
      duo de remettre un seul dossier et une seule note.
    - **Correction :** notez chaque ligne de la grille comme satisfaite ou pas
      encore, à partir du dossier seul. Copiez le dossier, lancez dans la
      copie ce que donne la colonne « Comment le vérifier », et lisez la note.
      Un projet est réussi quand chaque ligne est satisfaite ; renvoyez une
      fois les lignes non satisfaites, et ne retirez pas de points. Acceptez
      toute solution correcte : `key_from` au lieu de `dimensions` au
      projet 1, d'autres motifs de règles au projet 2. Une réutilisation
      donnée avec `--reuse` ou `reuse_codelists` ne satisfait pas
      « Réutilisation par règle ».
    - **Évaluez le raisonnement, pas la formulation.** Au projet 2, « majeur,
      parce que le concept `SEX` quitte le schéma de concepts de 2025 »
      satisfait la ligne ; « majeur, parce que le script le dit » ne la
      satisfait pas.
    - **Erreur fréquente :** au projet 1, `--key-from` ajouté à la
      configuration qui liste déjà les dimensions. Symptôme : pas de ligne
      `Key from data`, et les dimensions de la liste. Faites la vérification
      sans la configuration.
    - **Erreur fréquente :** au projet 2, pas de `reuse_from`. Symptôme :
      `reuse_codelists: EXAMPLE:CL_SEX(1.0.0) is not in the references`. Le
      message nomme le paramètre de configuration même quand c'est une règle
      qui a demandé la réutilisation.
    - **Erreur fréquente :** au projet 2, la comparaison avec
      `series_2024.xml` au lieu de `published_2025.xml`. Symptôme : chaque
      ligne dit `new artefact`, et le niveau est mineur. Comparez avec la
      version de la même structure que contient le registre.
    - **Erreur fréquente :** au projet 3, la racine de la version donnée à
      `store lineage`. Symptôme : `... is not a lineage node.` La racine de la
      lignée est sur la ligne `lineage`.
    - **Erreur fréquente :** au projet 3, la copie du vérificateur convertie
      avec la configuration telle quelle. La conversion écrase `lfs_1.0.xml`
      et `lfs_1.0_prov.ttl`, et la nouvelle provenance a les plages d'octets
      de la copie. Mettez `output_sdmx` et `output_prov` à `None`, ou donnez
      d'autres noms en ligne de commande.
    - **Discussion :** au projet 2, quel niveau donnerait la réutilisation de
      la seule liste de codes ? Aucun (`none`) : la structure de 2025 fait
      déjà référence au même `EXAMPLE:CL_SEX`, il n'y a donc rien de nouveau
      à publier. Demandez ensuite ce que rapporte la réutilisation du concept
      (un seul concept du sexe pour toutes les enquêtes) et qui en paie le
      prix (quiconque utilisait `CS_SURVEY_2025(1.0.0).SEX`).
    - **Activité d'approfondissement :** écrivez une configuration pour
      l'enquête 2025 publiée (la commande de la section 3), enregistrez-la
      avec `series_2025.toml` comme deux versions de `EXAMPLE:SURVEY` dans un
      magasin, et comparez-les avec `store diff` : il liste `CL_SEX` comme
      retirée, ce que `compare()` laisse de côté, puisqu'une publication
      n'efface jamais rien d'un registre. Ou bien, avec un registre de test,
      lancez `ddi2sdmx plan` sur `series_2025.toml`
      ([Module 11](module-11-batch-and-registry.md)) et vérifiez qu'il propose
      2.0.0. Ou bien signez `lfs_1.0.xml`
      ([Module 15](module-15-signing.md)).
