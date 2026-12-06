---
description: >-
  Module 7 du cours ddi2sdmx : trouver des listes de codes et des concepts
  existants avec suggest, y faire référence au lieu d'en écrire des copies, et
  garder ce choix dans un fichier de configuration.
---

# Module 7 : Réutiliser des listes de codes et des concepts existants

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Dire pourquoi un bureau de statistique fait référence à des
      listes de codes et à des concepts existants au lieu d'en écrire ses
      propres copies, et nommer ceux que `ddi2sdmx` intègre.
    - **O2.** Trouver des candidats avec `ddi2sdmx suggest`, et lire sa
      sortie : le score, la justification et les lignes à coller.
    - **O3.** Faire référence à un concept existant avec `--reuse-concept` et
      à une liste de codes existante avec `--reuse`, et dire ce qui change
      dans la sortie SDMX.
    - **O4.** Réutiliser une liste de codes écrite par une autre conversion
      avec `--reuse-from`, et expliquer pourquoi une réutilisation est
      refusée.
    - **O5.** Garder les choix de réutilisation dans un fichier de
      configuration avec `reuse_from`, `reuse_codelists` et `reuse_concepts`.

**Prérequis :** [Module 6](module-06-waves.md)

**Durée :** 30 min en autonomie / 45 min avec instructeur.

**Nouveau dans ce module :** `ddi2sdmx suggest`, `--reuse`, `--reuse-concept`,
`--reuse-from`, les clés de configuration `reuse_from`, `reuse_codelists` et
`reuse_concepts`, `suggest --ai` (un premier aperçu)

---

## 1. Pourquoi réutiliser

Convertissez dix enquêtes une à une, et le registre contient dix listes de
codes pour le sexe : une par enquête, chacune avec sa propre agence et sa
propre version, certaines avec `1` et `2`, d'autres avec `M` et `F`. Un
utilisateur qui veut mettre deux tableaux côte à côte doit vérifier à la main
que les codes veulent dire la même chose. Quand les deux structures font
référence à **une seule** liste de codes, tout outil SDMX le sait.

Vous pouvez réutiliser à partir de deux sources :

- **L'ensemble commun SDMX.** Les lignes directrices de SDMX sur le contenu
  (Content-Oriented Guidelines) définissent des concepts transversaux
  (`FREQ`, `OBS_VALUE`, `TIME_PERIOD`...) et des listes de codes (`CL_FREQ`,
  `CL_OBS_STATUS`, `CL_SEX`...), qui appartiennent à l'agence `SDMX`. Les
  utilisateurs de données du monde entier les connaissent.
- **Celles de votre bureau.** Une seule `CL_REGION`, tenue à jour dans votre
  registre, que chaque enquête utilise. Quand une région s'ajoute, vous
  modifiez une liste de codes, et non dix.

`ddi2sdmx` intègre une partie de l'ensemble commun SDMX, en version 1.0 :

| Intégré | Ce qu'il contient |
| --- | --- |
| `SDMX:CL_FREQ(1.0)` | Fréquence : `A` annuelle, `Q` trimestrielle, `M` mensuelle... |
| `SDMX:CL_OBS_STATUS(1.0)` | Statut de l'observation : `E` valeur estimée, `P` valeur provisoire... |
| `SDMX:CL_CONF_STATUS(1.0)` | Statut de confidentialité |
| `SDMX:CL_DECIMALS(1.0)`, `SDMX:CL_UNIT_MULT(1.0)` | Décimales, multiplicateur d'unité |
| `SDMX:CROSS_DOMAIN_CONCEPTS(1.0)` | 12 concepts, comme `FREQ`, `OBS_VALUE`, `OBS_STATUS`, `TIME_PERIOD`, `UNIT_MEASURE` |

Tout le reste, comme la `CL_SEX` de SDMX ou la `CL_REGION` de votre bureau,
vient d'un fichier SDMX-ML que vous lui donnez (section 4).

Une référence s'écrit `AGENCY:ID(VERSION)` pour une liste de codes, par
exemple `SDMX:CL_FREQ(1.0)`, et `AGENCY:SCHEME(VERSION).CONCEPT` pour un
concept, par exemple `SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE`. `ddi2sdmx`
n'en substitue jamais une de lui-même : `suggest` propose, et vous choisissez.

---

## 2. Trouver des candidats avec `suggest`

`suggest` lit un fichier de configuration, fait la conversion sans rien
écrire, et compare le résultat aux références. Partez du fichier de
configuration du [Module 5](module-05-languages-formats-config.md), pour la
vague 2025 de `Survey_series.xml` :

