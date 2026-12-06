---
description: >-
  Module 4 du cours ddi2sdmx : convertir un fichier DDI-L en une structure SDMX
  validée, en choisir les dimensions, et faire de même en Python.
---

# Module 4 : Votre première conversion

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Convertir un fichier DDI-L en une structure SDMX avec
      `ddi2sdmx convert --physical` et nommer le fichier de sortie avec
      `--output-sdmx`.
    - **O2.** Choisir les dimensions avec `--dimension`, et dire ce que
      deviennent les autres variables.
    - **O3.** Définir l'agence propriétaire avec `--agency`, et lier le texte
      des questions avec `--questionnaire`.
    - **O4.** Vérifier la sortie avec `--validate` et lire le résumé de la
      conversion.
    - **O5.** Faire la même conversion en Python avec `convert()` et lire
      `result.stats`.

**Prérequis :** [Module 3](module-03-inspect.md)

**Durée :** 30 min en autonomie / 45 min avec instructeur.

**Nouveau dans ce module :** `ddi2sdmx convert`, `--physical`, `--output-sdmx`,
`--dimension`, `--agency`, `--questionnaire`, `--validate`, `convert()`,
`ConversionResult.stats`

---

## 1. Ce qu'écrit une conversion

Au [Module 3](module-03-inspect.md), vous avez regardé dans `LFS.xml`, le
fichier de l'enquête irlandaise sur la population active : cinq variables, dont
quatre codées. Une conversion transforme cette description en un **message de
structure** SDMX, un seul fichier XML qui contient trois sortes d'artefacts :

- une **liste de codes** pour chaque variable codée : `CL_SEX`, `CL_REGION`... ;
- un **schéma de concepts**, avec un concept par variable : ce que veut dire
  chaque colonne ;
- la **définition de structure de données** (DSD) : quels concepts sont des
  dimensions, lesquels sont des attributs, et la mesure, `OBS_VALUE`.

Un registre comme FMR ou la .Stat Suite lit ce fichier. Tout outil SDMX aussi :
la DSD lui dit à quoi doit ressembler un jeu de données de cette enquête.

---

## 2. Convertissez avec les valeurs par défaut

Travaillez dans le dossier où vous avez lancé `ddi2sdmx demo --with-inputs` au
[Module 2](module-02-install.md). Donnez le fichier DDI avec `--physical` et le
fichier de sortie avec `--output-sdmx` :

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
```

Le résumé correspond à ce qu'affichait `inspect` : chaque variable codée est
devenue une dimension (4), et la seule variable non codée, `Age`, est devenue
un attribut.

Sans `--output-sdmx`, le XML s'affiche dans le terminal (sortie standard) :
vous pouvez donc le canaliser vers un autre programme. Le résumé va dans
l'erreur standard ; il ne se mêle donc jamais au XML.

L'ID de la DSD est le nom du fichier DDI sans `.xml` : `LFS`. Choisissez-en un
autre avec `--dsd-id`.

---

## 3. Choisissez les dimensions

Les dimensions sont les colonnes qui identifient une ligne des données :
ensemble, elles forment la **clé**. Une enquête peut avoir des centaines de
variables codées, et une clé faite de toutes ces variables est inutilisable.
Nommez celles que vous voulez avec `--dimension`, une fois pour chacune :

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 0
```

Toute autre variable devient un **attribut** : une valeur qui décrit une
observation sans l'identifier. Les attributs codés gardent leur liste de codes ;
c'est pourquoi il y a toujours quatre listes de codes.

Chaque variable est devenue un composant :

```mermaid
--8<-- "docs/figures/fr/lfs-mapping.mmd"
```

Utilisez les noms qu'`inspect` affichait dans la colonne NAME. La casse et les
espaces ne comptent pas : `SEX`, `Sex` et `sex` désignent la même variable, tout
comme `"Employment Status"` et `EMPLOYMENT_STATUS`. Un nom inconnu arrête la
conversion :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SALARY
Unknown dimension variable(s): SALARY. Use the DDI-L variable names.
```

Voyez [Convertir une étude](../guide/convert.md) pour toutes les façons de les
choisir.

---

## 4. L'agence et les questions

Chaque artefact SDMX appartient à une **agence**, l'organisation qui le tient à
jour. Sans `--agency`, `ddi2sdmx` reprend l'agence que nomme le fichier
DDI-L (`ie.cso` dans `LFS.xml`), et n'écrit la valeur provisoire `AGENCY` que
si le fichier n'en nomme aucune ; un registre refuserait cette valeur. Donnez
`--agency` pour la fixer vous-même. DDI et SDMX n'écrivent pas les ID
d'agence de la même façon : DDI utilise un nom de domaine inversé, comme
`ie.cso`, et SDMX un ID comme `IE_CSO`, l'Office central de statistique
d'Irlande (Central Statistics Office). Donnez aussi `--agency` quand le
fichier nomme l'équipe d'enquête plutôt que l'office.

Une étude DDI-L garde souvent ses questions dans un fichier à part. Donnez-le
avec `--questionnaire`, et le texte de la question de chaque variable est écrit
dans la description de son concept :

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION \
    --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Trois des cinq variables ont une question dans `Ireland_LabourSurvey.xml` : la
situation d'emploi, le sexe et l'âge.

---

## 5. Validez la sortie

`--validate` vérifie le fichier avant de l'écrire :

- avec le schéma officiel SDMX-ML 3.0 ;
- pour les IDs en double et les règles SDMX sur les IDs ;
- que chaque référence pointe vers un élément du fichier ou d'un registre
  connu.

```console
$ ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION \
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

