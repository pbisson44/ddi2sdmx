---
description: >-
  Module 1 du cours ddi2sdmx : ce que décrivent DDI-L et SDMX, les objets
  qu'on retrouve dans les deux, et ce qu'une conversion conserve.
---

# Module 1 : DDI et SDMX

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Dire ce que décrit DDI-L, et nommer ses principaux objets :
      l'étude, la variable, la liste de codes, la question et la vague
      (PhysicalInstance).
    - **O2.** Dire à quoi sert SDMX, et nommer les parties d'un message de
      structure : la liste de codes, le schéma de concepts, la définition de
      structure de données (DSD) et le flux de données.
    - **O3.** Classer les colonnes d'un tableau statistique en dimensions,
      attributs et mesure.
    - **O4.** Dire ce que devient une variable DDI-L en SDMX, et où
      `ddi2sdmx` garde l'information DDI pour laquelle SDMX n'a pas de place.

**Prérequis :** Aucun

**Durée :** 30 min en autonomie / 45 min avec instructeur.

**Nouveau dans ce module :** aucune commande pour l'instant. Les mots
qu'utilise le reste du cours : étude, variable, liste de codes,
PhysicalInstance, DSD, dimension, attribut, mesure, schéma de concepts, flux
de données, provenance.

---

## 1. Deux normes, deux rôles

Un organisme statistique mène une enquête, puis en publie des chiffres. Deux
normes décrivent les deux moitiés de ce travail :

- **DDI-L** (Data Documentation Initiative, Lifecycle) décrit l'**enquête** :
  les questions posées, les variables du fichier de données, les codes que
  prend chaque variable, et comment tout cela change d'une vague à l'autre.
  Les archives et les équipes d'enquête l'utilisent.
- **SDMX** (Statistical Data and Metadata eXchange) décrit les **données
  publiées** : la forme d'un tableau de chiffres, pour que le logiciel d'un
  autre organisme puisse le lire sans coup de téléphone. Eurostat, le FMI,
  l'OCDE et les offices statistiques nationaux échangent leurs données de
  cette façon.

Les deux se recoupent : une variable de l'enquête devient une colonne du
tableau publié. `ddi2sdmx` construit la description SDMX à partir de la
description DDI, pour que le travail de l'équipe d'enquête ne soit pas
ressaisi à la main.

---

## 2. DDI-L en cinq objets

Un fichier DDI-L est du XML. Vous y rencontrerez cinq sortes d'objets :

| Objet | Ce que c'est | Dans le fichier du cours `LFS.xml` |
| --- | --- | --- |
| Étude (`StudyUnit`) | Une enquête | L'enquête irlandaise sur la population active (Labour Force Survey) |
| Variable | Une colonne du fichier de données | `Sex`, `Age`, `Region`... |
| Liste de codes | Les valeurs que prend une variable codée, avec leur sens | `1` Male, `2` Female |
| Question (`QuestionItem`) | Les mots exacts lus au répondant | « What is your sex? » |
| Vague (`PhysicalInstance`) | Un fichier de données de l'étude, par exemple une année | `PI_LFS_2020` |

Les libellés et les questions du fichier du cours sont en anglais.

Dans `LFS.xml`, ces objets se désignent les uns les autres par leur ID : la
vague liste ses variables, et chaque variable désigne sa liste de codes et
sa question, qui se trouve dans un second fichier :

```mermaid
--8<-- "docs/figures/fr/lfs-ddi.mmd"
```

Une enquête répétée chaque année forme une **série** : un fichier peut
contenir plusieurs vagues, et chaque vague liste les variables qu'elle
contient. Le module 6 en traite.

[DDI-L](../concepts/ddi-l.md) décrit ces objets plus en détail.

---

## 3. SDMX : une description du tableau publié

SDMX regroupe la description d'un tableau dans un **message de structure**.
`ddi2sdmx` y écrit quatre sortes d'artefacts :

| Artefact | Ce qu'il dit | Exemple |
| --- | --- | --- |
| Liste de codes | Les valeurs permises d'une colonne | `CL_SEX` : `1` Homme, `2` Femme |
| Schéma de concepts | Ce que signifie chaque colonne | le concept `SEX`, « Sexe de la personne » |
| Définition de structure de données (DSD) | Quelles colonnes identifient un chiffre, lesquelles le décrivent, et où se trouve le chiffre | `LFS`, la structure de l'enquête sur la population active |
| Flux de données | Un jeu de données publié qui suit la DSD | `DF_LFS` (facultatif) |

Chaque artefact a une **agence** qui en est propriétaire, un ID et une
version, par exemple `IE_CSO:CL_SEX(1.0.0)`. Un **registre** (FMR, .Stat
Suite) les stocke pour que d'autres puissent les trouver et les réutiliser.

Voici la DSD qu'écrit `ddi2sdmx` pour `LFS.xml` au module 4, avec chaque
code :

```mermaid
--8<-- "docs/figures/fr/lfs-dsd.mmd"
```

[SDMX](../concepts/sdmx.md) en dit plus.

---

