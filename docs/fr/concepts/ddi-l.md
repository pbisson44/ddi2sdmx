# DDI-L : Initiative de documentation des données — Cycle de vie

## Qu'est-ce que DDI-L ?

DDI-L est une norme pour décrire les données d'enquête.
L'acronyme signifie **Data Documentation Initiative — Lifecycle** (Initiative de documentation des données — Cycle de vie).
Les organismes statistiques l'utilisent pour documenter ce que signifie chaque variable, comment elle a été collectée, et comment les données sont organisées.

C'est comme une étiquette détaillée sur une boîte :
elle dit ce qu'il y a dedans, qui l'a créé et comment l'utiliser.

La norme est maintenue par la
[DDI Alliance](https://ddialliance.org), un groupe d'agences statistiques et d'universités.

---

## Blocs de construction principaux

| Objet | Ce qu'il décrit |
|---|---|
| `StudyUnit` | Une enquête ou un projet de recherche |
| `Variable` | Une colonne dans les données (ex. : âge, situation d'emploi) |
| `CodeList` | Une liste fixe de valeurs permises (ex. : 1=Homme, 2=Femme) |
| `QuestionItem` | La question exacte posée au répondant |
| `PhysicalInstance` | Une version du fichier de données (ex. : T1 2022) |
| `DataRelationship` | Quelles variables sont incluses dans un jeu de données |
| `Group` | Une série qui relie plusieurs StudyUnits |

---

## Structure des fichiers

Un fichier DDI-L est du XML.
Le format le plus courant est un **FragmentInstance** — un conteneur qui contient de nombreux objets sous forme de **Fragments** distincts.
`LFS.xml`, le fichier de démonstration du cours, en est un (`...` tient la place des lignes omises) :

<!-- docs-test: excerpt LFS.xml -->

```xml
<FragmentInstance xmlns="ddi:instance:3_3"
    xmlns:r="ddi:reusable:3_3"
    xmlns:l="ddi:logicalproduct:3_3"
    xmlns:pi="ddi:physicalinstance:3_3">
  ...
  <Fragment>
    <l:Variable>
      <r:Agency>ie.cso</r:Agency><r:ID>V_AGE</r:ID><r:Version>1.0.0</r:Version>
      <l:VariableName><r:String xml:lang="en">Age</r:String></l:VariableName>
      ...
    </l:Variable>
  </Fragment>
  ...
  <Fragment>
    <l:CodeList>
      <r:Agency>ie.cso</r:Agency><r:ID>CL_SEX</r:ID><r:Version>1.0.0</r:Version>
      ...
    </l:CodeList>
  </Fragment>
  ...
</FragmentInstance>
```

Chaque Fragment contient exactement un objet. Les objets ne sont pas imbriqués par signification — ils sont reliés par des références d'identifiants.

L'autre format courant est un **DDIInstance**, où les objets se trouvent dans des
schémas, comme dans `tests/data/ddi33_instance.xml`, un fichier de test du dépôt
de ddi2sdmx :

<!-- docs-test: excerpt tests/data/ddi33_instance.xml -->

```xml
<ddi:DDIInstance xmlns:ddi="ddi:instance:3_3" xmlns:r="ddi:reusable:3_3"
    xmlns:s="ddi:studyunit:3_3" xmlns:c="ddi:conceptualcomponent:3_3"
    xmlns:d="ddi:datacollection:3_3" xmlns:l="ddi:logicalproduct:3_3"
    xmlns:pi="ddi:physicalinstance:3_3">
  ...
  <s:StudyUnit>
    ...
    <l:LogicalProduct>
      ...
      <l:CodeListScheme>
        ...
        <l:CodeList>
          ...
        </l:CodeList>
        ...
      </l:CodeListScheme>
      <l:VariableScheme>
        ...
        <l:Variable>
          <r:Agency>ca.example</r:Agency><r:ID>v-age</r:ID><r:Version>1</r:Version>
          <l:VariableName><r:String>AGE</r:String></l:VariableName>
          ...
        </l:Variable>
      </l:VariableScheme>
    </l:LogicalProduct>
    <pi:PhysicalInstance>
      ...
    </pi:PhysicalInstance>
  </s:StudyUnit>
</ddi:DDIInstance>
```

`ddi2sdmx` lit les deux dispositions de la même façon.

### Un exemple : les objets de `LFS.xml`

Le fichier de l'enquête sur la population active du
[cours](../curriculum/index.md) contient une vague, cinq variables et quatre
listes de codes ; ses questions sont dans un second fichier. Chaque flèche
est une référence par ID :

```mermaid
--8<-- "docs/figures/fr/lfs-ddi.mmd"
```

Une flèche pointillée mène au fichier du questionnaire. `ddi2sdmx` la
suit quand vous donnez ce fichier avec `--questionnaire`.

---

## Espaces de noms

DDI-L utilise des espaces de noms XML pour séparer les différentes parties de la norme.
Les trois espaces de noms principaux sont :

| Préfixe | URI (version 3.3) | Rôle |
|---|---|---|
| `r` | `ddi:reusable:3_3` | Identifiants, libellés, références (partagés) |
| `l` | `ddi:logicalproduct:3_3` | Variables, listes de codes, catégories |
| `pi` | `ddi:physicalinstance:3_3` | Descriptions des jeux de données physiques |

Les versions antérieures (3.1, 3.2) utilisent la même structure mais des URI différentes.
`ddi2sdmx` détecte automatiquement la version, vous n'avez pas à vous en préoccuper.

DDI-L 3.1 diffère aussi par quelques noms d'éléments, que `ddi2sdmx` gère :

| DDI-L 3.2 et 3.3 | DDI-L 3.1 |
|---|---|
| `l:CodeList` | `l:CodeScheme` |
| `r:CodeListReference` | `r:CodeSchemeReference` |
| `r:Value`, `r:CategoryReference` dans un code | `l:Value`, `l:CategoryReference` |
| Élément enfant `r:ID` | Attribut `id` |
| `r:Label/r:Content` | Texte directement dans `r:Label` |

---

## Fichiers de série vs fichiers d'enquête unique

**Fichier d'enquête unique** : un StudyUnit, un PhysicalInstance, toutes les variables au même endroit.

**Fichier de série** : un Group qui relie plusieurs StudyUnits (un par année ou trimestre).
Chaque StudyUnit a son propre PhysicalInstance. Les fragments DataRelationship listent les variables spécifiques pour chaque vague.

Le fichier de série LFS irlandais est un bon exemple :
il contient 22 PhysicalInstances (un par trimestre, 2020–2025) avec plus de 9 000 variables au total.

Le fichier `Survey_series.xml` du cours en est un petit exemple : deux
vagues qui partagent `SEX`. Convertir chaque vague à part donne une DSD par
vague, avec seulement les variables de cette vague :

```mermaid
--8<-- "docs/figures/fr/series-waves.mmd"
```

---

## Versions prises en charge par ddi2sdmx

| Version DDI-L | Statut |
|---|---|
| 3.1 | Prise en charge |
| 3.2 | Prise en charge |
| 3.3 | Prise en charge (principale) |

---

## Pour en savoir plus

- DDI Alliance : <https://ddialliance.org>
- Spécification DDI-L 3.3 : <https://ddialliance.org/Specification/DDI-Lifecycle/3.3/>
