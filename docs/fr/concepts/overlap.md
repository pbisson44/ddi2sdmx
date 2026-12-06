# DDI-L et SDMX : Ce qu'ils ont en commun

## Deux normes, un objectif

DDI-L et SDMX décrivent tous deux des données statistiques, mais sous des angles différents :

- **DDI-L** est conçu pour les **métadonnées d'enquête** — questionnaires, variables, listes de codes, fichiers physiques.
  Il est riche en contexte : il stocke la question posée, le concept derrière une variable, et comment les données ont été collectées.

- **SDMX** est conçu pour l'**échange de données** — partager des chiffres entre agences statistiques de façon normalisée.
  Il se concentre sur la structure : dimensions, attributs, mesures et listes de codes.

`ddi2sdmx` fait le pont entre les deux en convertissant les métadonnées DDI-L en une Définition de structure de données (DSD) SDMX.

---

## Table de correspondance des concepts

| Objet DDI-L | Correspond à | Artefact SDMX | Notes |
|---|---|---|---|
| `Variable` (codée) | → | `Dimension` | La variable a une `CodeListReference` |
| `Variable` (numérique) | → | `Attribute` | Pas de liste de codes ; valeur numérique |
| `Variable` (texte) | → | `Attribute` | Valeur en texte libre |
| `CodeList` | → | `Codelist` | Les codes deviennent des éléments `<str:Code>` |
| `Code.value` | → | `Code id` | La clé lisible par machine |
| `Code.label` | → | `Code Name` | Le libellé lisible |
| `Variable.concept_ref` | → | `Concept` dans `ConceptScheme` | L'idée abstraite derrière la dimension |
| `Variable.label` | → | `Concept Name` | Le libellé devient le nom du concept |
| `Variable.question_text` / `Variable.concept_description` | → | `Concept Description` | Texte de question ou définition de concept déréférencée |
| `Variable.name` | → | `id` de Dimension/Attribut | Identifiant court lisible par machine |
| `PhysicalInstance` | → | Une `DataStructure` | Une DSD par vague ou une DSD combinée ; `r:Citation/r:Title` devient le nom de la DSD |
| `StudyUnit` | → | Préfixe `id` de la DSD | Contexte de l'agence source |

---

## Ce que DDI-L a et que SDMX n'a pas

DDI-L est plus détaillé sur le **processus de recherche** :

- La question exacte posée (`QuestionItem`)
- Les instructions données à l'interviewer
- L'univers des personnes interrogées
- La hiérarchie du schéma conceptuel
- La méthode de collecte des données
- Les dates et la couverture géographique au niveau de la variable

SDMX ne porte pas cette information.
Quand `ddi2sdmx` convertit un fichier DDI-L, ce contexte est conservé dans le **graphe de provenance PROV-O** (fichier Turtle), pas dans la DSD SDMX.

---

## Ce que SDMX a et que DDI-L n'a pas

SDMX est plus fort pour décrire l'**échange de données** :

- Structure de séries temporelles et périodicité
- Artefacts de contraintes (quels codes sont valides pour quelles combinaisons de dimensions)
- Flux de données et fournisseurs de données
- Métadonnées de version et d'agence au niveau de l'artefact

Ces fonctionnalités SDMX dépassent la portée de la conversion `ddi2sdmx`.
Le paquet produit une DSD ; l'ajout de contraintes ou de flux de données nécessite des outils supplémentaires.

---

## Concepts partagés

Les deux normes partagent ces idées, même si les noms diffèrent :

| Concept | Nom DDI-L | Nom SDMX |
|---|---|---|
| Une variable qui regroupe les données | `Variable` avec `CodeList` | `Dimension` |
| Un ensemble fixe de codes | `CodeList` | `Codelist` |
| Un nom lisible | `Label > Content` | Élément `Name` |
| Un identifiant lisible par machine | `r:ID` | Attribut `id` |
| L'agence propriétaire | `r:Agency` | Attribut `agencyID` |
| Version de l'artefact | `r:Version` | Attribut `version` |

---

## Pourquoi convertir ?

Les fichiers DDI-L sont bien adaptés à l'**archivage** et à la **documentation**.
Les fichiers SDMX sont bien adaptés à la **publication** et à la **consommation par machine**.

Convertir une enquête DDI-L en DSD SDMX vous permet de :

1. Publier des métadonnées dans des registres SDMX (ex. : Eurostat, portails nationaux).
2. Utiliser des outils SDMX standard pour parcourir, rechercher ou valider la structure.
3. Combiner des données de plusieurs sources partageant la même DSD.
4. Générer des fichiers de diffusion de données qui font référence à une DSD connue.