## 4. Dimensions, attributs et mesure

Prenez ce tableau des personnes occupées, en milliers :

| Sexe | Région | Trimestre | Personnes occupées | Statut |
| --- | --- | --- | --- | --- |
| Femme | Dublin | 2025-Q1 | 412,3 | |
| Homme | Dublin | 2025-Q1 | 438,9 | |
| Femme | Border | 2025-Q1 | 98,1 | provisoire |

La DSD classe ses colonnes en trois sortes :

- **Les dimensions** identifient un chiffre : le sexe, la région et le
  trimestre. Ensemble, elles forment la **clé** : `F.DUBLIN.2025-Q1` désigne
  exactement une cellule. Le temps est une dimension spéciale, `TIME_PERIOD`.
- **Les attributs** décrivent un chiffre sans l'identifier : le statut
  `provisoire`. Deux chiffres ne peuvent pas différer seulement par un
  attribut.
- **La mesure** est le chiffre lui-même : `OBS_VALUE`, ici 412,3.

Un bon test pour une dimension : si vous retirez la colonne, deux lignes
deviennent-elles impossibles à distinguer ? Alors c'était une dimension.

---

## 5. De DDI-L à SDMX

`ddi2sdmx` suit la correspondance du rapport de la CEE-ONU sur
l'interopérabilité de DDI et de SDMX. Pour chaque variable DDI-L :

| DDI-L | SDMX |
| --- | --- |
| Variable | Un concept, et une dimension ou un attribut qui l'utilise |
| Sa liste de codes | Une liste de codes ; l'ID de chaque code est la valeur trouvée dans les données |
| Son libellé | Le nom du concept |
| Sa question | La description du concept |
| Une variable marquée comme temporelle (`isTemporal`) | La dimension temporelle `TIME_PERIOD` |
| Une vague | Une DSD, nommée d'après elle |

Par défaut, chaque variable codée devient une dimension et les autres
deviennent des attributs. Vous en choisirez de meilleures au module 4.

Pour `LFS.xml`, avec le sexe et la région choisis comme dimensions :

```mermaid
--8<-- "docs/figures/fr/lfs-mapping.mmd"
```

[Comment fonctionne la correspondance](../concepts/mapping.md) la parcourt
étape par étape.

---

## 6. Ce qui n'entre pas, et où ça va

DDI-L en sait plus sur l'enquête que SDMX ne peut en dire : qui a été
interrogé (l'univers), les instructions à l'intervieweur, comment une variable
a été dérivée, de quelle vague elle vient. Une DSD n'a de place pour presque
rien de tout cela.

`ddi2sdmx` ne le jette pas. Il peut écrire un enregistrement de
**provenance** (PROV-O, en RDF) à côté de la DSD : de quel objet DDI vient
chaque artefact SDMX, par quelle exécution, à partir de quel fichier. Le
module 9 montre comment l'interroger.

---

## Exercices

!!! example "Scénario"
    Vous rejoignez l'équipe de diffusion d'un organisme statistique.
    L'équipe d'enquête vous envoie la documentation DDI-L de son enquête
    trimestrielle sur les finances des ménages, et vous demande à quoi
    ressemblera la structure SDMX publiée. Répondez sur papier ; aucun
    logiciel n'est nécessaire.

**Exercice 1 (O1).** L'équipe d'enquête écrit : « Notre fichier contient les
fichiers de données de 2024 et de 2025. Chacun a les variables HH_SIZE (un
nombre), TENURE (propriétaire ou locataire, codée 1 et 2) et PROVINCE
(codée). Chaque variable vient d'une question. » Nommez les objets DDI-L que
contient ce fichier, et dites combien de vagues il compte.

??? success "Réponse"
    - une **étude** : l'enquête sur les finances des ménages ;
    - trois **variables** : HH_SIZE, TENURE et PROVINCE ;
    - deux **listes de codes** : le mode d'occupation et la province ;
    - trois **questions**, une par variable ;
    - deux **vagues** (PhysicalInstances) : 2024 et 2025. Le fichier est une
      série.

**Exercice 2 (O2, O3).** L'équipe publiera ce tableau :

| Province | Mode d'occupation | Année | Ménages | Qualité |
| --- | --- | --- | --- | --- |
| ON | Propriétaire | 2025 | 3 912 | A |

Classez les colonnes en dimensions, attributs et mesure. Quels artefacts
SDMX décrivent la colonne Province ?

??? success "Réponse"
    - Dimensions : Province, Mode d'occupation, Année (Année est la dimension
      temporelle, `TIME_PERIOD`).
    - Attribut : Qualité.
    - Mesure : Ménages (`OBS_VALUE`).

    La colonne Province est décrite par une liste de codes (les provinces),
    un concept dans le schéma de concepts (ce que veut dire « province ») et
    une dimension dans la DSD qui pointe vers les deux.

**Exercice 3 (O4).** La variable TENURE a le libellé « Mode d'occupation du
logement », la question « Êtes-vous propriétaire ou locataire de ce
logement ? » et les codes `1` Propriétaire, `2` Locataire. Que devient chaque
élément en SDMX ? Quel élément de la documentation DDI, cité à la section 6,
n'a pas de place dans la DSD ?