Un échec affiche ce qui ne va pas et se termine avec un code non nul : un
script ou une tâche d'intégration continue s'arrête donc là.
[Codes de sortie](../reference/exit-codes.md) les liste.

Voici le cœur du fichier que vous avez écrit, la DSD, en abrégé :

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:DataStructure id="LFS" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Ireland Labour Force Survey 2020</com:Name>
  <str:DataStructureComponents>
    <str:DimensionList id="DimensionDescriptor">
      <str:Dimension id="SEX" position="1">
        <str:ConceptIdentity>urn:sdmx:...Concept=IE_CSO:CS_LFS(1.0.0).SEX</str:ConceptIdentity>
        <str:LocalRepresentation>
          <str:Enumeration>urn:sdmx:...Codelist=IE_CSO:CL_SEX(1.0.0)</str:Enumeration>
        </str:LocalRepresentation>
      </str:Dimension>
      <str:Dimension id="REGION" position="2">...</str:Dimension>
    </str:DimensionList>
    <str:AttributeList id="AttributeDescriptor">
      <str:Attribute id="EMPLOYMENT_STATUS" usage="optional">...</str:Attribute>
      <str:Attribute id="AGE" usage="optional">...</str:Attribute>
      <str:Attribute id="EDUCATION_LEVEL" usage="optional">...</str:Attribute>
    </str:AttributeList>
    <str:MeasureList id="MeasureDescriptor">
      <str:Measure id="OBS_VALUE">...</str:Measure>
    </str:MeasureList>
  </str:DataStructureComponents>
</str:DataStructure>
```

---

## 6. La même conversion en Python

Chaque commande a un équivalent en Python. `convert()` prend les mêmes
réglages, avec des noms Python, et renvoie un `ConversionResult` :

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",
    agency_id="IE_CSO",
    dimensions=["SEX", "REGION"],
    output_sdmx="LFS_DSD.xml",
    validate=True,
)
print(result.stats)
```

Sortie attendue :