```toml title="series.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_DSD.xml"
```

```console
$ ddi2sdmx suggest --config series.toml
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)

# Paste into the config, keeping the ones you agree with:
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

Chaque proposition tient sur une ligne : le **score** (1.00 est le plus sûr),
le type, votre ID local, la référence à utiliser à la place, et, entre
parenthèses, la **justification**. Après les propositions viennent les lignes
à coller dans le fichier de configuration (section 6).

Ce que compare `suggest` :

- **Une liste de codes** est proposée quand chaque ID de code qu'elle utilise
  se trouve dans la liste de codes de référence, et qu'au moins la moitié de
  ces codes y portent le même nom (les noms sont comparés sans tenir compte de
  la casse, des accents ni de la ponctuation). Elle est aussi proposée quand
  les IDs des codes sont exactement les mêmes. La justification indique
  combien de codes s'y trouvent et combien de noms concordent. Le score est la
  part des noms qui concordent ; quand les IDs des codes sont exactement les
  mêmes, ils comptent pour la moitié du score.
- **Un concept** est proposé quand un concept de référence a le même ID
  (score 1.00) ou, à défaut, le même nom (score 0.80).

Vous obtenez la meilleure proposition pour chaque liste de codes locale et
chaque composante. Ici, la mesure, `OBS_VALUE`, a l'ID du concept SDMX.
Aucune liste de codes n'est proposée, à cause de la vérification des noms.
`SDMX:CL_DECIMALS(1.0)` a les codes `1` et `2`, mais ils s'appellent One et
Two, et non Male et Female. `SDMX:CL_FREQ(1.0)` a les codes `N` et `S`, mais
ils veulent dire « à la minute » et « semestrielle », et non « Nord » et
« Sud ».

Un score est un indice, pas une décision. Deux listes de codes peuvent
partager leurs codes et vouloir dire des choses différentes ; lisez les noms
avant d'en accepter une.

---

## 3. Faire référence à un concept avec `--reuse-concept`

Acceptez la proposition. `--reuse-concept` prend `LOCAL=REF` : l'ID de la
composante, puis la référence. Mettez le tout entre guillemets doubles, car
les parenthèses ont un sens pour le shell :

```console
$ ddi2sdmx convert --config series.toml \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
SDMX validation passed.

--- Conversion summary ---
...
```

Deux choses ont changé dans `series_DSD.xml`. Le schéma de concepts ne
contient plus `OBS_VALUE`, et la mesure fait plutôt référence au concept
SDMX :

<!-- docs-test: excerpt series_DSD.xml -->

```xml
<str:ConceptScheme id="CS_SURVEY_2025" agencyID="EXAMPLE" version="1.0.0">
  ...
  <str:Concept id="SEX">...</str:Concept>
  <str:Concept id="REGION">...</str:Concept>
</str:ConceptScheme>
...
<str:Measure id="OBS_VALUE">
  <str:ConceptIdentity>urn:sdmx:...Concept=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE</str:ConceptIdentity>
</str:Measure>
```

La validation réussit toujours : elle accepte une référence à un artefact hors du
fichier quand vous avez demandé à le réutiliser. `--reuse` fonctionne de la
même façon pour une liste de codes, avec pour `LOCAL` l'ID de la liste de
codes locale, par exemple `CL_SEX`. Répétez l'une ou l'autre option pour en
réutiliser plusieurs.

---

## 4. Réutiliser une liste de codes d'une autre structure

Aucune des listes de codes intégrées ne convient au sexe codé `1` et `2`.
Mais l'enquête sur la population active code le sexe de la même façon.
Convertissez-la d'abord :

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
```

`LFS_DSD.xml` contient `IE_CSO:CL_SEX(1.0.0)` : `1` Male, `2` Female, les
mêmes codes et les mêmes noms que la série. `--reuse-from` ajoute aux
références les listes de codes et les concepts d'un fichier de structure
SDMX-ML : la sortie d'une conversion précédente, comme ici, ou un export de
votre registre.

```console
$ ddi2sdmx suggest --config series.toml --reuse-from LFS_DSD.xml
1.00  codelist  CL_SEX -> IE_CSO:CL_SEX(1.0.0)  (all 2 codes are in it, exactly; 2 of 2 names agree)
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)
1.00  concept   REGION -> IE_CSO:CS_LFS(1.0.0).REGION  (same ID)
1.00  concept   SEX -> IE_CSO:CS_LFS(1.0.0).SEX  (same ID)
...
```

