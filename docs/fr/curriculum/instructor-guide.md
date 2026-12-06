---
description: >-
  Comment donner le cours ddi2sdmx : préparer la salle, minuter chaque module,
  les erreurs les plus fréquentes des apprenants, et adapter le cours à vos
  propres fichiers.
---

# Guide de l'instructeur

Ce guide s'adresse à la personne qui donne le cours à une équipe. Chaque
module se termine aussi par ses propres notes pour l'instructeur ; cette page
couvre ce qui touche tout le cours.

## Avant le cours

**Une semaine avant :**

- Vérifiez que chaque apprenant a Python 3.11 ou plus récent et peut installer
  des paquets. Dans beaucoup de bureaux, il faut pour cela une demande au
  service informatique : faites-la tôt.
- Installez vous-même le cours sur un poste libre, avec chaque extra
  qu'utilisent les modules, et lancez les commandes de chaque module. Cela
  prend environ une heure et révèle les problèmes que vos apprenants
  rencontreraient. Le niveau 2 utilise deux extras : `proofs` au module 8
  et `sparql` au module 9 ; installez donc aussi
  `"ddi2sdmx[proofs,sparql]"` sur les postes des apprenants.
- Décidez si les apprenants utiliseront leurs propres fichiers DDI dans les
  exercices (voir [Utiliser vos propres fichiers](#utiliser-vos-propres-fichiers)).
  Si oui, demandez-les dès maintenant.

**Le jour même :**

- Demandez à chaque apprenant de créer un dossier pour le cours et d'y lancer
  `ddi2sdmx demo --with-inputs`. Chaque module part de ce dossier.
- Gardez l'[aide-mémoire](cheat-sheet.md) ouvert sur un deuxième écran, ou
  imprimé.
- Gardez les [corrigés](answer-keys.md) pour vous : les apprenants peuvent
  ouvrir chaque réponse sur la page du module quand ils sont prêts.

Les commandes ci-dessous vérifient un poste d'un seul coup : la version, les
fichiers du cours et une conversion validée.

```bash
ddi2sdmx --version
ddi2sdmx demo --with-inputs
ddi2sdmx convert --physical LFS.xml --output-sdmx check.xml --validate
```

## Minutage

Les durées sont celles que donne chaque module. Les durées avec instructeur
comprennent les démonstrations et la discussion ; ajoutez-y les pauses.

| Module | En autonomie | Avec instructeur | Où passe le temps |
| --- | --- | --- | --- |
| 1. DDI et SDMX | 30 min | 45 min | L'exercice où l'on classe les colonnes du tableau : laissez le groupe débattre |
| 2. Installer ddi2sdmx | 20 min | 30 min | Les problèmes d'installation : réglez-les avant le jour du cours si vous le pouvez |
| 3. Regarder dans un fichier DDI | 30 min | 40 min | La lecture du tableau des composantes, ligne par ligne |
| 4. Votre première conversion | 30 min | 45 min | Ouvrir la sortie et y trouver la DSD |
| 5. Langues, formats et fichiers de configuration | 30 min | 45 min | La modification du fichier de configuration |
| 6. Vagues d'enquête et séries | 30 min | 45 min | La DSD fusionnée qu'on obtient sans `--physical-instance`, et son avertissement |
| 7. Réutiliser des listes de codes et des concepts existants | 30 min | 45 min | La lecture de la liste de `suggest`, et le choix de ce qu'on garde |
| 8. Règles de correspondance, clé tirée des données et preuves | 45 min | 60 min | L'écriture de règles qui conviennent aux deux vagues, puis la clé tirée d'un fichier de données |
| 9. Provenance | 40 min | 55 min | La lecture du graphe : quel objet SDMX vient de quel élément DDI |
| 10. Versions reproductibles et magasin | 40 min | 55 min | La correction enregistrée plus tard, et `as-of` avec `--known-at` |
| 11. Plusieurs conversions, et la publication dans un registre | 45 min | 60 min | Le calcul de la version suivante, et ce que `apply` refuse de faire |
| 12. Projet de synthèse | 90 min | 120 min | Les trois projets, en duo ; gardez 15 minutes pour revoir les grilles |
| 13. Trouver des variables, des codes et des concepts (facultatif) | 20 min | 30 min | Les recherches dans les deux langues, et ce que change un seul choix d'entraînement |
| 14. Les fichiers que vous n'avez pas écrits (facultatif) | 30 min | 40 min | Chaque refus, son message et son code de sortie |
| 15. Signer ce que vous publiez (facultatif) | 20 min | 30 min | Ce qu'une signature prouve et qu'une empreinte ne prouve pas |

Un atelier d'une demi-journée couvre les modules 1 à 5 en environ
3 h 25 min d'enseignement ; une journée, les modules 1 à 8 en 5 h 55 min ;
deux jours, les modules 1 à 12 en 10 h 45 min. Sur deux jours, terminez le
premier par le module 7 : le deuxième jour commence alors par les règles,
sur des fichiers que le groupe connaît déjà, et se termine par le projet de
synthèse. Les modules facultatifs ajoutent 1 h 40 min ; le module 14 trouve
sa place après le module 4 pour une équipe qui convertit des fichiers venus
de l'extérieur.

**Registres.** Le module 11 montre `plan` et `apply` sans les lancer : le
cours n'a besoin d'aucun registre. Si votre bureau a une instance d'essai de
FMR ou de .Stat Suite, lancez-y les commandes du module, avec les
identifiants tirés de variables d'environnement, jamais dans le registre de
production.

## Animer une séance

- **Tapez les commandes en direct.** Les apprenants suivent mieux quand ils
  voient la commande tapée et la sortie apparaître, erreurs comprises, que
  quand ils lisent une diapositive.
- **Faites les exercices en duo.** L'un tape, l'autre lit l'exercice et compare
  la sortie avec la page. Échangez les rôles à chaque exercice.
- **Faites du quiz une discussion.** Lisez une question à voix haute, laissez
  chaque duo choisir une lettre, puis demandez à deux duos qui ont répondu
  différemment de s'expliquer.
- **Terminez chaque module par Faites le point.** Demandez à chacun de cocher
  la liste en silence. Une ligne que beaucoup laissent vide vous dit quelle
  partie reprendre.

## Erreurs fréquentes

Elles reviennent dans presque chaque groupe :

| Erreur | Symptôme | Solution |
| --- | --- | --- |
| Lancer une commande hors du dossier du cours | `File not found` | `cd` vers le dossier du cours |
| `--dimension SEX,REGION` | `Unknown dimension variable(s)` | Répétez l'option : `--dimension SEX --dimension REGION` |
| Pas de `--output-sdmx` | Un écran rempli de XML | Ajoutez `--output-sdmx FILE` |
| Pas de guillemets autour des extras dans zsh | `no matches found` | `pip install "ddi2sdmx[fast]"` |
| S'attendre à un libellé français qui n'est pas dans le fichier | Des noms en anglais dans une sortie bilingue | Ajoutez le libellé dans le fichier DDI ; `ddi2sdmx` ne traduit pas |
| `lang = "en, fr"` dans un fichier de configuration | Des noms en anglais seulement, sans avertissement | `lang = ["en", "fr"]` |
| Pas de `--physical-instance` sur un fichier de série | `Warning: ... has 2 waves`, et une seule DSD pour toutes les vagues | Ajoutez `--physical-instance`, avec un ID donné par `inspect` |
| Un ID de vague avec la mauvaise casse | `'PI-2025' is not a wave in this file` | Copiez l'ID que liste `inspect` |
| `--reuse` sans le fichier qui définit la liste de codes | `... is not in the references` | Ajoutez `--reuse-from FILE` |
| Un rôle mal écrit dans un fichier de règles | `role: Input should be 'dimension' or 'attribute'` | Corrigez l'orthographe ; lancez `ddi2sdmx mapping` avant de convertir |
| La racine courte de `history` dans `store diff` | `No object ... in the store.` | Utilisez la racine complète qu'a affichée `record` |
| Une faute de frappe dans `--db` | Un historique vide, et `verify` réussit | Vérifiez le nom du fichier : la faute a créé un nouveau magasin, vide |

## Utiliser vos propres fichiers

Les fichiers du cours sont petits exprès : cinq variables, un questionnaire,
une série de deux vagues. Une fois qu'un groupe a terminé le niveau 1, le
meilleur exercice est un fichier qui lui appartient :

1. Demandez à l'équipe d'enquête l'exportation DDI-L d'une enquête, avec son
   questionnaire s'il est dans un fichier à part.
2. Lancez `ddi2sdmx inspect` sur ce fichier avec le groupe, avant toute
   conversion. Les vrais fichiers ont plus de variables, plusieurs vagues, et
   des libellés qui manquent dans une langue : chacun de ces points mérite une
   discussion.
3. Laissez chaque duo proposer les dimensions, puis comparez. Il y a rarement
   une seule bonne réponse ; il y a des clés que les tableaux publiés peuvent
   utiliser, et d'autres qu'ils ne peuvent pas utiliser.
4. Au niveau 2, demandez un fichier de série, et le fichier SDMX d'une liste
   de codes que le bureau publie déjà. Les modules 6 et 7 sur ces fichiers
   sont ce qui, dans le cours, ressemble le plus à une vraie diffusion.

Les fichiers exportés par Colectica, le DDI Questionnaire Designer ou d'autres
outils fonctionnent tous. Un fichier DDI-Codebook 2.5 ou 2.6 fonctionne aussi.

## Évaluation

Il n'y a pas d'examen. Le [projet de synthèse](module-12-capstone.md) est
l'évaluation du cours : trois projets, chacun avec une grille dont chaque
ligne est atteinte ou pas encore. Ses notes pour l'instructeur disent comment
le mener et le corriger. Pour garder une trace des progrès en chemin,
utilisez :

- la liste **Faites le point** de chaque module, cochée par l'apprenant ;
- les réponses au quiz, données en duo ;
- pour une équipe qui en veut plus, la conversion d'un de ses propres fichiers,
  avec un fichier de configuration, révisée par l'instructeur.
