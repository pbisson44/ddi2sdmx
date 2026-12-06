---
description: >-
  Module 8 du cours ddi2sdmx : choisir les dimensions et ce qu'il faut
  réutiliser avec des règles écrites dans un fichier, trouver la clé à partir
  des données, et prouver que les IDs écrits respectent SDMX.
---

# Module 8 : Règles de correspondance, clé tirée des données et preuves

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Écrire un fichier de règles dont les règles choisissent les
      dimensions, et l'appliquer avec `convert --mapping` à deux vagues d'une
      enquête.
    - **O2.** Vérifier un fichier de règles avec `ddi2sdmx mapping` : dire
      quelle règle a décidé de chaque variable, et trouver les règles qui ne
      correspondent à rien.
    - **O3.** Réutiliser une liste de codes et un concept existants par une
      règle, avec les clés `codelist` et `concept`.
    - **O4.** Choisir les dimensions à partir d'un fichier de données avec
      `--key-from`, et expliquer la clé qu'il trouve.
    - **O5.** Prouver avec `ddi2sdmx prove` que les IDs et les versions écrits
      respectent le schéma SDMX, et dire ce qu'une preuve montre qu'un test ne
      montre pas.

**Prérequis :** [Module 7](module-07-reuse.md)

**Durée :** 45 min en autonomie / 60 min avec instructeur.

**Nouveau dans ce module :** les fichiers de règles (`[[rule]]`, `when`,
`role`, `codelist`, `concept`), `convert --mapping`, `ddi2sdmx mapping`,
`--key-from`, `ddi2sdmx prove`, `convert(key_from=...)`,
`ConversionStats.key`, `Theorem` et `prove()`

---

## 1. Pourquoi des règles plutôt que des listes

Aux modules 4 et 5, vous avez choisi les dimensions avec une liste :
`--dimension SEX --dimension REGION`, ou `dimensions = [...]` dans un fichier
de configuration. Une liste nomme les variables d'un seul fichier. Quand
l'enquête de l'an prochain ajoute, retire ou renomme une variable, la liste ne
convient plus.

`Survey_series.xml` le montre. L'enquête 2025 a `SEX` et `REGION`. L'enquête
2024 a `SEX` et `INCOME`, et pas de région. La liste de 2025 s'arrête sur la
vague 2024 :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --dimension SEX --dimension REGION \
    --output-sdmx series_2024.xml
Unknown dimension variable(s): REGION. Use the DDI-L variable names.
```

L'inverse est pire. La liste de 2024, `--dimension SEX`, fonctionne sur la
vague 2025 sans un mot d'avertissement, et `REGION` devient en silence un
attribut.

Ce que le bureau a décidé n'est pas une liste, mais une règle : « le sexe et la
région identifient une ligne, chaque fois que l'enquête les a ». Un **fichier
de règles** écrit ces règles une fois pour toutes. Chaque vague, et chaque
enquête qui suit les mêmes conventions, peut alors utiliser le même fichier.

---

## 2. Écrivez un fichier de règles

Un fichier de règles est un fichier TOML avec une table `[[rule]]` par règle.
Chaque règle a une table `when`, les conditions que doit remplir une variable,
et un `role`, ce que devient la variable : `"dimension"` ou `"attribute"`.

```toml title="rules.toml"
# Règles pour les enquêtes auprès des ménages du bureau.

# Le sexe identifie chaque tableau publié.
[[rule]]
when = { name = "sex" }
role = "dimension"

