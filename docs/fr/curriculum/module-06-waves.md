---
description: >-
  Module 6 du cours ddi2sdmx : lister les vagues d'un fichier de série,
  convertir une vague ou toutes les vagues, ajouter un flux de données et garder
  un fichier de configuration par vague.
---

# Module 6 : Vagues d'enquête et séries

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Distinguer un fichier de série d'un fichier à une seule vague,
      lister ses vagues avec `ddi2sdmx inspect`, et regarder une vague avec
      `inspect --physical-instance`.
    - **O2.** Convertir une vague avec `convert --physical-instance`, par son ID
      ou par son libellé, et dire comment s'appelle sa DSD.
    - **O3.** Dire ce qu'écrit la conversion d'un fichier de série sans
      `--physical-instance`, et repérer son avertissement.
    - **O4.** Ajouter un flux de données (Dataflow) avec `--dataflow` ou
      `--dataflow-id`, et garder un fichier de configuration par vague.
    - **O5.** Convertir toutes les vagues en Python, dans une boucle sur
      `inspect_file().waves`.

**Prérequis :** [Module 5](module-05-languages-formats-config.md)

**Durée :** 30 min en autonomie / 45 min avec instructeur.

**Nouveau dans ce module :** `inspect --physical-instance`,
`convert --physical-instance`, `--dataflow`, `--dataflow-id`,
`convert(physical_instance=..., dataflow=...)`, `Inspection.waves`,
`ConversionResult.structure`

---

## 1. Ce qu'est un fichier de série

Une enquête menée chaque année ou chaque trimestre produit un fichier de
données par cycle : une **vague**. DDI-L décrit chaque fichier de données comme
un **PhysicalInstance** ; le DDI-L d'une enquête répétée contient donc un
PhysicalInstance par vague, par année ou par trimestre. C'est un **fichier de
série**.

Certains fichiers de série regroupent les études dans un **Group** DDI-L : la
série de l'Enquête sur la population active de l'Irlande, dans le dépôt du
projet (`demo/Ireland_LFS_Series.xml`), a une étude par année, avec un
PhysicalInstance par trimestre, 22 en tout. D'autres, comme
`Survey_series.xml`, contiennent plusieurs PhysicalInstances côte à côte.
`ddi2sdmx` traite les deux de la même façon : ce qui compte, c'est le nombre de
PhysicalInstances.

Les variables, les listes de codes et les concepts sont décrits une seule fois,
et partagés. Chaque PhysicalInstance liste les variables de son propre fichier
de données, par un DataRelationship. Les vagues peuvent donc différer : une
question ajoutée en 2025 est une variable de la vague 2025 seulement.

`inspect` liste les vagues :

```console
$ ddi2sdmx inspect Survey_series.xml
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 3

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Survey 2024
  pi-2025                                      2  Survey 2025

Components (3, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sex of person
  attr      INCOME                       Numeric      -      1  Total income
  dim       REGION                       Code         2      1  Region
```

Le tableau des vagues (`Waves`) a une ligne par PhysicalInstance : l'ID à
donner à `--physical-instance`, le nombre de variables de la vague, et son
libellé (le titre de la vague dans le fichier DDI-L).
La ligne `Variables` et le tableau des composantes (`Components`) comptent tout
le fichier : trois variables, alors que chaque vague en a deux. Les deux vagues
partagent `SEX` :

| Variable | `pi-2024` (Survey 2024) | `pi-2025` (Survey 2025) |
| --- | --- | --- |
| `SEX` | oui | oui |
| `INCOME` | oui | non |
| `REGION` | non | oui |

`LFS.xml`, du module 4, n'est pas une série : son tableau des vagues a une seule
ligne.

---

## 2. Regardez une vague

Pour voir ce que contient une vague, donnez son ID à
`inspect --physical-instance` :