Lisez-la ligne par ligne :

- **`CL_SEX`** : les deux codes sont dans la liste de codes de LFS, qui n'en
  a pas d'autres (« exactly »), et les deux noms concordent. Une
  réutilisation sûre.
- **Concepts `REGION` et `SEX`** : proposés parce que les IDs sont les mêmes.
  C'est une justification faible : « région » veut-il dire la même chose dans
  une enquête irlandaise et dans la vôtre ? C'est à vous de décider.
- **Pas de `CL_REGION`** : les codes `N` et `S` de la série ne sont pas dans
  la liste de codes de LFS (`01` à `08`). Le même nom ne fait pas la même
  liste de codes.

Réutilisez `CL_SEX` et le concept `OBS_VALUE`. `--reuse-from` doit être là
aussi, pour que la conversion puisse vérifier la liste de codes :

```console
$ ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)" \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Le résumé compte les listes de codes écrites : une seule, puisque `CL_SEX` est
maintenant une référence. Pour voir laquelle a été écrite, listez les listes de
codes de la sortie, et ce à quoi chaque composante fait référence. La fin de chaque URN de référence,
après le `=`, est l'`AGENCY:ID(VERSION)` de la cible :

```python
import xml.etree.ElementTree as ET

STR = "{http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure}"


def show(path):
    """Print the codelists a structure holds, then what each component uses."""
    root = ET.parse(path).getroot()
    print("Codelists:", [cl.get("id") for cl in root.iter(STR + "Codelist")])
    for part in root.iter():
        concept = part.find(STR + "ConceptIdentity")
        if concept is None:
            continue
        line = f"{part.get('id')}: concept {concept.text.split('=')[1]}"
        codelist = part.find(f"{STR}LocalRepresentation/{STR}Enumeration")
        if codelist is not None:
            line += f", codelist {codelist.text.split('=')[1]}"
        print(line)


show("series_DSD.xml")
```

Sortie attendue :

```text
Codelists: ['CL_REGION']
SEX: concept EXAMPLE:CS_SURVEY_2025(1.0.0).SEX, codelist IE_CSO:CL_SEX(1.0.0)
REGION: concept EXAMPLE:CS_SURVEY_2025(1.0.0).REGION, codelist EXAMPLE:CL_REGION(1.0.0)
OBS_VALUE: concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE
```

Le fichier n'a plus sa propre `CL_SEX` : la dimension `SEX` pointe vers celle
de l'enquête sur la population active. Il en découle deux choses :

- **Le registre doit d'abord contenir la cible.** Chargez `LFS_DSD.xml` avant
  `series_DSD.xml`, sinon le registre refuse une référence qu'il ne peut pas
  résoudre.
- **Les noms viennent avec la liste de codes.** `IE_CSO:CL_SEX(1.0.0)` est en
  anglais seulement : les noms français Homme et Femme ne sont donc plus dans
  votre structure. Avant de réutiliser une liste de codes, vérifiez qu'elle a
  toutes les langues dans lesquelles vous publiez.

---

## 5. Quand une réutilisation est refusée

La conversion vérifie chaque réutilisation avant d'écrire quoi que ce soit.
Oubliez `--reuse-from`, et la liste de codes ne fait pas partie des
références :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config series.toml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)"
Cannot reuse codelist IE_CSO:CL_SEX(1.0.0) for CL_SEX: it is not in the references. Add a file that defines it to reuse_from (--reuse-from on the command line).
```

Le message nomme la clé de configuration et son option en ligne de commande.
La version doit aussi correspondre : `IE_CSO:CL_SEX(1.0)` n'est pas
`IE_CSO:CL_SEX(1.0.0)`, et le message dit alors quelle version les références
contiennent.