# La région aussi, quel que soit le nom de la variable.
[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

# Les nombres comme l'âge ou le revenu décrivent une ligne ; ils ne l'identifient jamais.
[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

Les conditions que vous pouvez mettre dans `when` :

| Condition | Vraie quand | Exemples |
| --- | --- | --- |
| `name` | le nom de la variable correspond à un motif | `"sex"`, `"AGE*"`, `"*income*"` |
| `label` | le libellé de la variable correspond à un motif | `"region*"` |
| `coded` | la variable a une liste de codes (`true`), ou n'en a pas (`false`) | `true` |
| `representation` | la représentation DDI est celle-ci | `"Code"`, `"Numeric"`, `"Text"`, `"DateTime"` |

Comment les règles sont lues :

- Les motifs sont des motifs du shell, sans tenir compte de la casse : `*`
  remplace n'importe quel texte et `?` un seul caractère. `"sex"` correspond à
  `Sex` dans `LFS.xml` et à `SEX` dans `Survey_series.xml`.
- Toutes les conditions d'un même `when` doivent être vraies. La règle 2
  demande un libellé qui commence par « region » **et** une liste de codes.
- Chaque variable prend la **première** règle qu'elle remplit, à partir du
  haut du fichier. L'ordre compte.
- Dès qu'une règle fait d'une variable une dimension, chaque variable à
  laquelle aucune règle ne correspond devient un attribut. La règle 3 dit
  explicitement ce qui arrive aux nombres.

Un fichier sans aucune règle `role = "dimension"` laisse les dimensions telles
qu'elles seraient sans lui : chaque variable codée, ou la clé tirée des
données (section 6). De même pour un fichier dont les règles de dimension ne
correspondent à aucune variable. `ddi2sdmx mapping` et `ddi2sdmx convert` le
disent alors, par exemple
`No dimension rule matches a variable, so the default applies (every coded variable is a dimension).`

---

## 3. Vérifiez un fichier de règles avec `ddi2sdmx mapping`

Avant de convertir, demandez à `ddi2sdmx mapping` ce que les règles font des
variables d'un fichier. Donnez-lui le fichier de règles, le fichier DDI avec
`--physical`, et la vague avec `--physical-instance` quand le fichier en a
plusieurs :

```console
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2024
SEX                  dimension  rule 1
INCOME               attribute  rule 3
Rules that match no variable: 2
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2025
SEX                  dimension  rule 1
REGION               dimension  rule 2
Rules that match no variable: 3
```

Chaque ligne donne le nom d'une variable, ce qu'elle devient, et la règle qui
en a décidé. La dernière ligne liste les règles qui ne correspondent à aucune
variable de cette vague. C'est une remarque, pas une erreur : 2024 n'a pas de
région, et 2025 n'a pas de revenu. Une règle qui ne correspond à rien dans
**tous** les fichiers que vous essayez signale une faute de frappe dans un
motif, ou une règle cachée par une règle précédente.

`LFS.xml` nomme ses variables autrement. Le même fichier fonctionne :

```console
$ ddi2sdmx mapping rules.toml --physical LFS.xml
Employment Status    attribute  no rule
Sex                  dimension  rule 1
Age                  attribute  rule 3
Region               dimension  rule 2
Education Level      attribute  no rule
```

`no rule` veut dire qu'aucune règle ne correspond : la variable devient un
attribut, parce que le fichier nomme des dimensions.

Le fichier est vérifié, types compris, avant toute exécution. Une erreur
arrête la commande, et le message nomme le fichier, la règle et la clé :

```toml title="typo.toml"
[[rule]]
when = { name = "sex" }
role = "dimension"

[[rule]]
when = { label = "region*" }
role = "dimention"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx mapping typo.toml --physical LFS.xml
typo.toml: rule 2, role: Input should be 'dimension' or 'attribute'
```

Une clé inconnue, comme `when = { variable = "sex" }`, un `when` vide et une
référence mal formée l'arrêtent de la même façon. `convert --mapping` fait les
mêmes vérifications.

---

## 4. Convertissez avec `--mapping`

`convert --mapping` applique le fichier. Le même fichier fonctionne maintenant
sur les deux vagues :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --mapping rules.toml \
    --output-sdmx series_2024.xml --validate
Warning: Mapping rules that match no variable: 2.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 0
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --mapping rules.toml \
    --output-sdmx series_2025.xml --validate
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

En 2024, `SEX` est la dimension et `INCOME` un attribut. En 2025, `SEX` et
`REGION` sont les dimensions. L'avertissement est la remarque de la section 3.

Dans un fichier de configuration, la clé est `mapping = "rules.toml"`, un
chemin relatif au fichier de configuration. Les options de la ligne de
commande l'emportent sur le fichier de règles : `--dimension` sur ses
dimensions, `--reuse` et `--reuse-concept` sur ses réutilisations.

---

## 5. Réutilisez avec une règle

Le [Module 7](module-07-reuse.md) faisait pointer une DSD vers une liste de
codes ou un concept existant au lieu d'en écrire une copie. Une règle peut
faire de même pour chaque variable à laquelle elle correspond, avec deux clés
de plus :

- `codelist = "AGENCY:ID(VERSION)"` : la liste de codes à laquelle faire
  référence, pour une variable codée ;
- `concept = "AGENCY:SCHEME(VERSION).ID"` : le concept auquel faire
  référence.

Le bureau a publié la structure de 2024, `series_2024.xml`. Désormais, chaque
enquête doit faire référence à sa liste de codes et à son concept du sexe, au
lieu d'en écrire de nouvelles copies. Ajoutez deux lignes à la règle 1 :

```toml title="rules.toml"
# Règles pour les enquêtes auprès des ménages du bureau.

# Le sexe identifie chaque tableau publié, avec les codes publiés.
[[rule]]
when = { name = "sex" }
role = "dimension"
codelist = "EXAMPLE:CL_SEX(1.0.0)"
concept = "EXAMPLE:CS_SURVEY_2024(1.0.0).SEX"

# La région aussi, quel que soit le nom de la variable.
[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

# Les nombres comme l'âge ou le revenu décrivent une ligne ; ils ne l'identifient jamais.
[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

`mapping` montre la réutilisation au bout de la ligne :

```console
$ ddi2sdmx mapping rules.toml --physical Survey_series.xml \
    --physical-instance pi-2025
SEX                  dimension  rule 1  concept EXAMPLE:CS_SURVEY_2024(1.0.0).SEX  codelist EXAMPLE:CL_SEX(1.0.0)
REGION               dimension  rule 2
Rules that match no variable: 3
```

La liste de codes et le concept doivent exister. Ils ne font pas partie de
l'ensemble commun SDMX intégré à `ddi2sdmx` : donnez donc le fichier qui les
définit avec `--reuse-from`, comme au module 7 :

```console
$ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --mapping rules.toml --reuse-from series_2024.xml \
    --output-sdmx series_2025.xml --validate
Warning: Mapping rules that match no variable: 3.
SDMX validation passed.
...
```

Le message de 2025 ne définit plus que `CL_REGION`, et que les concepts
`REGION` et `OBS_VALUE`. Sa dimension `SEX` fait référence à ceux de 2024 :

<!-- docs-test: excerpt series_2025.xml -->

```xml
<str:Dimension id="SEX" position="1">
  <str:ConceptIdentity>urn:sdmx:...Concept=EXAMPLE:CS_SURVEY_2024(1.0.0).SEX</str:ConceptIdentity>
  <str:LocalRepresentation>
    <str:Enumeration>urn:sdmx:...Codelist=EXAMPLE:CL_SEX(1.0.0)</str:Enumeration>
  </str:LocalRepresentation>
</str:Dimension>
```

Les vérifications du module 7 s'appliquent toujours : une liste de codes
réutilisée doit contenir chaque code qu'utilise la variable.
[Règles de correspondance](../guide/mapping-rules.md) résume la syntaxe.

---

## 6. Les dimensions à partir des données : `--key-from`

Les règles disent ce que le bureau a décidé. Les données disent ce qui
identifie une ligne : les dimensions d'un tableau sont les colonnes qui,
ensemble, distinguent chaque ligne. Donnez à `--key-from` un CSV des données,
et `ddi2sdmx` prend comme dimensions le plus petit ensemble de variables
codées dont les valeurs ne se répètent sur aucune ligne.

Voici un extrait, à titre d'illustration, d'un tableau que l'équipe de
l'enquête sur la population active va publier : les personnes en emploi, en
milliers, selon le sexe et la région, pour trois des huit régions. Nommez les
colonnes comme `inspect` affiche les variables. Comme avec `--dimension`, la
casse, les accents et les espaces ne comptent pas : `SEX` et
`EMPLOYMENT_STATUS` conviendraient aussi :

```csv title="lfs_2020.csv"
Sex,Region,Employment Status,OBS_VALUE
1,01,1,96.4
2,01,1,81.7
1,02,1,382.0
2,02,1,355.9
1,08,1,113.5
2,08,1,98.2
```

Trouvez la clé vous-même avant de lancer la commande :

- `Sex` seul n'identifie pas une ligne : `1` y apparaît trois fois. `Region`
  non plus : `01` y apparaît deux fois.
- `Employment Status` vaut `1` (Employed, en emploi) sur chaque ligne. Il ne
  distingue aucune ligne.
- `Sex` et `Region` ensemble diffèrent sur chaque ligne.
- `OBS_VALUE` n'est pas une variable de `LFS.xml` : elle n'est donc pas
  examinée.

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_2020.csv --output-sdmx LFS_DSD.xml --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 0
Key from data  : Sex, Region
```

La ligne `Key from data` nomme la clé trouvée. Sans `--key-from`, les quatre
variables codées seraient toutes des dimensions (module 4). Les données
montrent que deux suffisent. `Employment Status`, et `Education Level`, qui
n'est pas du tout dans les données, deviennent des attributs avec `Age`.

Comment fonctionne la recherche :

- Elle est exacte. Elle examine les ensembles d'une colonne, puis de deux,
  jusqu'à quatre, et garde chaque clé minimale : un ensemble dont on ne peut
  retirer aucune colonne.
- Seules les variables codées peuvent être des dimensions. Parmi les clés de
  même taille, la première dans l'ordre des colonnes l'emporte : le choix est
  donc le même à chaque exécution. La clé est ensuite donnée dans l'ordre du
  fichier DDI, celui des dimensions de la DSD.
- La première ligne nomme les colonnes. Les champs peuvent être séparés par
  des virgules, des points-virgules, des tabulations ou des barres verticales.
- Quand des lignes se répètent, ou qu'aucun ensemble d'au plus quatre
  variables codées n'est unique, la conversion s'arrête et vous demande de
  choisir avec `--dimension`.

Les dimensions que vous donnez vous-même l'emportent : avec `--dimension`, ou
avec un fichier de règles qui fait d'une variable une dimension, `--key-from`
n'est pas utilisé, et un avertissement le dit
(`--key-from lfs_2020.csv is not used: the dimensions are given ...`). Dans un
fichier de configuration, la clé est `key_from`.

En Python, `result.stats.key` contient la clé :

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    agency_id="IE_CSO",
    key_from="lfs_2020.csv",
    output_sdmx="LFS_DSD.xml",
    validate=True,
)
print(result.stats.key)
```

Sortie attendue :

```text
('Sex', 'Region')
```

[Fichiers de configuration](../guide/config.md#les-dimensions-à-partir-des-données)
en dit plus sur les dimensions tirées des données.

---

## 7. Prouvez que les IDs respectent SDMX : `ddi2sdmx prove`

`--validate` vérifie un fichier de sortie, et un test vérifie les entrées
auxquelles quelqu'un a pensé. Ni l'un ni l'autre ne montre que **chaque** ID
que `ddi2sdmx` pourrait écrire est du SDMX valide. `ddi2sdmx prove` le fait :
le solveur Z3 montre, pour toutes les chaînes possibles, que les formes des
IDs et des versions qu'écrit `ddi2sdmx` respectent les motifs du schéma
officiel SDMX-ML 3.0. Il lit les motifs dans les fichiers du schéma fournis
avec `ddi2sdmx`.

Il faut l'extra `proofs` du [Module 2](module-02-install.md) :

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[proofs]"
```

<!-- docs-test: needs z3 -->

```console
$ ddi2sdmx prove
ncname-ids       NCNameIDType         proved
codelist-ids     NCNameIDType         proved
code-ids         IDType               proved
agency-ids       NestedNCNameIDType   proved
default-version  VersionType          proved
rule-id          IDType               proved
rule-ncname      NCNameIDType         proved
rule-agency      NestedNCNameIDType   proved
rule-version     VersionType          proved
```

Chaque ligne donne un théorème, le type SDMX-ML 3.0 dont il parle, et le
verdict :

- Les cinq premiers portent sur ce qu'écrit `ddi2sdmx` : les IDs des
  composantes et des concepts, les IDs des listes de codes (`CL_...`), les IDs
  des codes, les IDs d'agence, et la version par défaut `1.0.0`. Chaque valeur
  de cette forme est valide.
- Les quatre lignes `rule-` portent sur les vérifications que fait
  `--validate` (règles `IM-ID` et `IM-VERSION`). Elles sont prouvées dans les
  deux sens : chaque valeur que la vérification accepte est valide, et chaque
  valeur valide est acceptée. Une vérification ne doit être ni plus permissive
  ni plus stricte que le schéma.

Quand une preuve échoue, `prove` affiche `FAILS` avec un contre-exemple et se
termine avec le code 1. La première fois que `prove` a été lancé, il en a
trouvé un : la vérification des versions acceptait `1.2.3.4`, que le schéma
refuse. Elle accepte maintenant exactement les versions du schéma.

Vous pouvez prouver une vérification à vous en Python. Disons que votre script
de téléversement accepte n'importe quelle version faite de nombres et de
points :

```python
from ddi2sdmx.proofs import Theorem, prove

my_check = Theorem(
    "my-version-check",
    r"\d+(\.\d+)*",
    "VersionType",
    "our upload script",
    both_ways=True,
)
result = prove(my_check)
print(result.proved, result.direction, result.counterexample)
```

Sortie attendue :

```text
False too loose ...
```

`too loose` (trop permissive) veut dire que Z3 a trouvé une valeur que la
vérification accepte et que le schéma refuse, comme `1.1.1.0` : quatre
nombres, alors que SDMX 3.0 en permet au plus trois. `too strict` (trop
stricte) veut dire l'inverse : une valeur valide que la vérification refuse.
La [référence de l'API](../reference/api/mapping.md) liste `Theorem`,
`prove()` et les théorèmes que lance `prove`.

---

## Exercices

!!! example "Scénario"
    Votre bureau publie chaque année l'enquête sur la population active et
    plusieurs petites enquêtes auprès des ménages. L'équipe des métadonnées
    veut un seul fichier de règles pour toutes les enquêtes, des structures
    qui font référence aux listes de codes déjà publiées, pour chaque tableau
    une clé qui correspond aux données, et une réponse pour l'auditeur
    informatique qui demande comment vous savez que chaque ID que vous écrivez
    est du SDMX valide.

**Exercice 1 (O1, O2).** Le bureau décide que le niveau de scolarité ne fait
jamais partie de la clé, et que toute autre variable codée en fait partie.
Écrivez `office.toml` avec deux règles, vérifiez ce qu'il fait de `LFS.xml`,
puis convertissez avec lui `LFS.xml` en `LFS_office.xml`, avec l'agence
`IE_CSO` et une validation. Combien de dimensions la DSD a-t-elle ?

??? success "Réponse"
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

**Exercice 2 (O2).** Copiez `office.toml` dans `swapped.toml` en inversant
l'ordre des deux règles, et relancez `ddi2sdmx mapping` sur `LFS.xml`.
Qu'est-ce qui a changé, et que vous dit la dernière ligne ?

??? success "Réponse"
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

**Exercice 3 (O3).** Faites en sorte que l'enquête sur la population active
fasse elle aussi référence à la liste de codes et au concept du sexe publiés.
Convertissez `LFS.xml` avec le `rules.toml` de la section 5 en `LFS_DSD.xml`,
avec l'agence `IE_CSO` et une validation. Listez ensuite, en Python, les
listes de codes que le message définit encore.

??? success "Réponse"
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

**Exercice 4 (O4).** L'équipe ajoute les chômeurs au tableau. Avant de lancer
quoi que ce soit, dites quelle clé `--key-from` trouvera dans
`lfs_2020_status.csv`. Vérifiez ensuite.

```csv title="lfs_2020_status.csv"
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

??? success "Réponse"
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

**Exercice 5 (O5).** Lancez `ddi2sdmx prove`, et nommez la ligne qui répond à
l'auditeur pour les IDs des listes de codes. Ensuite, le script de
téléversement d'un collègue vérifie les IDs avec `[A-Z][A-Z0-9_]*`. En Python,
prouvez-le par rapport à `NCNameIDType` dans un sens, puis dans les deux sens.
Que veulent dire les deux résultats ?

??? success "Réponse"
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

---

## Quiz

???+ question "Question 1 (O1) : Une variable remplit les conditions de la règle 2 et de la règle 4. Quelle règle décide de ce qu'elle devient ?"
    **A.** La règle 4 : la dernière règle l'emporte.

    **B.** La règle 2 : la première règle qu'elle remplit l'emporte.

    **C.** Aucune : le fichier est refusé.

    **D.** La règle qui a le plus de conditions.

    ??? success "Réponse"
        **B.** Les règles sont essayées à partir du haut, et une variable
        prend la première qu'elle remplit. Mettez les règles précises avant
        les règles générales.

???+ question "Question 2 (O1) : Votre fichier de règles fait de `SEX` une dimension. Aucune règle ne correspond à `Education Level`. Que devient cette variable ?"
    **A.** Une dimension, comme toute variable codée le serait.

    **B.** Un attribut.

    **C.** Rien : elle est laissée hors de la DSD.

    **D.** La conversion s'arrête.

    ??? success "Réponse"
        **B.** Dès que le fichier fait d'une variable une dimension, chaque
        variable à laquelle aucune règle ne correspond devient un attribut.

???+ question "Question 3 (O2) : `ddi2sdmx mapping` se termine par `Rules that match no variable: 2`. Qu'est-ce que cela veut dire ?"
    **A.** La règle 2 a une erreur de syntaxe.

    **B.** La commande a échoué et s'est terminée avec le code 1.

    **C.** Aucune des variables de ce fichier n'a été décidée par la règle 2.

    **D.** La règle 2 a été appliquée deux fois.

    ??? success "Réponse"
        **C.** C'est une remarque dans l'erreur standard, et la commande
        réussit. La règle peut viser une autre enquête, être cachée par une
        règle précédente, ou avoir une faute de frappe dans son motif :
        essayez-la sur les autres fichiers auxquels elle est destinée.

???+ question "Question 4 (O3) : Une règle correspond à chaque variable numérique et a une clé `codelist`. Que se passe-t-il quand vous convertissez `LFS.xml` ?"
    **A.** `Age` fait référence à la liste de codes.

    **B.** La clé `codelist` est ignorée pour `Age`.

    **C.** La conversion s'arrête : la règle réutilise une liste de codes pour
    `Age`, qui n'en a pas.

    **D.** `Age` devient une dimension.

    ??? success "Réponse"
        **C.** Seule une variable codée peut faire référence à une liste de
        codes. Le message nomme la règle par sa place dans le fichier, par
        exemple : `Rule 2 reuses codelist ... for Age, which has no
        codelist.`

???+ question "Question 5 (O3) : Une règle réutilise `EXAMPLE:CL_SEX(1.0.0)`, et vous convertissez sans `--reuse-from series_2024.xml`. Que se passe-t-il ?"
    **A.** La conversion s'arrête : la liste de codes n'est pas dans les
    références.

    **B.** `ddi2sdmx` la télécharge depuis le registre.

    **C.** Une liste `CL_SEX` locale est écrite à la place.

    **D.** La réutilisation est sautée, avec un avertissement.

    ??? success "Réponse"
        **A.** La cible doit être dans l'ensemble commun SDMX intégré ou dans
        un fichier donné avec `--reuse-from`. `ddi2sdmx` ne remplace jamais un
        artefact par un autre qu'il ne peut pas vérifier.

???+ question "Question 6 (O4) : Dans un fichier de données, `Age` diffère sur chaque ligne, tout comme `Sex` et `Region` pris ensemble. Quelles dimensions `--key-from` choisit-il ?"
    **A.** `Age` : c'est la plus petite clé.

    **B.** `Sex` et `Region` : seules les variables codées peuvent être des
    dimensions.

    **C.** `Age`, `Sex` et `Region`.

    **D.** Aucune : il y a deux clés, donc il s'arrête.

    ??? success "Réponse"
        **B.** `Age` seul est une clé, mais il n'a pas de liste de codes.
        `--key-from` prend la plus petite clé faite de variables codées.

???+ question "Question 7 (O4) : Vous donnez `--dimension SEX` et `--key-from lfs_2020.csv`. Quelles sont les dimensions ?"
    **A.** `Sex` et `Region` : les données l'emportent.

    **B.** `SEX` seulement : les dimensions que vous donnez vous-même
    l'emportent.

    **C.** `Sex`, `Region`, et `SEX` une seconde fois.

    **D.** La commande s'arrête : les deux options ne concordent pas.

    ??? success "Réponse"
        **B.** `--key-from` n'est utilisé que si vous ne donnez aucune
        dimension, ni avec `--dimension` ni par une règle. Un avertissement dit
        qu'il n'est pas utilisé, et le résumé n'a pas de ligne `Key from data`.

???+ question "Question 8 (O5) : Que montre `ddi2sdmx prove` que `--validate` ne montre pas ?"
    **A.** Qu'un fichier de sortie est du SDMX valide.

    **B.** Que chaque ID et chaque version des formes qu'écrit `ddi2sdmx`
    respectent les motifs SDMX-ML 3.0, pour toutes les chaînes possibles.

    **C.** Que les dimensions conviennent aux données.

    **D.** Que le registre acceptera le fichier.

    ??? success "Réponse"
        **B.** `--validate` vérifie le fichier que vous avez. Une preuve
        couvre toutes les chaînes, y compris celles qu'aucun test n'a
        essayées.

???+ question "Question 9 (O5) : Une preuve affiche `FAILS (too strict: 'a')`. Qu'est-ce qui ne va pas dans la vérification ?"
    **A.** Elle accepte un ID que le schéma refuse.

    **B.** Elle refuse un ID que le schéma accepte, comme `a`.

    **C.** Z3 a manqué de temps.

    **D.** Rien : trop stricte, c'est sans danger, donc la preuve compte comme
    réussie.

    ??? success "Réponse"
        **B.** `too strict` veut dire qu'une valeur valide est refusée ;
        `too loose`, qu'une valeur non valide est acceptée. Les deux sont des
        échecs, et `prove` se termine avec le code 1.

---

## Faites le point

- [ ] Je peux écrire un fichier de règles dont les règles choisissent les
  dimensions, et l'appliquer à deux vagues avec `convert --mapping`. (O1)
- [ ] Je peux vérifier un fichier de règles avec `ddi2sdmx mapping`, dire
  quelle règle a décidé de chaque variable, et trouver les règles qui ne
  correspondent à rien. (O2)
- [ ] Je peux réutiliser une liste de codes et un concept par une règle, avec
  `codelist` et `concept`. (O3)
- [ ] Je peux choisir les dimensions à partir d'un fichier de données avec
  `--key-from` et expliquer la clé qu'il trouve. (O4)
- [ ] Je peux lancer `ddi2sdmx prove`, lire ses lignes, et dire ce qu'une
  preuve montre qu'un test ne montre pas. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Démonstration : un fichier, deux vagues.** Lancez
      `ddi2sdmx mapping rules.toml` sur `pi-2024`, puis sur `pi-2025`, puis
      sur `LFS.xml`. Le point à faire ressortir : le fichier n'a pas changé,
      les réponses oui, et chaque réponse est juste pour sa vague.
    - **Erreur fréquente :** `[rule]` au lieu de `[[rule]]`. Symptôme :
      `rules.toml: rule: Input should be a valid list`. Les doubles crochets
      ajoutent une table à une liste de règles.
    - **Erreur fréquente :** une règle de dimension dont le motif ne
      correspond à aucune variable, comme `name = "SEXE"` sur un fichier
      anglais. Symptôme : `Rules that match no variable: 1`, puis `No
      dimension rule matches a variable, so the default applies (every coded
      variable is a dimension).` La DSD est quand même convertie, avec les
      dimensions par défaut.
    - **Discussion :** les règles disent ce que veut le bureau, les données
      disent ce qui identifie une ligne. Demandez quoi faire quand elles ne
      concordent pas, par exemple quand une règle fait de `Education Level`
      une dimension, mais que le tableau a une ligne par sexe et par région.
      Ni `--validate` ni `prove` ne peuvent le détecter.
    - **Activité d'approfondissement :** les apprenants qui finissent vite
      écrivent un fichier de règles selon les conventions de leur propre
      bureau, et lancent `ddi2sdmx mapping` sur `LFS.xml` et sur les deux
      vagues de `Survey_series.xml`, jusqu'à ce que chaque règle corresponde à
      une variable dans au moins l'un d'eux. Ou bien ils prouvent la
      vérification des IDs d'agence de leur propre script de téléversement
      par rapport à `NestedNCNameIDType`.
