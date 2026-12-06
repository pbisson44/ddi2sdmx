---
description: >-
  Un cours pour transformer les métadonnées DDI d'une enquête en structures
  SDMX bilingues et validées avec ddi2sdmx, d'une première conversion à une
  diffusion tracée et publiée.
---

# Cours de formation

Bienvenue dans le cours `ddi2sdmx`. Il vous apprend à transformer la
documentation DDI d'une enquête en structures SDMX que publie un organisme
statistique : listes de codes, concepts et définitions de structure de
données, en anglais et en français, vérifiées, tracées et prêtes pour un
registre. Aucune expérience de SDMX n'est nécessaire ; il faut être à l'aise
dans un terminal.

C'est ici que vous apprenez `ddi2sdmx` pas à pas. Une fois les bases
acquises, le [guide](../guide/convert.md) traite une tâche à la fois, et la
[référence](../reference/cli.md) liste chaque commande et chaque option.

!!! info "Ce que couvre ce cours"
    Vous apprendrez à regarder dans un fichier DDI-L, à choisir les dimensions
    du tableau publié, à écrire du SDMX bilingue dans le format que lit votre
    registre, et à enregistrer chaque conversion pour que n'importe qui dans
    votre équipe puisse la relancer. Vous traiterez ensuite les séries,
    réutiliserez les listes de codes que votre organisme publie déjà,
    choisirez les dimensions par règle, et garderez un historique tracé de
    chaque diffusion. Enfin, vous lancerez plusieurs conversions à la fois,
    publierez dans un registre, et mettrez tout en pratique dans un projet de
    synthèse.

## Organisation du cours

Le cours compte **douze modules** en trois niveaux, et **trois modules
facultatifs**. Chaque module donne ses prérequis en haut de page, et le
tableau ci-dessous les reprend.

- **Niveau 1, Fondements :** à la fin, vous pouvez convertir n'importe quel
  fichier DDI-L en une structure SDMX validée, en ligne de commande ou en
  Python.
- **Niveau 2, Compétences pratiques :** ce qu'apportent les vraies
  enquêtes. Plusieurs vagues dans un fichier, des listes de codes partagées
  avec d'autres enquêtes, des règles qui tiendront encore l'an prochain, la
  trace de l'origine de chaque partie, et l'historique de ce qui a été
  publié.
- **Niveau 3, Mise en pratique :** plusieurs conversions en une seule
  exécution, la publication dans un registre avec le bon numéro de version,
  et un projet de synthèse de trois versions, du début à la fin.
- **Modules facultatifs :** chercher dans de nombreux fichiers DDI,
  convertir des fichiers que vous n'avez pas écrits, et signer ce que vous
  publiez. Suivez-les quand votre travail le demande.

Les durées sont celles que donne chaque module : seul (en autonomie), ou en
classe avec un instructeur (avec instructeur).

