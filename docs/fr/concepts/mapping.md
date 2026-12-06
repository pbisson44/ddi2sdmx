# Correspondance DDI-L vers SDMX

Ce document explique comment `ddi2sdmx` transforme les objets DDI-L en artefacts SDMX.
Il couvre chaque étape de la conversion pour que vous puissiez prévoir à quoi ressemblera la sortie.

Pour l'enquête sur la population active du [cours](../curriculum/index.md),
avec `--dimension SEX --dimension REGION`, voici le résultat : chaque
variable DDI-L donne un composant SDMX, les ID des listes de codes sont
refaits à partir de leur nom (étape 4), et la mesure est ajoutée
(étape 8).

```mermaid
--8<-- "docs/figures/fr/lfs-mapping.mmd"
```

---

## Étape 1 — Détecter la norme et la version

`ddi2sdmx` lit le début du fichier et cherche l'espace de noms réutilisable DDI-L
(`ddi:reusable:3_1`, `3_2` ou `3_3`) ou celui de DDI-Codebook
(`ddi:codebook:2_5` ou `ddi:codebook:2_6`) pour choisir le lecteur. Un fichier DDI-Codebook est lu
comme décrit dans [Entrée DDI-Codebook](#entrée-ddi-codebook), puis suit les
mêmes étapes à partir de l'étape 4. Les autres versions de DDI-Codebook,
DDI-L 3.0 et SDMX-ML sont reconnus et refusés avec un message qui nomme le
format.

Le fichier est ensuite lu une seule fois, en flux. Les objets sont trouvés où
qu'ils soient, donc les deux dispositions fonctionnent :

- **FragmentInstance** (Colectica et autres registres) : chaque objet dans son
  propre `<Fragment>`.
- **DDIInstance** : objets imbriqués dans des schémas, ex.
  `StudyUnit/LogicalProduct/VariableScheme/Variable`.

Un fichier qui déclare des entités XML est refusé ; l'accès réseau et les arbres
géants sont désactivés, et le XML mal formé est une erreur au lieu d'être
ignoré.

---

## Étape 2 — Analyser les variables

Chaque `Variable` est lue et stocké comme un objet Python `Variable`.

| Champ Python | Source dans le XML DDI-L |
|---|---|
| `id` | Élément enfant `<r:ID>` |
| `name` | `<l:VariableName><r:String>` |
| `label` | `<r:Label><r:Content>` dans la langue `lang` |
| `concept_ref` | `<r:ConceptReference><r:ID>` |
| `codelist_ref` | `<r:CodeListReference><r:ID>` |
| `question_ref` | `<r:QuestionReference><r:ID>` |
| `representation_type` | Déterminé par l'élément enfant (voir tableau ci-dessous) |
| `question_text` | Renseigné depuis le texte du `QuestionItem` lié, trouvé dans le même fichier ou dans le fichier `questionnaire_path` |
| `concept_description` | Renseigné depuis la `<r:Description>` du fragment `Concept` lié après l'analyse |
| `temporal` | L'attribut `isTemporal="true"` |

**Détection du type de représentation :**

| Élément enfant DDI-L | Valeur de `representation_type` |
|---|---|
| `<r:CodeRepresentation>` | `"Code"` |
| `<r:NumericRepresentation>` | `"Numeric"` |
| `<r:DateTimeRepresentation>` | `"DateTime"` |
| (aucun des éléments ci-dessus) | `"Text"` |

---

## Étape 3 — Analyser les listes de codes

Chaque `CodeList` (DDI-L 3.2, 3.3) ou `CodeScheme` (DDI-L 3.1) est lu et stocké
comme un objet `CodeList`. Les variables y renvoient par `r:CodeListReference`
ou, en 3.1, par `r:CodeSchemeReference`.

| Champ Python | Source dans le XML DDI-L |
|---|---|
| `id` | Élément enfant `<r:ID>` |
| `label` | `<r:Label><r:Content>` (repli : titre de citation, CodeListName) |
| `codes` | Tous les enfants `<l:Code>` ou `<r:Code>`. Les codes imbriqués sont conservés avec leur parent |

Chaque objet `Code` a :

| Champ Python | Source dans le XML DDI-L |
|---|---|
| `value` | Attribut `codeValue`, ou attribut `value`, ou `<r:Value>` (`<l:Value>` en 3.1) |
| `label` | Libellé lisible depuis le fragment `Category` déréférencé (`<r:Label><r:Content>`) ; repli sur le texte brut de `<r:CategoryReference><r:ID>`, puis `value` |
| `sdmx_name` | `CategoryName` du fragment `Category` (ex. `C30`). Gardé, mais ce n'est pas l'ID SDMX du code : voir l'étape 7 |

---

## Étape 4 — Construire les identifiants SDMX

Les noms DDI-L sont des chaînes libres. SDMX a deux sortes d'identifiants, avec des règles différentes :

| Sorte | Utilisé pour | Règle |
|---|---|---|
| ID NCName | Concepts, dimensions, attributs, listes de codes, la DSD | Lettres, chiffres, `_` et `-` ; doit commencer par une lettre |
| ID de code | Codes d'une liste de codes | Lettres, chiffres et `_ @ $ -` ; peut commencer par un chiffre |

`sdmx_id()` produit les IDs NCName des concepts et composantes :

1. Remplacer tout caractère autre que `A-Z`, `a-z`, `0-9`, `_` ou `-` par `_`.
2. Fusionner les tirets bas répétés et les retirer aux deux extrémités.
3. Si le résultat ne commence pas par une lettre, ajouter le préfixe `X_`.
4. Convertir en majuscules.

`code_id()` produit les IDs de code. Il conserve les caractères valides tels quels,
y compris la casse et les chiffres initiaux, pour que les IDs correspondent aux
valeurs des données. Seuls les caractères hors de `[A-Za-z0-9_@$-]` deviennent `_`.

Exemples :

| Entrée | `sdmx_id()` | `code_id()` |
|---|---|---|
| `"Born in UK"` | `"BORN_IN_UK"` | `"Born_in_UK"` |
| `"age-group"` | `"AGE-GROUP"` | `"age-group"` |
| `"123start"` | `"X_123START"` | `"123start"` |
| `"1"` | `"X_1"` | `"1"` |

Les IDs de listes de codes sont `CL_` suivi du nom nettoyé, ex. `CL_EMPLOYMENT_STATUS`.

**IDs uniques.** Quand deux éléments différents donnent le même ID, le deuxième
reçoit `_2`, le troisième `_3`, etc. Les IDs sont uniques dans chaque portée : les
concepts, les listes de codes, les codes d'une même liste et les composantes de la
DSD. `OBS_VALUE` et `TIME_PERIOD` sont réservés.

**Fusion.** Les listes de codes de même nom et de mêmes codes sont écrites une
seule fois. Les variables de même nom, représentation et liste de codes deviennent
une seule composante. C'est fréquent dans les fichiers de série, où la même
question est posée chaque trimestre.

---

## Étape 5 — Affecter les variables aux dimensions ou attributs

Par défaut, chaque variable codée devient une dimension et toute autre variable
devient un attribut :

| `representation_type` | Composant SDMX | Représentation |
|---|---|---|
| `"Code"` (liste de codes connue) | `Dimension` | `Enumeration` de la liste |
| `"Code"` (liste introuvable) | `Attribute` | `TextFormat textType="String"` |
| `"Numeric"` | `Attribute` | `TextFormat textType="Decimal"` |
| `"DateTime"` | `Attribute` | `TextFormat textType="DateTime"` |
| `"Text"` | `Attribute` | `TextFormat textType="String"` |

Les dimensions sont numérotées à partir de la position 1 dans l'ordre des variables.

Un fichier d'enquête a souvent beaucoup de variables codées, et une DSD avec des
centaines de dimensions n'est pas utilisable. Si plus de 15 dimensions sont
choisies automatiquement, `ddi2sdmx` affiche un avertissement. Choisissez vous-même
les dimensions :

```bash
ddi2sdmx convert --physical LFS.xml --dimension SEX --dimension REGION
```

```python
from ddi2sdmx import convert

result = convert("LFS.xml", dimensions=["SEX", "REGION"])
```

Les noms correspondent au nom de variable DDI-L ou à l'ID SDMX, sans tenir compte
de la casse. Toute autre variable devient un attribut ; les attributs codés gardent
leur liste de codes. Un nom inconnu est une erreur.

Une variable temporelle (`isTemporal="true"` en DDI-L, `temporal="Y"` en
DDI-Codebook) devient la dimension temporelle `TIME_PERIOD`, sauf si vous la
nommez avec `--dimension`. Seule la première variable temporelle le peut ; sa
liste de codes est laissée de côté, car les périodes SDMX ne sont pas des codes.
Sans elle, ajoutez `--time-dimension` (ou `time_dimension=True`) pour ajouter
une dimension temporelle `TIME_PERIOD`.

---

## Étape 6 — Construire le SchémaConceptuel

Un `ConceptScheme` est créé par DSD, avec l'identifiant `CS_{dsd_id}`.
Chaque composante (dimension ou attribut) obtient une entrée `Concept`, plus
`OBS_VALUE` et, s'il y en a une, `TIME_PERIOD` : nommée d'après la variable
temporelle, ou « Période » quand `--time-dimension` l'a ajoutée.

| Champ Concept | Source |
|---|---|
| `id` | L'ID de la composante (étape 4) |
| `Name` | `variable.label` (ou `variable.name` si le libellé est vide) |
| `Description` | Le texte de la question liée, du même fichier ou du questionnaire ; sinon `variable.concept_description` depuis le fragment Concept lié ; omis si aucun n'est défini |

**Langues.** `lang` peut être une langue ou plusieurs (`--lang fr --lang en`).
Chaque nom et description est écrit une fois par langue demandée pour laquelle le
fichier DDI-L a un texte, dans l'ordre demandé. `fr` correspond à `fr-CA`,
`fr-FR`, etc. Un élément sans texte dans aucune langue demandée garde son texte,
marqué de sa vraie langue : l'anglais n'est jamais présenté comme du français.
Les IDs ne dépendent jamais de la langue : ils viennent des noms de variables et
de catégories et du premier libellé du fichier.

---

## Étape 7 — Construire les Codelists

Chaque liste de codes utilisée par une composante devient une `Codelist` SDMX. Les
listes qu'aucune variable n'utilise sont omises.

| Champ SDMX | Source |
|---|---|
| `id` | `CL_` + `codelist.label` nettoyé, rendu unique (étape 4) |
| `agencyID` | Organisme résolu (voir l'étape 8) |
| `version` | `"1.0.0"` (par défaut) |
| `Name` | `codelist.label` |

Chaque code à l'intérieur :

| Champ SDMX | Source |
|---|---|
| `id` | `code_id(code.value)` : la valeur que contiennent les données, jamais le nom de la Category |
| `Name` | `code.label` (résolu depuis la `Category`), dans chaque langue |
| `Parent` | L'ID du code parent, pour les codes imbriqués d'une liste hiérarchique |

---

## Étape 8 — Construire la DataStructure

La DataStructure (DSD) est l'artefact final.
Son `<com:Name>` provient du `r:Citation/r:Title` du `PhysicalInstance` (ex. `"Q3 2022 LFS"`).
L'`agencyID` provient de l'attribut `agency` ou de l'élément `r:Agency` du `PhysicalInstance`,
sauf si l'appelant fournit explicitement un `agency_id` différent.
Elle contient :

**DimensionList** : un `<str:Dimension>` par dimension, puis le `<str:TimeDimension>` facultatif.
Chaque dimension référence un Concept et soit une Codelist, soit un format texte.

**AttributeList** : un `<str:Attribute>` par attribut, avec `usage="optional"`.
Chaque attribut référence un Concept, a une représentation et est rattaché à
l'observation (`<str:AttributeRelationship><str:Observation/>`), car les variables
d'enquête décrivent chaque unité.

**MeasureList** : une `<str:Measure>` avec `id="OBS_VALUE"`.

**Une vague d'une série.** Avec `--physical-instance`, seules les variables
listées par les DataRelationships de ce PhysicalInstance sont utilisées, et le
titre de la vague nomme la DSD et donne son ID par défaut (à partir du premier
titre du fichier, quelle que soit la langue).

**Dataflow (facultatif).** Avec `--dataflow`, un `<str:Dataflow>` (ID
`DF_{dsd_id}` sauf si `--dataflow-id` est donné) est ajouté. Il porte les noms de
la DSD et un URN `<str:Structure>` qui pointe vers elle. Tous les artefacts
partagent la version de `--artefact-version` (`1.0.0` par défaut).

L'en-tête du message a un `ID` unique et l'heure réelle de préparation.

---

## Étape 9 — Écrire le format choisi

Tout ce qui précède est décidé une fois, dans un message indépendant du format.
`--format` choisit comment il est écrit : SDMX-ML 3.0 (défaut), SDMX-ML 2.1 ou
SDMX-JSON 2.0. Le contenu est le même dans les trois ; seule la mise en forme
change. En SDMX-ML 2.1, les références sont des éléments `Ref`, la mesure est le
`PrimaryMeasure` `OBS_VALUE`, et les attributs sont `Conditional` et y sont
rattachés. En SDMX-JSON, chaque nom est un `name` (langue principale) plus
`names` (toutes les langues, étiquettes en minuscules).

---

## Étape 10 — Valider (facultatif)

Avec `--validate` ou `validate=True`, trois vérifications ont lieu, et tout
problème lève `Ddi2SdmxError` :

1. **Règles du modèle d'information** (`ddi2sdmx.rules`), sur le contenu avant
   l'écriture, donc pour tous les formats de sortie. Chaque règle a un ID stable
   qui figure dans les messages :

   | Règle | Exige |
   | --- | --- |
   | `IM-ID` | Les IDs d'organisme, d'artefact, de composante, de concept et de code suivent les types d'ID SDMX |
   | `IM-VERSION` | Les versions sont sémantiques (`1.0.0`) ou anciennes (`1.0`) |
   | `IM-DSD-DIMENSION` | Une structure de données a au moins une dimension |
   | `IM-UNIQUE` | Composantes, concepts, listes de codes et codes sont uniques |
   | `IM-REF-CONCEPT` | Le concept de chaque composante est dans le schéma de concepts |
   | `IM-REF-CODELIST` | La liste de codes de chaque composante codée est dans le message, non vide pour une dimension ; les autres ont un type de texte SDMX |
   | `IM-HIERARCHY` | Les codes parents existent dans la même liste, sans cycle |
   | `IM-NAME` | Chaque artefact et élément a un nom non vide, un par langue |
   | `IM-LANGUAGE` | Les étiquettes de langue suivent BCP 47 |

2. **Le schéma officiel du format**, fourni avec `ddi2sdmx` (XSD SDMX-ML 3.0.0
   ou 2.1, ou schéma JSON SDMX-JSON 2.0.0), puis les IDs en double et les
   références de concepts, de listes de codes et de Dataflow non résolues, relus
   dans le message écrit.

3. **`sdmx1`**, s'il est installé : une sortie SDMX-ML doit aussi se charger
   avec `sdmx.read_sdmx()`.

**Vérifié avec FMR.** `tests/test_live_fmr.py`, lancé contre un vrai Fusion
Metadata Registry, soumet chaque fichier de test ainsi validé (FMR doit
l'accepter), et des messages abîmés pour que `IM-REF-CODELIST` ou
`IM-REF-CONCEPT` les refusent (FMR doit les refuser aussi).

**L'entrée aussi.** Avec `--validate-input` (`validate_input=True`), le fichier
DDI doit d'abord passer le schéma de la DDI Alliance pour sa version, fourni avec
`ddi2sdmx` : DDI-L 3.1, 3.2 et 3.3 du dépôt `ddi-l_3` (étiquettes `DDI_3.1`,
`DDI_3.2`, `DDI_3.3`) et DDI-Codebook 2.5.1 de `ddi-c_2`, sous CC BY 4.0
(`schemas/DDI-LICENSE.txt`). Les exemples fournis le passent. Aucun schéma
DDI-Codebook 2.6 n'est encore fourni : cette option refuse donc un fichier 2.6
au lieu de le vérifier avec le schéma 2.5. Sans cette option, `ddi2sdmx` lit ce dont il a besoin même dans des fichiers qui
enfreignent le schéma ailleurs, comme un fichier DDI qui donne un ID d'agence
SDMX (`IE_CSO`) là où DDI veut un nom de domaine inversé (`ie.cso`).

---

## Entrée DDI-Codebook

Un `codeBook` DDI-Codebook 2.5 ou 2.6 correspond au même modèle que DDI-L :

| DDI-Codebook 2.5, 2.6 | Devient |
| --- | --- |
| `dataDscr/var` (`@ID`, `@name`, `labl`) | une variable (`@name` est le nom utilisé avec `--dimension`) |
| `var/catgry` (`catValu`, `labl`) | sa liste de codes, un code par catégorie ; les catégories de valeurs manquantes sont gardées |
| `var/qstn/qstnLit` | le texte de sa question, utilisé comme description du concept |
| `var/varFormat` | `numeric` → Decimal, `character` → String, `@category="date"` → DateTime |
| `var/@temporal="Y"` | la dimension temporelle `TIME_PERIOD` (étape 5) |
| `fileDscr` (avec `var/@files`) | une vague, utilisable avec `--physical-instance` |
| `stdyDscr/citation/titlStmt` (`titl`, `parTitl`, `IDNo/@agency`) | titre de l'étude et organisme |
| `dataDscr/nCube` (`@ID`, `@name`, `labl`) | un tableau agrégé, utilisable avec `--ncube` : l'ID et le nom de sa DSD |
| `nCube/dmns` (`@varRef`, `@rank`) | les dimensions de cette DSD, dans l'ordre des rangs |
| `nCube/measure/@varRef` | le nom et la description de `OBS_VALUE` |
| `measure/@measUnit`, `@aggrMeth`, `@scale` | les attributs `UNIT_MEASURE`, `AGGR_METH` et `UNIT_MULT` |

Les textes gardent leur `xml:lang` ; un texte sans étiquette prend la langue du
plus proche ancêtre qui en a une (en général `codeBook`). Un fichier sans
`fileDscr` forme une seule vague avec toutes les variables. Avec `--ncube`,
la DSD ne contient que les variables du tableau ; voir
[Un tableau agrégé](../guide/convert.md#un-tableau-agrégé-ncube).

---

## Concordance avec le rapport de la CEE-ONU

Le [rapport de la CEE-ONU](unece-report.md) *Towards practical interoperability
of SDMx and DDI for data integration* (novembre 2026) recommande de faire les correspondances un cas
d'usage à la fois, de classer chacune comme exacte, partielle, conditionnelle ou
transformationnelle, et d'écrire ce qui ne correspond pas (sa section 2.5). ddi2sdmx
sert le cas d'usage de sa section 4.2 : de DDI vers une structure de données
SDMX, dans un seul sens, sans aller-retour. Le tableau ci-dessous suit son tableau 5
(DDI-Codebook) et les mêmes règles pour DDI-L. Les classes sont celles de
ddi2sdmx : le rapport nomme les quatre classes comme méthode, mais son
tableau 5 ne les attribue pas.

| DDI | SDMX | Correspondance | Notes |
| --- | --- | --- | --- |
| Valeur du code (`r:Value`, `catValu`) | ID du code | Exacte | La valeur de clé que contiennent les données |
| Libellé de la catégorie (`labl`) | Nom du code | Exacte | DDI sépare codes et catégories ; un code SDMX porte les deux (section 4.1) |
| Imbrication des codes | Parent du code | Exacte | |
| Nom et libellé de la variable (`var/labl`) | ID de la composante et nom de son concept | Partielle | Un concept par composante : SDMX n'a pas de variable, donc un Concept DDI ne prête que sa description (la section 7 demande des concepts SDMX définis à part des dimensions) |
| Variable codée | Dimension, ou attribut codé | Conditionnelle | Chaque variable codée est une dimension, sauf si vous les choisissez |
| Représentation de la variable | Format texte (Decimal, DateTime, String) | Exacte | Pour les composantes non codées |
| Variable temporelle (`isTemporal`, `var/@temporal`) | Dimension temporelle `TIME_PERIOD` | Transformationnelle | Sauf si vous la nommez comme dimension. Dans les données, ses valeurs doivent devenir des périodes SDMX (le trimestre `3` de 2024 est `2024-Q3`) |
| Texte de la question, sinon description du Concept | Description du concept | Partielle | |
| PhysicalInstance, `fileDscr` | Les variables utilisées, le nom de la DSD | Conditionnelle | Avec `--physical-instance` |
| Organisme | Organisme de chaque artefact | Exacte | Sauf si `--agency` est donné |
| (aucun, pour des microdonnées) | Mesure `OBS_VALUE` | | Les microdonnées DDI n'ont pas de mesure : une mesure générique |
| `nCube` | DSD, nommée d'après son `labl` | Partielle | Avec `--ncube`, un tableau donne une DSD. Le rapport donne un GroupDimensionDescriptor, et `labl` comme attribut de titre |
| `nCube/dmns`, par `@rank` | Dimensions, dans cet ordre (la clé) | Exacte | Une variable temporelle devient `TIME_PERIOD` |
| `nCube/measure/@varRef` | Mesure `OBS_VALUE`, nommée d'après la variable | Partielle | Le rapport donne une MeasureDimension. Seule la première mesure est utilisée |
| `measure/@measUnit` | Attribut `UNIT_MEASURE` (concept SDMX), un code | Partielle | Le texte de l'unité devient un code local, pas un code d'une liste d'unités SDMX |
| `measure/@aggrMeth` | Attribut `AGGR_METH`, un code | Exacte | Absent du tableau 5 : propre à ddi2sdmx |
| `measure/@scale` | Attribut `UNIT_MULT` (concept et codes SDMX) | Transformationnelle | Absent du tableau 5. Une puissance de dix seulement : `thousands` devient `3` |

Ce qui ne correspond pas, et pourquoi :

- **L'emplacement des cellules d'un tableau (`locMap`, `dataItem`,
  `CubeCoord`, `physLoc`).** Ils situent chaque observation dans un fichier
  de données ; une structure ne contient pas d'observations.
- **`nCube/universe`, `purpose`, `anlysUnit`, et les groupes de tableaux
  (`nCubeGrp`).** Ils décrivent un tableau plutôt qu'ils ne le structurent.
  Le tableau 5 donne `anlysUnit` comme attribut d'unité, mais c'est l'unité
  d'analyse (personnes, ménages), pas l'unité dans laquelle la mesure est
  comptée.
- **La deuxième mesure d'un tableau, et les suivantes.** Une DSD faite ici a
  une seule mesure ; un avertissement nomme les autres. Le tableau 5 note que
  plusieurs mesures dépendent de la façon dont les cellules sont stockées.
- **Le nom de la catégorie (`CategoryName`).** Il nomme ce que veut dire un
  code, pas le code, donc il n'en est pas l'ID.
- **`isGeographic`, `var/@geog`.** Une variable géographique codée est déjà une
  dimension par défaut ; aucun autre rôle n'est écrit.
- **La période de l'étude (`timePrd`) quand aucune variable n'est temporelle.**
  Une structure ne contient pas d'observations : la période va dans les
  données.
- **Les ensembles de catégories externes (`stdCatgry`).** Pointez vers la
  liste de codes externe avec la [réutilisation](../guide/reuse.md) ou les
  [règles de correspondance](../guide/mapping-rules.md).
- **La documentation de l'étude (`docDscr`, `stdyDscr`).** Ce sont des
  métadonnées de référence (section 4.3), pas de la structure : elle n'est pas
  dans la DSD. ddi2sdmx l'écrit à part, avec `--output-msd` et
  `--output-metadata` ([Écrire des métadonnées de référence](../guide/reference-metadata.md)).
- **De SDMX vers DDI-CDI (section 4.1), SKOS ou XKOS (section 6.2).** L'autre
  sens, et d'autres vocabulaires.

---

## Exemple : une variable dans le pipeline

**Entrée DDI-L :** la variable `SEX` de `LFS.xml`.

<!-- docs-test: excerpt LFS.xml -->

```xml
<l:Variable>
  <r:Agency>ie.cso</r:Agency><r:ID>V_SEX</r:ID><r:Version>1.0.0</r:Version>
  <l:VariableName><r:String xml:lang="en">Sex</r:String></l:VariableName>
  <r:QuestionReference>...<r:ID>Q_SEX</r:ID>...</r:QuestionReference>
  <l:VariableRepresentation>
    <r:CodeRepresentation><r:CodeListReference>...<r:ID>CL_SEX</r:ID>...</r:CodeListReference></r:CodeRepresentation>
  </l:VariableRepresentation>
</l:Variable>
```

**Objet Python intermédiaire** (étape 2) :

```python
from pathlib import Path

from ddi2sdmx.frontends import read_document

fmt, doc = read_document(Path("LFS.xml"), lang="en")
sex = next(v for v in doc.variables if v.name == "Sex")
print(sex)
```

Sortie attendue :

```text
Variable(id='V_SEX', name='Sex', label='Sex', concept_ref=None, codelist_ref='CL_SEX', question_ref='Q_SEX', representation_type='Code', ...)
```

La variable n'a pas de `r:Label` : son libellé est son nom. Le texte de sa
question est ajouté plus tard, par `convert()`, depuis le questionnaire.

**Sortie SDMX (Concept) :** dans `LFS_DSD.xml`, qu'écrit `ddi2sdmx demo` à
partir de `LFS.xml`, avec les questions de `Ireland_LabourSurvey.xml` et
l'agence `IE_CSO`. Le concept prend son nom du libellé et sa description de la
question (étape 6).

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:Concept id="SEX">
  <com:Name xml:lang="en">Sex</com:Name>
  <com:Description xml:lang="en">What is your sex? Male or Female.</com:Description>
</str:Concept>
```

**Sortie SDMX (Dimension) :** chaque variable codée est une dimension, dans
l'ordre du fichier, et `EMPLOYMENT_STATUS` vient en premier : `SEX` est donc la
deuxième (étape 5).

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:Dimension id="SEX" position="2">
  <str:ConceptIdentity>urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_DSD_LFS_DEMO(1.0.0).SEX</str:ConceptIdentity>
  <str:LocalRepresentation>
    <str:Enumeration>urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)</str:Enumeration>
  </str:LocalRepresentation>
</str:Dimension>
```

---

## Sortie de provenance

Le fichier de provenance et ses requêtes sont décrits dans le guide : [Provenance](../guide/provenance.md).