Une liste de codes réutilisée doit contenir chaque code qu'utilise la
variable. Sinon, un fichier de données qui utilise les codes manquants ne
pourrait pas être vérifié avec elle :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_REGION=IE_CSO:CL_REGION(1.0.0)"
Cannot reuse codelist IE_CSO:CL_REGION(1.0.0) for CL_REGION: it lacks codes N, S that CL_REGION uses.
```

`suggest` ne l'aurait pas proposée. Les autres refus nomment ce qui ne va pas
de la même façon : une liste de codes ou une composante locale qui n'existe
pas, ou une référence qui n'est pas écrite `AGENCY:ID(VERSION)`.

---

## 6. Garder le choix dans le fichier de configuration

Au prochain trimestre, la même réutilisation doit se refaire. Mettez-la dans
le fichier de configuration, avec les lignes qu'a affichées `suggest`. Trois
clés :

- `reuse_from` : une liste de fichiers SDMX-ML, comme `--reuse-from` ;
- `reuse_codelists` : une table qui associe à chaque ID de liste de codes
  locale une référence, comme `--reuse` ;
- `reuse_concepts` : une table qui associe à chaque ID de composante une
  référence, comme `--reuse-concept`.

```toml title="series.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "series_DSD.xml"
reuse_from = ["LFS_DSD.xml"]
reuse_codelists = { CL_SEX = "IE_CSO:CL_SEX(1.0.0)" }
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

```console
$ ddi2sdmx convert --config series.toml
SDMX validation passed.

--- Conversion summary ---
...
```

```python
show("series_DSD.xml")
```

Sortie attendue :

```text
Codelists: ['CL_REGION']
SEX: concept EXAMPLE:CS_SURVEY_2025(1.0.0).SEX, codelist IE_CSO:CL_SEX(1.0.0)
...
OBS_VALUE: concept SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE
```

La même structure qu'à la section 4, à partir du fichier seul. Comme pour tout
chemin d'un fichier de configuration, `reuse_from` est relatif au fichier
lui-même. `suggest` lit aussi `reuse_from` dans le fichier : vous n'avez donc
plus à lui donner `--reuse-from`.

Une option donnée en ligne de commande remplace toute la table du fichier,
comme le fait `--dimension` : avec `--reuse-concept "SEX=..."` en ligne de
commande, `SEX` est le seul concept réutilisé, et `OBS_VALUE` redevient local.
En Python, `convert()` prend les trois mêmes réglages : voyez la
[référence de `convert`](../reference/api/convert.md).

!!! note "Propositions de Claude"
    `suggest --ai` demande aussi à Claude quelles variables doivent être des
    dimensions, et quelles listes de codes et quels concepts veulent dire la
    même chose qu'une référence, même quand les IDs et les noms diffèrent.
    Seules des métadonnées sont envoyées (noms, libellés et codes), jamais de
    données, et rien n'est envoyé sans `--ai`. Chaque proposition est
    vérifiée comme les vôtres (une liste de codes doit contenir chaque code)
    et affichée en lignes de configuration à relire ; rien n'est appliqué. Il
    faut `pip install 'ddi2sdmx[ai]'` et une clé d'API Anthropic dans
    `ANTHROPIC_API_KEY`.

    <!-- docs-test: skip needs an Anthropic API key and the network -->

    ```bash
    ddi2sdmx suggest --config series.toml --ai
    ```

[Réutiliser listes de codes et concepts](../guide/reuse.md) en dit plus, et la
[référence de la configuration](../reference/configuration.md) liste les clés.

---

## Exercices

!!! example "Scénario"
    Votre bureau publie aussi la vague 2024 de l'enquête. Le registre contient
    déjà la structure de l'enquête sur la population active, et l'équipe du
    registre veut que chaque enquête qui code le sexe `1` et `2` utilise la
    liste de codes de cette enquête, `IE_CSO:CL_SEX(1.0.0)`, ainsi que le
    concept SDMX pour la valeur de l'observation. Elle veut le tout dans un
    fichier de configuration que l'équipe peut relancer.

**Exercice 1 (O1, O2).** Écrivez `series_2024.toml` pour la vague 2024
(`pi-2024`, agence `EXAMPLE`, anglais et français, avec validation, sortie
`series_2024_DSD.xml`). Lancez `suggest` dessus, puis de nouveau avec
`--reuse-from LFS_DSD.xml`. Pourquoi la première exécution ne propose-t-elle
aucune liste de codes ?

??? success "Réponse"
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

**Exercice 2 (O3, O4).** Convertissez la vague 2024 en réutilisant `CL_SEX`
de l'enquête sur la population active et `OBS_VALUE` de SDMX. Combien de
listes de codes `series_2024_DSD.xml` contient-il ?

??? success "Réponse"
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

**Exercice 3 (O4).** Une personne de l'équipe veut aussi une seule liste de
codes des régions pour toutes les enquêtes, et lance la vague 2025 avec
`--reuse "CL_REGION=IE_CSO:CL_REGION(1.0.0)" --reuse-from LFS_DSD.xml`. Que
se passe-t-il, et qu'est-ce qui l'aurait avertie avant l'essai ?