??? success "Réponse"
    - la variable : un concept `TENURE` et une dimension (ou un attribut) qui
      l'utilise ;
    - le libellé : le nom du concept, « Mode d'occupation du logement » ;
    - la question : la description du concept ;
    - les codes : une liste de codes `CL_TENURE` avec les codes `1` et `2`,
      nommés Propriétaire et Locataire.

    Les ménages interrogés (l'univers) et les instructions à l'intervieweur
    n'ont pas de place dans la DSD. `ddi2sdmx` peut les consigner dans la
    provenance.

---

## Quiz

???+ question "Question 1 (O1) : Dans DDI-L, qu'est-ce qu'un PhysicalInstance ?"
    **A.** Une copie imprimée du questionnaire.

    **B.** Un fichier de données d'une étude, par exemple une vague d'une série.

    **C.** Une variable à valeur numérique.

    **D.** L'organisme propriétaire de l'étude.

    ??? success "Réponse"
        **B.** Un fichier de série contient un PhysicalInstance par vague, et
        chacun liste ses propres variables.

???+ question "Question 2 (O2) : Quel artefact SDMX dit quelles colonnes identifient un chiffre ?"
    **A.** La liste de codes.

    **B.** Le schéma de concepts.

    **C.** La définition de structure de données.

    **D.** Le flux de données.

    ??? success "Réponse"
        **C.** La DSD liste les dimensions, les attributs et la mesure. Une
        liste de codes donne les valeurs, le schéma de concepts les
        significations, et un flux de données est un jeu de données qui suit
        une DSD.

???+ question "Question 3 (O3) : Dans un tableau de l'emploi par sexe et région, une colonne indique si chaque chiffre est provisoire. Qu'est-ce que cette colonne dans la DSD ?"
    **A.** Une dimension.

    **B.** Un attribut.

    **C.** La mesure.

    **D.** La dimension temporelle.

    ??? success "Réponse"
        **B.** Elle décrit un chiffre sans l'identifier : deux chiffres ne
        peuvent pas différer seulement par leur statut.

???+ question "Question 4 (O3) : Un tableau a les colonnes Sexe, Région, Année et Personnes. Laquelle est la mesure ?"
    **A.** Sexe

    **B.** Région

    **C.** Année

    **D.** Personnes

    ??? success "Réponse"
        **D.** La mesure contient le chiffre. Sexe et Région sont des
        dimensions, et Année est la dimension temporelle.

???+ question "Question 5 (O4) : Où `ddi2sdmx` met-il le texte de la question d'une variable ?"
    **A.** Nulle part : SDMX n'a pas de place pour lui.

    **B.** Dans la description du concept.

    **C.** Dans le nom de la liste de codes.

    **D.** Dans l'ID de la dimension.

    ??? success "Réponse"
        **B.** Le concept dit ce que signifie une colonne, et la question en
        est la meilleure description.

???+ question "Question 6 (O4) : Le fichier DDI-L dit à qui chaque question a été posée (l'univers). Que devient cette information ?"
    **A.** Elle devient un attribut.

    **B.** Elle devient une liste de codes.

    **C.** La DSD n'a pas de place pour elle ; l'enregistrement de provenance
    peut la garder.

    **D.** La conversion échoue.

    ??? success "Réponse"
        **C.** Une DSD décrit le tableau publié, pas l'enquête.
        L'enregistrement de provenance relie chaque artefact SDMX aux objets
        DDI dont il vient.

---

## Faites le point

- [ ] Je peux dire ce que décrit DDI-L et nommer une étude, une variable, une
  liste de codes, une question et une vague. (O1)
- [ ] Je peux dire à quoi sert SDMX et nommer une liste de codes, un schéma
  de concepts, une DSD et un flux de données. (O2)
- [ ] Je peux classer les colonnes d'un tableau en dimensions, attributs et
  mesure. (O3)
- [ ] Je peux dire ce que devient une variable DDI-L en SDMX, et où va le
  reste de l'information DDI. (O4)

---

!!! tip "Notes pour l'instructeur"
    - **Partez d'un vrai tableau.** Apportez un tableau que vos apprenants
      connaissent, tiré du site Web de votre propre organisme, et classez ses
      colonnes ensemble avant la section 4. Le vocabulaire se retient mieux
      avec des chiffres familiers.
    - **Confusion fréquente :** les apprenants prennent souvent toute colonne
      codée pour une dimension. Utilisez le test « retirer la colonne » de la
      section 4 : un indicateur de statut a des codes, mais n'identifie rien.
    - **Confusion fréquente :** un « concept » en SDMX n'est pas un
      « concept » au sens de la conception de questionnaires. En SDMX, c'est
      simplement ce que signifie une colonne, avec un nom et une description.
    - **Discussion :** demandez qui, dans la salle, écrit du DDI et qui
      publie du SDMX. Dans beaucoup d'organismes, ce sont deux équipes
      différentes ; cet outil se place entre elles.