```console
$ ddi2sdmx inspect Survey_series.xml --physical-instance pi-2025
File      : Survey_series.xml (DDI-L 3.3)
Agency    : ca.example
Variables : 2

Waves (2) — use with --physical-instance
  ID                                        VARS  LABEL
  pi-2024                                      2  Survey 2024
  pi-2025                                      2  Survey 2025

Components (2, 2 dimensions by default) — use NAME with --dimension
  ROLE      NAME                         TYPE     CODES MERGED  LABEL
  dim       SEX                          Code         2      1  Sex of person
  dim       REGION                       Code         2      1  Region
```

`Variables` et le tableau des composantes ne décrivent plus que la vague 2025 :
`SEX` et `REGION`, sans `INCOME`. Le tableau des vagues liste toujours chaque
vague : vous voyez donc les autres. La ligne `Agency` donne l'agence de la
vague choisie.

---

## 3. Convertissez une vague

Une vague est un fichier de données : elle a donc sa propre DSD. Donnez la
vague à `convert` avec `--physical-instance` :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --output-sdmx survey_2025.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Seules les variables de cette vague sont utilisées : deux variables, deux
dimensions.

Sans vague, l'ID de la DSD vient du nom du fichier, comme au module 4. Avec
une vague, la DSD prend le libellé de la vague : son nom est le libellé, et son
ID est le libellé transformé en ID SDMX (en majuscules, avec un trait de
soulignement à la place des espaces, sans accents). L'ID utilise le premier
libellé de la vague dans le fichier, quel que soit `--lang` : la même vague a
toujours le même ID. Le schéma de concepts suit
l'ID de la DSD :

<!-- docs-test: excerpt survey_2025.xml -->

```xml
<str:ConceptScheme id="CS_SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Concepts for SURVEY_2025</com:Name>
  ...
</str:ConceptScheme>
...
<str:DataStructure id="SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Survey 2025</com:Name>
  ...
</str:DataStructure>
```

Les deux vagues donnent donc deux DSD, `SURVEY_2024` et `SURVEY_2025`, qui
peuvent coexister dans un même registre. Si votre bureau a une règle de
nommage, ou si le registre a déjà la DSD sous un autre ID, fixez l'ID avec
`--dsd-id`.

---

## 4. Donnez la vague par son libellé

L'ID d'une vague est souvent un code ou un long UUID, difficile à retenir. Vous
pouvez plutôt donner le libellé de la vague, dans n'importe quelle langue du
fichier, en majuscules ou en minuscules. Mettez-le entre guillemets, car il
contient une espace :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance "enquête 2025" \
    --agency EXAMPLE --output-sdmx survey_2025.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
...
```

La sortie est le même fichier, octet pour octet, qu'avec `pi-2025` : la DSD est
toujours `SURVEY_2025`, nommée « Survey 2025 ». C'est vrai octet pour octet
parce que l'heure de l'en-tête est fixée ici : le cours s'exécute avec
`SOURCE_DATE_EPOCH` défini. Sans elle, deux exécutions diffèrent par leur
heure `Prepared` ; le module 10 montre comment la fixer.

L'ID, lui, se compare autrement : il doit correspondre exactement, casse
comprise. Une vague qui ne correspond à rien arrête la conversion, et le
message liste les IDs :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance PI-2025 \
    --agency EXAMPLE --output-sdmx survey_2025.xml
'PI-2025' is not a wave in this file. Use one of these IDs:
  pi-2024  Survey 2024
  pi-2025  Survey 2025
```

Si deux vagues ont le même libellé, ce libellé correspond à plusieurs vagues et
la conversion s'arrête aussi : donnez l'ID. [Convertir une étude](../guide/convert.md)
en dit plus sur les fichiers de série.

---

## 5. Sans `--physical-instance`

Omettez `--physical-instance` sur un fichier de série, et `ddi2sdmx` met les
variables de toutes les vagues dans une seule DSD. Il vous avertit :