??? success "Réponse"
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

**Exercice 4 (O5).** Mettez les choix de l'exercice 2 dans
`series_2024.toml` et lancez-le avec `convert --config` seulement.

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Pourquoi faire référence à `SDMX:CL_FREQ(1.0)` au lieu d'écrire votre propre liste de codes des fréquences ?"
    **A.** Le fichier est plus petit, ce qu'exigent les registres.

    **B.** Les utilisateurs et les outils savent que les codes veulent dire la
    même chose que dans toute autre structure qui l'utilise : les données
    peuvent donc être combinées.

    **C.** SDMX interdit les listes de codes locales pour la fréquence.

    **D.** `--validate` échoue avec une liste de codes locale.

    ??? success "Réponse"
        **B.** La réutilisation est une question de sens : une seule liste de
        codes partagée, et non dix copies qu'il faut comparer à la main. Une
        liste de codes locale reste du SDMX valide.

???+ question "Question 2 (O1) : Lequel de ces éléments n'est pas intégré à `ddi2sdmx` ?"
    **A.** `SDMX:CL_FREQ(1.0)`

    **B.** `SDMX:CL_OBS_STATUS(1.0)`

    **C.** Le concept `OBS_VALUE` de `SDMX:CROSS_DOMAIN_CONCEPTS(1.0)`

    **D.** Une liste de codes pour le sexe

    ??? success "Réponse"
        **D.** Aucune liste de codes pour le sexe n'est intégrée. L'ensemble
        intégré comprend `CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`,
        `CL_OBS_STATUS`, `CL_UNIT_MULT` et les concepts transversaux. Toute
        autre liste de codes vient d'un fichier donné avec `--reuse-from`.

???+ question "Question 3 (O2) : `suggest` affiche `0.50 codelist CL_STATUS -> ...` avec la justification `all 4 codes are in it, exactly; 0 of 4 names agree`. Qu'est-ce que cela veut dire ?"
    **A.** La moitié des codes manquent dans la référence.

    **B.** Les IDs des codes sont les mêmes, mais aucun des noms : vérifiez ce
    que veulent dire les codes avant de la réutiliser.

    **C.** La liste de codes a déjà été réutilisée.

    **D.** C'est une réutilisation sûre : les IDs correspondent exactement.

    ??? success "Réponse"
        **B.** Les IDs des codes sont les mêmes, mais aucun nom ne concorde.
        Des IDs de codes identiques comptent pour la moitié du score, les noms
        qui concordent pour le reste. `1` peut vouloir dire « homme » dans une
        liste et « en emploi » dans une autre.

???+ question "Question 4 (O3) : Vous convertissez en donnant `CL_SEX=IE_CSO:CL_SEX(1.0.0)` à `--reuse`. Que contient la sortie ?"
    **A.** Une `CL_SEX` locale et une référence à `IE_CSO:CL_SEX(1.0.0)`.

    **B.** Une copie de la liste de codes de LFS sous votre propre agence.

    **C.** Pas de `CL_SEX` locale ; la dimension `SEX` fait référence à
    `IE_CSO:CL_SEX(1.0.0)`.

    **D.** Rien ne change tant que vous ne publiez pas dans un registre.

    ??? success "Réponse"
        **C.** La liste de codes réutilisée est omise du message, et la
        référence de la composante à sa liste de codes pointe vers la cible.

???+ question "Question 5 (O3) : Vous tapez `--reuse-concept OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE` dans bash sans guillemets. Que se passe-t-il ?"
    **A.** Cela fonctionne comme avec les guillemets.

    **B.** Le shell s'arrête aux parenthèses avec une erreur de syntaxe.

    **C.** `ddi2sdmx` réutilise tout le schéma de concepts.

    **D.** La version est lue comme `1`.

    ??? success "Réponse"
        **B.** Bash s'arrête avec une erreur de syntaxe : les parenthèses ont
        un sens pour le shell, et `ddi2sdmx` ne s'exécute donc jamais. Mettez
        tout le `LOCAL=REF` entre guillemets doubles.

???+ question "Question 6 (O4) : Avec `CL_SEX=IE_CSO:CL_SEX(1.0.0)` donné à `--reuse`, la conversion s'arrête sur `is not in the references`. Que manque-t-il ?"
    **A.** `--validate`

    **B.** `--reuse-from` avec le fichier qui définit `IE_CSO:CL_SEX(1.0.0)`

    **C.** `--agency IE_CSO`

    **D.** `--reuse-concept SEX=...`

    ??? success "Réponse"
        **B.** `--reuse-from` avec le fichier qui la définit. Seul l'ensemble
        commun SDMX est intégré ; toute autre liste de codes doit venir d'un
        fichier SDMX-ML, comme la sortie de la conversion de LFS.