```text
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

`result.stats` contient aussi les comptes sous forme de nombres, pour qu'un
script puisse les vérifier :

```python
print(result.stats.n_dimensions, result.stats.n_attributes)
```

Sortie attendue :

```text
2 3
```

Un échec lève `Ddi2SdmxError` au lieu de terminer le programme. Le résultat
garde aussi le document SDMX lui-même, dans `result.sdmx_bytes`. La
[référence de `convert`](../reference/api/convert.md) liste chaque argument.

---

## Exercices

!!! example "Scénario"
    L'Office central de statistique veut publier des chiffres sur l'emploi
    selon le sexe. Son équipe de diffusion vous demande une structure SDMX de
    l'enquête sur la population active avec deux dimensions, la situation
    d'emploi et le sexe. Elle doit appartenir à `IE_CSO`, contenir le texte
    des questions, et être vérifiée avant d'arriver au registre.

**Exercice 1 (O1, O2).** Convertissez `LFS.xml` en `LFS_EMP.xml` avec
`EMPLOYMENT_STATUS` et `SEX` comme seules dimensions. Combien d'attributs le
résumé indique-t-il, et quelles sont ces variables ?

??? success "Réponse"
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

**Exercice 2 (O3, O4).** Refaites la conversion de l'exercice 1, cette fois
avec l'agence `IE_CSO`, les questions de `Ireland_LabourSurvey.xml`, et une
validation. Quelles sont les deux lignes de la sortie qui vous montrent que les
deux derniers souhaits de l'équipe de diffusion sont satisfaits ?

??? success "Réponse"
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

**Exercice 3 (O5).** Faites l'exercice 2 en Python, et n'affichez que le
nombre de dimensions et le nombre de questions liées.

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Vous lancez `ddi2sdmx convert --physical LFS.xml` sans `--output-sdmx`. Où va le SDMX ?"
    **A.** Dans `LFS_DSD.xml`, à côté du fichier d'entrée.

    **B.** Dans le terminal (sortie standard).

    **C.** Nulle part : la commande n'affiche que le résumé.

    **D.** Dans `LFS.sdmx.xml`.

    ??? success "Réponse"
        **B.** Sans `--output-sdmx`, le XML va dans la sortie standard : vous
        pouvez donc le canaliser. Le résumé va dans l'erreur standard et ne
        s'y mêle pas.

???+ question "Question 2 (O2) : `LFS.xml` a cinq variables. Vous le convertissez avec `--dimension SEX` seulement. Combien d'attributs la DSD a-t-elle ?"
    **A.** 0

    **B.** 1

    **C.** 3

    **D.** 4

    ??? success "Réponse"
        **D.** Chaque variable qui n'est pas une dimension devient un
        attribut : 5 − 1 = 4.

???+ question "Question 3 (O2) : Vous tapez `--dimension Sex` au lieu de `--dimension SEX`. Que se passe-t-il ?"
    **A.** La conversion s'arrête : variable inconnue.

    **B.** La même chose qu'avec `--dimension SEX` : la casse ne compte pas.

    **C.** `Sex` devient une deuxième dimension, distincte.

    **D.** L'option est ignorée et chaque variable codée devient une dimension.

    ??? success "Réponse"
        **B.** Les noms sont comparés sans tenir compte de la casse ni des
        espaces. Seul un nom qui ne correspond à aucune variable arrête la
        conversion.

???+ question "Question 4 (O3) : Le résumé indique `Questions linked: 0`. Qu'avez-vous oublié ?"
    **A.** `--validate`

    **B.** `--agency`

    **C.** `--questionnaire`

    **D.** `--dimension`

    ??? success "Réponse"
        **C.** Le texte des questions est dans un fichier à part, donné avec
        `--questionnaire`.

???+ question "Question 5 (O4) : Laquelle de ces vérifications `--validate` ne fait-il pas ?"
    **A.** Le schéma officiel SDMX-ML 3.0.

    **B.** Que chaque référence pointe vers quelque chose qui existe.

    **C.** Que les dimensions choisies sont les bonnes pour vos données.

    **D.** Les IDs en double.

    ??? success "Réponse"
        **C.** La validation vérifie que le fichier est du SDMX correct. Savoir
        si la clé convient à vos données, c'est à vous de le décider ;
        [Règles de correspondance](../guide/mapping-rules.md) montre comment la
        vérifier avec un fichier de données.

???+ question "Question 6 (O5) : Comment un script Python apprend-il qu'une conversion a échoué ?"
    **A.** `convert()` renvoie `None`.

    **B.** `convert()` lève `Ddi2SdmxError`.

    **C.** `result.stats.n_dimensions` vaut 0.

    **D.** Le script se termine avec le code 1.

    ??? success "Réponse"
        **B.** En Python, un échec lève `Ddi2SdmxError` ; la ligne de commande
        le transforme en message et en code de sortie.

---

## Faites le point

- [ ] Je peux convertir un fichier DDI-L avec `ddi2sdmx convert --physical` et
  écrire le résultat dans un fichier avec `--output-sdmx`. (O1)
- [ ] Je peux choisir les dimensions avec `--dimension` et dire quelles
  variables deviennent des attributs. (O2)
- [ ] Je peux définir l'agence avec `--agency` et lier les questions avec
  `--questionnaire`. (O3)
- [ ] Je peux valider la sortie avec `--validate` et lire le résumé.
  (O4)
- [ ] Je peux faire la même conversion avec `convert()` et lire
  `result.stats`. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Montrez le fichier.** Après la section 5, ouvrez `LFS_DSD.xml` dans un
      éditeur et trouvez les trois parties : listes de codes, schéma de
      concepts, DSD. Les apprenants qui n'ont jamais vu de SDMX-ML doivent voir
      que c'est du XML ordinaire.
    - **Erreur fréquente :** les apprenants écrivent `--dimension SEX,REGION`.
      C'est un seul nom, qui ne correspond à rien. Répétez plutôt l'option.
    - **Erreur fréquente :** à l'exercice 2, les apprenants oublient
      `--output-sdmx` et obtiennent un écran rempli de XML. Montrez le résumé
      à la fin : il est allé dans l'erreur standard, et le XML dans la sortie
      standard.
    - **Discussion :** demandez pourquoi un registre refuserait `AGENCY`. La
      question mène à la tenue à jour et à la propriété des artefacts, un sujet
      que reprend [Publier dans un registre](../guide/registries.md).
    - **Activité d'approfondissement :** les plus rapides peuvent ajouter
      `--lang en --lang fr` et voir ce qui se passe avec un fichier qui n'a que
      des libellés en anglais ; le module 5 l'explique.