```console
$ ddi2sdmx convert --physical Survey_series.xml \
    --agency EXAMPLE --output-sdmx survey_all.xml --validate
Warning: Survey_series.xml has 2 waves (PhysicalInstances); all their variables go into one DSD. Choose one with physical_instance=... (--physical-instance), or list them with 'ddi2sdmx inspect'.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 3
Codelists      : 2
Dimensions     : 2
Attributes     : 1
Questions linked: 0
```

La DSD a `SEX` et `REGION` comme dimensions et `INCOME` comme attribut. Son ID
vient du nom du fichier : `SURVEY_SERIES`. C'est du SDMX valide, mais il ne
décrit aucun des deux fichiers de données : les données de 2024 n'ont pas de
colonne `REGION`, donc aucune de leurs lignes n'a de clé complète, et les
données de 2025 n'ont pas d'`INCOME`.

L'avertissement n'est pas une erreur. Le code de sortie est 0, et un script
continue. Lisez les avertissements qu'affiche une conversion, ou donnez
toujours la vague.

---

## 6. Un flux de données pour chaque vague

Une DSD décrit la forme d'un jeu de données. Un **flux de données** (Dataflow)
nomme les données publiées sous cette forme : les registres et les plateformes
comme la .Stat Suite chargent et diffusent les données par flux de données ;
chaque vague que vous publiez doit donc en avoir un. `--dataflow` écrit un flux
de données qui pointe vers la DSD :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --dataflow --output-sdmx survey_2025.xml --validate
SDMX validation passed.
...
```

Le résumé n'en parle pas. Il est à la fin du fichier :

<!-- docs-test: excerpt survey_2025.xml -->

```xml
<str:Dataflow id="DF_SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  <com:Name xml:lang="en">Survey 2025</com:Name>
  <str:Structure>urn:sdmx:...DataStructure=EXAMPLE:SURVEY_2025(1.0.0)</str:Structure>
</str:Dataflow>
```

Son ID est `DF_` suivi de l'ID de la DSD, et son nom est le libellé de la
vague. `--dataflow-id` fixe un autre ID. En ligne de commande, cette option
écrit le flux de données même sans `--dataflow` :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --dataflow-id DF_SVY_2025 \
    --output-sdmx survey_2025.xml --validate
SDMX validation passed.
...
```

En Python, passez `dataflow=True` pour écrire le flux de données, et ajoutez
`dataflow_id=` pour fixer son ID.

---

## 7. Un fichier de configuration par vague

Chaque vague est une conversion à part, avec son propre fichier de sortie, son
propre flux de données, et parfois ses propres dimensions : la vague 2024 n'a
pas de `REGION`. Donnez à chaque vague son propre fichier de configuration
([Module 5](module-05-languages-formats-config.md)) : chaque choix est ainsi
consigné, et la conversion se refait de la même façon l'an prochain :

```toml title="survey_2024.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2024"
dimensions = ["SEX"]
dataflow = true
validate = true
output_sdmx = "survey_2024_DSD.xml"
```

```toml title="survey_2025.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "survey_2025_DSD.xml"
```

```console
$ ddi2sdmx convert --config survey_2024.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
$ ddi2sdmx convert --config survey_2025.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

`Codelists` compte les listes de codes de chaque DSD : la vague 2024 n'a pas
de région, donc sa DSD n'a que `CL_SEX`.

Chaque vague a maintenant sa propre DSD, avec les seules variables de cette
vague :

```mermaid
--8<-- "docs/figures/fr/series-waves.mmd"
```

Quand la vague 2026 arrive, copiez le fichier 2025, puis changez la vague et le
nom de sortie. Vous pourriez garder un seul fichier de configuration et donner
la vague en ligne de commande (`--physical-instance pi-2024 --output-sdmx ...`),
mais le choix ne serait alors pas consigné. `ddi2sdmx batch` lance plusieurs
fichiers de configuration en une seule commande : voyez
[Plusieurs conversions](../guide/batch.md).

---

## 8. Toutes les vagues en Python

En Python, `inspect_file()` donne les vagues ([Module 3](module-03-inspect.md)),
et `convert()` prend la vague dans `physical_instance=`. Une boucle les
convertit toutes :

```python
from ddi2sdmx import convert
from ddi2sdmx.inspection import inspect_file