| # | Module | En autonomie | Avec instructeur | Prérequis |
| --- | --- | --- | --- | --- |
| **Niveau 1 : Fondements** | | | | |
| 1 | [DDI et SDMX](module-01-ddi-and-sdmx.md) | 30 min | 45 min | Aucun |
| 2 | [Installer ddi2sdmx](module-02-install.md) | 20 min | 30 min | Module 1 |
| 3 | [Regarder dans un fichier DDI](module-03-inspect.md) | 30 min | 40 min | Module 2 |
| 4 | [Votre première conversion](module-04-first-conversion.md) | 30 min | 45 min | Module 3 |
| 5 | [Langues, formats et fichiers de configuration](module-05-languages-formats-config.md) | 30 min | 45 min | Module 4 |
| **Niveau 2 : Compétences pratiques** | | | | |
| 6 | [Vagues d'enquête et séries](module-06-waves.md) | 30 min | 45 min | Module 5 |
| 7 | [Réutiliser des listes de codes et des concepts existants](module-07-reuse.md) | 30 min | 45 min | Module 6 |
| 8 | [Règles de correspondance, clé tirée des données et preuves](module-08-mapping-rules.md) | 45 min | 60 min | Module 7 |
| 9 | [Provenance : d'où vient chaque partie](module-09-provenance.md) | 40 min | 55 min | Module 8 |
| 10 | [Versions reproductibles et magasin](module-10-store.md) | 40 min | 55 min | Module 9 |
| **Niveau 3 : Mise en pratique** | | | | |
| 11 | [Plusieurs conversions, et la publication dans un registre](module-11-batch-and-registry.md) | 45 min | 60 min | Module 10 |
| 12 | [Projet de synthèse : trois versions, du début à la fin](module-12-capstone.md) | 90 min | 120 min | Module 11 |
| **Modules facultatifs** | | | | |
| 13 | [Trouver des variables, des codes et des concepts](module-13-search.md) | 20 min | 30 min | Module 3 |
| 14 | [Les fichiers que vous n'avez pas écrits](module-14-untrusted-files.md) | 30 min | 40 min | Module 4 |
| 15 | [Signer ce que vous publiez](module-15-signing.md) | 20 min | 30 min | Module 10 |

Chaque module commence par des **objectifs d'apprentissage** numérotés (O1,
O2...) : ce que vous saurez faire à la fin. Chaque exercice et chaque question
du quiz porte les objectifs qu'il met en pratique, par exemple
**Exercice 2 (O3)**. Chaque module se termine par une liste
**Faites le point**, une ligne par objectif. Cochez chaque ligne avant de
passer à la suite ; pour une ligne que vous ne pouvez pas cocher, refaites les
exercices qui portent cet objectif.

Les tests du projet lancent chaque commande de ces pages et comparent la
sortie affichée : ce que vous voyez est ce que vous obtiendrez.

## Par où commencer ?

Choisissez la ligne qui vous ressemble le plus.

| Je suis... | Je commence au | Je peux survoler | Je prends plus de temps pour |
| --- | --- | --- | --- |
| Méthodologiste d'enquête (je connais DDI, pas SDMX) | Module 1 | Module 2 | Modules 1, 4 et 8 : les mots de SDMX, et le choix des dimensions, à la main et par règle |
| Responsable de la diffusion (je connais SDMX, pas DDI) | Module 1 | Module 2 | Modules 1, 3 et 7 : ce que contient un fichier DDI, et la réutilisation de vos listes de codes |
| Spécialiste des métadonnées (je connais les deux) | Module 2 | Module 1 | Modules 5, 7, 8 et 13, puis le guide |
| Développeur qui automatise les conversions | Module 2 | Modules 1 et 3 | Les parties Python des modules 3 à 6, les modules 11 et 14, puis le parcours automatisation ci-dessous |
| Responsable de ce qui est publié | Module 2 | Modules 1 et 3 | Modules 9, 10, 11 et 15 : la provenance, le magasin des versions, les registres et les signatures |

### Parcours automatisation

Pour les équipes qui lancent les conversions dans une chaîne de traitement.
Suivez les modules 2 à 5, puis lisez ces pages dans l'ordre :

| Séance | Contenu | Pages |
| --- | --- | --- |
| Python (30 min) | Inspecter et convertir à partir d'un script | [Module 3, section 5](module-03-inspect.md#5-inspecter-en-python), [Module 4, section 6](module-04-first-conversion.md#6-la-même-conversion-en-python), [Référence de `convert`](../reference/api/convert.md) |
| Conversions enregistrées (30 min) | Un fichier de configuration par diffusion, lancé de la même façon chaque fois | [Module 5](module-05-languages-formats-config.md), [Fichiers de configuration](../guide/config.md), [Plusieurs conversions](../guide/batch.md) |
| Échouer proprement (40 min) | Les codes de sortie et les entrées non fiables | [Module 14](module-14-untrusted-files.md), [Codes de sortie](../reference/exit-codes.md), [Fichiers de source non fiable](../guide/untrusted-files.md) |
| Toutes les vagues (30 min) | Convertir chaque vague d'une série dans une boucle | [Module 6, section 8](module-06-waves.md#8-toutes-les-vagues-en-python), [Plusieurs conversions](../guide/batch.md) |
| Provenance (30 min) | Trouver d'où vient un code, à partir d'un script | [Module 9, section 4](module-09-provenance.md#4-lisez-le-en-python), [Référence de la provenance](../reference/api/provenance.md) |
| Versions (45 min) | Les mêmes octets à chaque exécution, et l'historique des versions | [Module 10](module-10-store.md), [Référence du magasin](../reference/api/store.md) |
| Lots et registres (60 min) | Plusieurs configurations en une exécution, la version suivante, et la publication | [Module 11](module-11-batch-and-registry.md), [Registres](../guide/registries.md), [Référence du registre](../reference/api/registry.md) |

## Vue d'ensemble

Voici le processus que vous allez apprendre :

```mermaid
flowchart LR
    A[fichier DDI-L<br>de l'équipe d'enquête] --> B[inspect<br>vagues et variables]
    B --> C[choisir les dimensions, la vague,<br>les langues, la réutilisation, les règles]
    C --> D[convert --validate]
    D --> E[structure SDMX<br>listes de codes, concepts, DSD]
    D --> F[provenance<br>d'où vient chaque partie]
    E --> H[magasin<br>chaque version gardée]
    E --> G[registre<br>FMR ou .Stat Suite]
```

## Horaires suggérés

Chaque total additionne les durées des modules, sans les pauses ni
la préparation.

| Formule | Modules | Avec instructeur | En autonomie |
| --- | --- | --- | --- |
| Atelier d'une demi-journée | 1 à 5 | 3 h 25 min | 2 h 20 min |
| Atelier d'une journée | 1 à 8 | 5 h 55 min | 4 h 05 min |
| Atelier de deux jours | Jour 1 : 1 à 7 ; jour 2 : 8 à 12 | 10 h 45 min | 7 h 40 min |
| En autonomie | Un module par séance | Sans objet | 7 h 40 min en douze séances : environ deux semaines et demie, à raison d'une séance par jour ouvrable |

Les modules facultatifs ajoutent 1 h 40 min avec instructeur, ou 1 h 10 min
en autonomie. Dans un atelier de deux jours, le module 14 trouve sa place
après le module 4 pour une équipe qui convertit des fichiers venus de
l'extérieur.

## Ressources complémentaires

- [Guide de l'instructeur](instructor-guide.md) : comment donner le cours, les
  durées et les erreurs fréquentes.
- [Aide-mémoire](cheat-sheet.md) : chaque commande et chaque appel Python du
  cours, par tâche.
- [Corrigés](answer-keys.md) : toutes les solutions sur une page, pour les
  instructeurs. Les apprenants peuvent plutôt ouvrir la réponse sous chaque
  exercice.
- [Guide](../guide/convert.md) : une page par tâche.
- [Référence de la ligne de commande](../reference/cli.md) : chaque commande et
  chaque option.
- [Correspondance DDI-L vers SDMX](../concepts/mapping.md) : ce que devient
  chaque objet DDI en SDMX.