???+ question "Question 7 (O4) : Pourquoi `ddi2sdmx` refuse-t-il de réutiliser une liste de codes à laquelle manque un code qu'utilise la variable ?"
    **A.** Des données avec ce code ne pourraient pas être vérifiées avec la
    liste de codes.

    **B.** Le registre fusionnerait les deux listes de codes.

    **C.** SDMX limite le nombre de codes.

    **D.** Il ne refuse pas : il ajoute le code manquant.

    ??? success "Réponse"
        **A.** Des données avec ce code ne pourraient pas être vérifiées avec
        la liste de codes. Une liste de codes réutilisée doit contenir chaque
        code qu'utilise la variable, sinon la structure ne conviendrait pas
        aux données mêmes de l'enquête.

???+ question "Question 8 (O5) : `series.toml` définit `reuse_concepts` pour `OBS_VALUE`. Vous le lancez avec `--reuse-concept` pour `SEX` en ligne de commande. Quels concepts sont réutilisés ?"
    **A.** `OBS_VALUE` et `SEX`.

    **B.** `SEX` seulement : la ligne de commande remplace toute la table.

    **C.** `OBS_VALUE` seulement : le fichier l'emporte.

    **D.** Aucun : les deux ne concordent pas, donc la commande échoue.

    ??? success "Réponse"
        **B.** Comme pour `--dimension`, une option donnée en ligne de
        commande remplace le réglage du fichier. Mettez toutes les
        réutilisations en ligne de commande, ou aucune.

---

## Faites le point

- [ ] Je peux dire pourquoi un bureau réutilise des listes de codes et des
  concepts, et nommer ceux qui sont intégrés à `ddi2sdmx`. (O1)
- [ ] Je peux lancer `ddi2sdmx suggest` et lire son score, sa justification
  et ses lignes à coller. (O2)
- [ ] Je peux réutiliser un concept avec `--reuse-concept` et une liste de
  codes avec `--reuse`, et dire ce qui change dans la sortie. (O3)
- [ ] Je peux réutiliser une liste de codes d'une autre structure avec
  `--reuse-from`, et expliquer pourquoi une réutilisation est refusée. (O4)
- [ ] Je peux garder la réutilisation dans un fichier de configuration avec
  `reuse_from`, `reuse_codelists` et `reuse_concepts`. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Montrez le changement.** Ouvrez `series_DSD.xml` avant et après la
      section 4, côte à côte : `CL_SEX` disparaît des listes de codes, et
      l'URN `Enumeration` de la dimension `SEX` change d'agence. Cette seule
      ligne montre ce que veut dire réutiliser.
    - **Erreur fréquente :** pas de guillemets autour de `LOCAL=REF`. Bash
      s'arrête avec une erreur de syntaxe près de la parenthèse ouvrante,
      avant même que `ddi2sdmx` s'exécute. Utilisez des guillemets doubles ;
      ils fonctionnent aussi dans PowerShell.
    - **Erreur fréquente :** la version. L'ensemble commun SDMX est en version
      `1.0` ; `ddi2sdmx` écrit `1.0.0`. `IE_CSO:CL_SEX(1.0)` est refusé :
      `the references have version 1.0.0 only`. Copiez la référence depuis la
      sortie de `suggest`.
    - **Erreur fréquente :** les apprenants ajoutent un seul `--reuse` en
      ligne de commande à un fichier de configuration qui a déjà
      `reuse_codelists`, et perdent les autres. La ligne de commande remplace
      la table.
    - **Discussion :** `suggest` a proposé le concept `REGION` de LFS pour la
      série parce que les IDs concordent. Une région en Irlande est-elle le
      même concept qu'une région dans une enquête canadienne ? Quand un bureau
      devrait-il partager un concept, mais garder sa propre liste de codes ?
    - **Activité d'approfondissement :** les plus rapides peuvent ajouter
      `time_dimension = true` à `series.toml` et relancer `suggest` : un
      deuxième concept SDMX, `TIME_PERIOD`, est proposé. Le module 8 montre
      des règles de correspondance qui font le même choix de réutilisation
      pour toutes les enquêtes à la fois.