info = inspect_file("Survey_series.xml")
for wave in info.waves:
    result = convert(
        "Survey_series.xml",
        physical_instance=wave.id,
        agency_id="EXAMPLE",
        lang=["en", "fr"],
        dataflow=True,
        output_sdmx=f"{wave.id}_DSD.xml",
        validate=True,
    )
    print(wave.id, result.structure.dsd_id, result.structure.dataflow_id)
```

Sortie attendue :

```text
pi-2024 SURVEY_2024 DF_SURVEY_2024
pi-2025 SURVEY_2025 DF_SURVEY_2025
```

Chaque vague a `id`, `label` et `n_variables`. `result.structure` contient ce
qui a été écrit, quel que soit le format : ici, l'ID de la DSD et celui du flux
de données.

Chaque appel à `convert()` relit le fichier. Ici, cela ne prend aucun temps,
mais une grosse série prend des secondes à lire : ajoutez `cache_dir="cache"`,
et chaque appel après le premier réutilise le document déjà lu
([Plusieurs conversions](../guide/batch.md)). Le script
`demo/demo_lfs_quarterly.py`, dans le dépôt du projet, lit la série LFS
irlandaise une seule fois avec `parse_document()` et construit lui-même la DSD
de chaque vague.

---

## Exercices

!!! example "Scénario"
    Votre bureau mène chaque année une petite enquête auprès des ménages.
    L'équipe d'enquête garde toutes les vagues dans un seul fichier DDI-L,
    `Survey_series.xml`. L'équipe de diffusion veut une structure bilingue par
    année, qui appartient à `EXAMPLE`, chacune avec un flux de données dont l'ID
    suit la règle du registre : `DF_SVY_` suivi de l'année.

**Exercice 1 (O1).** Sans ouvrir le XML, trouvez quelles variables sont dans
la vague 2024, et lesquelles sont dans la vague 2025.

??? success "Réponse"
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

**Exercice 2 (O2).** Convertissez la vague 2024 en la donnant par son libellé
français, en anglais et en français, avec l'agence `EXAMPLE` et une validation,
dans `svy_2024.xml`. Quels sont l'ID et les noms de la DSD ? Vérifiez ensuite
en Python que donner l'ID à la place donne les mêmes octets.

??? success "Réponse"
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

**Exercice 3 (O3).** Le script d'un collègue lance cette commande, voit
`SDMX validation passed.` et envoie `survey.xml` à l'équipe du registre.
Qu'est-ce qui ne va pas dans `survey.xml`, quelle ligne de la sortie le dit, et
comment corriger le problème ?

```bash
ddi2sdmx convert --physical Survey_series.xml --agency EXAMPLE \
    --output-sdmx survey.xml --validate
```

??? success "Réponse"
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

**Exercice 4 (O4).** Écrivez `svy_2025.toml` pour la vague 2025 : anglais et
français, agence `EXAMPLE`, `SEX` et `REGION` comme dimensions, un flux de
données `DF_SVY_2025`, une validation, sortie `svy_2025.xml`. Lancez-le, et
vérifiez que le flux de données est dans le fichier.

??? success "Réponse"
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

**Exercice 5 (O5).** En Python, convertissez chaque vague de
`Survey_series.xml` en anglais et en français, avec l'agence `EXAMPLE`, une
validation et les flux de données `DF_SVY_2024` et `DF_SVY_2025`, dans
`svy_2024.xml` et `svy_2025.xml`. Affichez l'ID de la DSD et l'ID du flux de
données de chaque vague. L'année, ce sont les quatre derniers caractères de
l'ID de la vague.

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Qu'est-ce qui fait de `Survey_series.xml` un fichier de série ?"
    **A.** Ses libellés sont en anglais et en français.

    **B.** Il contient plus d'un PhysicalInstance : un par vague.

    **C.** Ses variables ont des listes de codes.

    **D.** Son nom se termine par `_series`.

    ??? success "Réponse"
        **B.** Un fichier de série a un PhysicalInstance par vague, par année
        ou par trimestre, côte à côte ou dans un Group DDI-L. `inspect` les
        liste dans son tableau des vagues.

???+ question "Question 2 (O1) : `inspect Survey_series.xml` affiche `Variables : 3`, mais avec `--physical-instance pi-2024` il affiche `Variables : 2`. Pourquoi ?"
    **A.** La vague 2024 contient une erreur.

    **B.** Sans vague, `inspect` compte tout le fichier ; avec une vague,
    seulement les variables de cette vague.

    **C.** `inspect` compte les listes de codes, pas les variables.

    **D.** La seconde commande ne lit que la moitié du fichier.

    ??? success "Réponse"
        **B.** Le fichier a trois variables ; chaque vague en utilise deux.

???+ question "Question 3 (O2) : Vous convertissez la vague `pi-2025`, dont le libellé est Survey 2025, sans `--dsd-id`. Quel est l'ID de la DSD ?"
    **A.** `SURVEY_SERIES`

    **B.** `pi-2025`

    **C.** `SURVEY_2025`

    **D.** `DSD_PI_2025`

    ??? success "Réponse"
        **C.** Avec une vague, la DSD prend le libellé de la vague comme nom
        et, transformé en ID SDMX, comme ID. `SURVEY_SERIES`, tiré du nom du
        fichier, est l'ID sans vague.

???+ question "Question 4 (O2) : Laquelle de ces options ne choisit pas la vague 2025 ?"
    **A.** `--physical-instance pi-2025`

    **B.** `--physical-instance "Enquête 2025"`

    **C.** `--physical-instance PI-2025`

    **D.** `--physical-instance "survey 2025"`

    ??? success "Réponse"
        **C.** L'ID doit correspondre exactement, casse comprise. Un libellé
        correspond dans n'importe quelle langue du fichier, sans tenir compte
        de la casse.

???+ question "Question 5 (O2) : Vous convertissez la vague 2024 avec `--dimension SEX --dimension REGION`. Que se passe-t-il ?"
    **A.** `REGION` devient une dimension sans codes.

    **B.** La conversion s'arrête : `REGION` n'est pas une variable de cette
    vague.

    **C.** `REGION` est ignorée, avec un avertissement.

    **D.** Les deux vagues sont fusionnées dans une seule DSD.

    ??? success "Réponse"
        **B.** Seules les variables de la vague sont utilisées, donc `REGION`
        est inconnue : `Unknown dimension variable(s): REGION.` C'est pourquoi
        chaque vague a besoin de ses propres paramètres.

???+ question "Question 6 (O3) : Vous convertissez `Survey_series.xml` sans `--physical-instance`. Que se passe-t-il ?"
    **A.** La conversion s'arrête et demande une vague.

    **B.** Seule la première vague est convertie.

    **C.** Une DSD est écrite par vague.

    **D.** Les variables des deux vagues vont dans une seule DSD, avec un
    avertissement, et le code de sortie est 0.

    ??? success "Réponse"
        **D.** C'est un avertissement, pas une erreur : un script continue
        donc. La DSD ne convient aux données d'aucune des deux vagues.

???+ question "Question 7 (O4) : En ligne de commande, vous donnez `--dataflow-id DF_SVY_2025` sans `--dataflow`. Que contient la sortie ?"
    **A.** Aucun flux de données : il manque `--dataflow`.

    **B.** Un flux de données `DF_SVY_2025` qui pointe vers la DSD.

    **C.** Un flux de données `DF_SURVEY_2025`.

    **D.** Rien : la commande échoue.

    ??? success "Réponse"
        **B.** En ligne de commande, `--dataflow-id` écrit le flux de données
        même sans `--dataflow`. En Python, passez aussi `dataflow=True`.

???+ question "Question 8 (O4) : La vague 2026 arrive. Vous gardez un fichier de configuration par vague. Que faites-vous ?"
    **A.** Modifier `survey_2025.toml` pour qu'il pointe vers la vague 2026.

    **B.** Copier `survey_2025.toml` dans `survey_2026.toml`, changer la vague
    et le nom de sortie, et le lancer.

    **C.** Retirer `physical_instance` pour que toutes les vagues aillent dans
    une seule DSD.

    **D.** Taper les paramètres de 2026 en ligne de commande chaque fois.

    ??? success "Réponse"
        **B.** Le fichier 2025 reste tel quel : la structure 2025 peut donc
        être reconstruite de la même façon, et les choix de 2026 sont
        consignés eux aussi.

???+ question "Question 9 (O5) : En Python, où trouvez-vous les IDs des vagues à parcourir dans la boucle ?"
    **A.** `inspect_file("Survey_series.xml").waves`, chacune avec `.id` et
    `.label`.

    **B.** `convert("Survey_series.xml").stats.waves`

    **C.** `load_config("Survey_series.xml")`

    **D.** `result.structure.dsd_id`

    ??? success "Réponse"
        **A.** `inspect_file()` lit le fichier et liste chaque vague. Donnez
        chaque `wave.id` à `convert(physical_instance=...)`.

---

## Faites le point

- [ ] Je peux distinguer un fichier de série d'un fichier à une seule vague,
  lister ses vagues avec `inspect`, et regarder une vague avec
  `inspect --physical-instance`. (O1)
- [ ] Je peux convertir une vague avec `--physical-instance`, par son ID ou par
  son libellé, et dire comment s'appelle sa DSD. (O2)
- [ ] Je peux dire ce qu'écrit la conversion d'un fichier de série sans
  `--physical-instance`, et repérer son avertissement. (O3)
- [ ] Je peux ajouter un flux de données avec `--dataflow` ou `--dataflow-id`,
  et garder un fichier de configuration par vague. (O4)
- [ ] Je peux convertir toutes les vagues en Python avec `inspect_file().waves`
  et `convert(physical_instance=...)`. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Ouvrez le fichier.** Avant la section 1, ouvrez `Survey_series.xml` et
      suivez `pi-2024` jusqu'à son DataRelationship `dr-2024`, puis jusqu'aux
      variables `v-sex` et `v-income`. Les apprenants voient que chaque
      variable est écrite une seule fois, et que chaque vague pointe vers les
      siennes.
    - **Erreur fréquente :** les apprenants tapent l'ID en majuscules,
      `PI-2025`. Le symptôme : `'PI-2025' is not a wave in this file`. Le
      message liste les IDs à copier.
    - **Erreur fréquente :** un script convertit un fichier de série sans
      `--physical-instance`. Le symptôme : une DSD nommée `SURVEY_SERIES`, avec
      les variables de toutes les vagues, et un avertissement que personne n'a
      lu.
    - **Erreur fréquente :** les apprenants copient la configuration 2025 pour
      2024 et gardent `REGION`. Le symptôme :
      `Unknown dimension variable(s): REGION.`
    - **Discussion :** une DSD par vague, ou une seule DSD pour toute la série,
      avec une dimension temporelle ? Demandez quand chaque choix convient. La
      réponse tient à une question : les variables changent-elles d'une vague
      à l'autre ?
    - **Activité d'approfondissement :** les apprenants qui finissent vite
      peuvent lancer les deux fichiers de configuration de la section 7 avec
      une seule commande `ddi2sdmx batch`
      ([Plusieurs conversions](../guide/batch.md)), ou ajouter
      `cache_dir="cache"` à la boucle de la section 8 et afficher
      `result.stats.from_cache` pour chaque vague.
