---
description: >-
  Module 2 du cours ddi2sdmx : installer ddi2sdmx, vérifier qu'il fonctionne,
  ajouter les extras dont vous avez besoin et obtenir les fichiers du cours.
---

# Module 2 : Installer ddi2sdmx

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Installer `ddi2sdmx` avec pip, uv ou pipx, depuis PyPI ou, avant
      la première version, depuis GitHub.
    - **O2.** Vérifier l'installation avec `ddi2sdmx --version` et trouver les
      options d'une commande avec `--help`.
    - **O3.** Ajouter un extra facultatif, et dire de quel extra une commande
      a besoin.
    - **O4.** Écrire les fichiers du cours avec `ddi2sdmx demo --with-inputs`,
      et dire à quoi sert chacun.

**Prérequis :** [Module 1](module-01-ddi-and-sdmx.md)

**Durée :** 20 min en autonomie / 30 min avec instructeur.

**Nouveau dans ce module :** `pip install ddi2sdmx`, les extras comme
`ddi2sdmx[fast]`, `ddi2sdmx --version`, `ddi2sdmx --help`,
`ddi2sdmx demo --with-inputs`

---

## 1. Ce qu'il vous faut

`ddi2sdmx` demande **Python 3.11 ou plus récent** et fonctionne sous Linux,
macOS et Windows. Vérifiez votre Python dans un terminal (sous Windows, `py`
au lieu de `python`) :

<!-- docs-test: skip shows the Python version of the reader's computer -->

```bash
python --version
```

Travaillez dans un environnement virtuel, pour que le cours ne change pas le
Python qu'utilisent vos autres outils :

<!-- docs-test: skip creates a virtual environment -->

```bash
python -m venv .venv
source .venv/bin/activate        # sous Windows : .venv\Scripts\activate
```

---

## 2. Installer

Choisissez l'un des trois installateurs. Ils donnent tous la même commande
`ddi2sdmx`.

=== "pip"

    <!-- docs-test: skip installs a package -->

    ```bash
    pip install ddi2sdmx
    ```

=== "uv"

    <!-- docs-test: skip installs a package -->

    ```bash
    uv tool install ddi2sdmx      # la ligne de commande, dans son propre environnement
    uv add ddi2sdmx               # ou comme dépendance de votre projet
    ```

=== "pipx"

    <!-- docs-test: skip installs a package -->

    ```bash
    pipx install ddi2sdmx
    ```

!!! note "Avant la publication de la version 0.0.1 sur PyPI"
    En attendant la publication de la première version, installez depuis
    GitHub :

    <!-- docs-test: skip installs a package -->

    ```bash
    pip install "ddi2sdmx @ git+https://github.com/pbisson44/ddi2sdmx"
    ```

---

## 3. Vérifier que tout fonctionne

```console
$ ddi2sdmx --version
ddi2sdmx, version ...
```

`--help` liste les commandes ; chaque commande a son propre `--help` :

```console
$ ddi2sdmx --help
Usage: ddi2sdmx [OPTIONS] COMMAND [ARGS]...
...
Commands:
  apply             Publie une conversion dans un registre avec la version...
  batch             Lance plusieurs conversions à la fois, une par fichier...
  convert           Convertit un fichier DDI-L en définition de structure...
  demo              Exécute l'exemple du sondage sur la population active...
  inspect           Affiche les vagues, les tableaux et les composantes...
...
```

Les commandes et leurs options sont décrites en français quand la langue de
votre système est le français (`LANG=fr_CA.UTF-8`, par exemple), et en anglais
sinon. Les mots fixes de Click (`Usage`, `Options`, `Commands`) restent en
anglais. La
[référence de la ligne de commande](../reference/cli.md) donne le même texte
pour chaque commande.

---

## 4. Extras facultatifs

L'installation de base convertit, valide et enregistre la provenance. Les
**extras** ajoutent le reste. Nommez-les entre crochets, séparés par des
virgules :

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[fast,sparql]"
```

| Extra | Ajoute | Utilisé par | Module |
| --- | --- | --- | --- |
| `fast` | Un lecteur écrit en Rust : environ deux fois plus rapide, même résultat | chaque conversion | |
| `validate` | `sdmx1`, un deuxième avis sur la sortie | `--validate` | 4 |
| `proofs` | Le solveur Z3 | `prove` | 8 |
| `sparql` | Oxigraph, une base de données SPARQL | `prov load`, `prov query`, `prov trace` | 9 |
| `registry` | `httpx`, pour parler à un registre | `plan`, `apply` | 11 |
| `search` | Une recherche tolérante aux fautes de frappe | `search` | 13 |
| `sign` | Sigstore | `sign`, `verify-signature` | 15 |
| `ai` | Le SDK d'Anthropic | `suggest --ai` | 7 |

Une commande qui a besoin d'un extra manquant vous dit lequel installer. Pour
tout le cours, installez-les tous d'un coup :

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[fast,validate,proofs,sparql,registry,search,sign]"
```

---

## 5. Les fichiers du cours

Créez un dossier pour le cours et écrivez-y les fichiers d'exemple :

```console
$ ddi2sdmx demo --with-inputs
Wrote LFS.xml
Wrote Ireland_LabourSurvey.xml
Wrote Survey_series.xml
Demo complete!
  SDMX DSD  : LFS_DSD.xml
  Provenance: LFS_provenance.ttl
...
```

Vous avez maintenant trois fichiers d'entrée et deux sorties :

| Fichier | Ce que c'est | Utilisé dans |
| --- | --- | --- |
| `LFS.xml` | L'Enquête sur la population active de l'Irlande, 2020, en DDI-L 3.3 : cinq variables, une vague | Modules 3 à 5 |
| `Ireland_LabourSurvey.xml` | Ses questions, dans un fichier DDI-L à part | Module 4 |
| `Survey_series.xml` | Une petite enquête à deux vagues, 2024 et 2025, en anglais et en français | Modules 5 et 6 |
| `LFS_DSD.xml` | La structure SDMX que la démo a construite à partir de `LFS.xml` | |
| `LFS_provenance.ttl` | D'où vient chacune de ses parties | Module 9 |

Sans `--with-inputs`, `demo` n'écrit que les deux sorties : une vérification
rapide que l'installation fonctionne.

---

## Exercices

!!! example "Scénario"
    Votre équipe suivra le cours ensemble la semaine prochaine. Vous préparez
    un ordinateur portable pour l'instructeur et vérifiez qu'il a tout ce que
    le cours utilise.

**Exercice 1 (O1, O2).** Dans un nouvel environnement virtuel, installez
`ddi2sdmx` et affichez sa version. Ensuite, trouvez avec `--help` l'option de
`inspect` qui écrit un fichier de configuration de départ.

??? success "Réponse"
    <!-- docs-test: skip creates a virtual environment and installs a package -->

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install ddi2sdmx
    ```

    ```console
    $ ddi2sdmx --version
    ddi2sdmx, version ...
    $ ddi2sdmx inspect --help
    Usage: ddi2sdmx inspect [OPTIONS] FILE
    ...
      --write-config FILE ...
    ...
    ```

    L'option est `--write-config FILE`.

**Exercice 2 (O3).** Le module 9 interroge la provenance avec
`ddi2sdmx prov query`, et le module 8 prouve des IDs avec `ddi2sdmx prove`.
De quels extras ont-ils besoin, et quelle commande unique installe les deux ?

??? success "Réponse"
    `prov query` a besoin de `sparql`, et `prove` a besoin de `proofs` :

    <!-- docs-test: skip installs a package -->

    ```bash
    pip install "ddi2sdmx[sparql,proofs]"
    ```

**Exercice 3 (O4).** Dans un dossier vide, écrivez les fichiers du cours.
Quel fichier utiliseriez-vous pour vous exercer à choisir une vague, et
pourquoi celui-là ?

??? success "Réponse"
    ```console
    $ ddi2sdmx demo --with-inputs
    Wrote LFS.xml
    Wrote Ireland_LabourSurvey.xml
    Wrote Survey_series.xml
    ...
    ```

    `Survey_series.xml` : c'est le seul fichier à deux vagues (2024 et 2025).
    `LFS.xml` n'en a qu'une.

---

## Quiz

???+ question "Question 1 (O1) : Quelles versions de Python peuvent exécuter `ddi2sdmx` ?"
    **A.** 3.8 et plus récent.

    **B.** 3.10 et plus récent.

    **C.** 3.11 et plus récent.

    **D.** Seulement 3.13.

    ??? success "Réponse"
        **C.** Python 3.11 ou plus récent, sous Linux, macOS et Windows.

???+ question "Question 2 (O2) : Comment voir toutes les options de la commande `convert` ?"
    **A.** `ddi2sdmx --help convert`

    **B.** `ddi2sdmx convert --help`

    **C.** `ddi2sdmx help convert`

    **D.** `ddi2sdmx --version convert`

    ??? success "Réponse"
        **B.** Chaque commande a son propre `--help`. La
        [référence de la ligne de commande](../reference/cli.md) donne le même
        texte.

???+ question "Question 3 (O3) : Vous lancez `ddi2sdmx prov query` et il demande un extra. Quelle installation règle le problème ?"
    **A.** `pip install "ddi2sdmx[registry]"`

    **B.** `pip install "ddi2sdmx[sparql]"`

    **C.** `pip install "ddi2sdmx[fast]"`

    **D.** `pip install sparql`

    ??? success "Réponse"
        **B.** L'extra `sparql` installe Oxigraph, qu'utilisent `prov load`,
        `prov query` et `prov trace`.

???+ question "Question 4 (O3) : Que change l'extra `fast` dans le SDMX que vous obtenez ?"
    **A.** Rien : la sortie est la même, elle est seulement produite plus vite.

    **B.** Il écrit du SDMX-JSON au lieu du XML.

    **C.** Il saute la validation.

    **D.** Il supprime la provenance.

    ??? success "Réponse"
        **A.** Il ajoute un lecteur écrit en Rust. Les tests vérifient que les
        deux lecteurs donnent la même sortie, octet pour octet.

???+ question "Question 5 (O4) : Vous lancez `ddi2sdmx demo` sans `--with-inputs`. Quels fichiers obtenez-vous ?"
    **A.** `LFS.xml` et `Survey_series.xml`.

    **B.** `LFS_DSD.xml` et `LFS_provenance.ttl`.

    **C.** Les cinq fichiers du cours.

    **D.** Aucun : `demo` ne fait qu'afficher un résumé.

    ??? success "Réponse"
        **B.** Seulement les sorties. `--with-inputs` ajoute les trois fichiers
        d'entrée.

---

## Faites le point

- [ ] Je peux installer `ddi2sdmx` avec pip, uv ou pipx. (O1)
- [ ] Je peux afficher la version et trouver les options d'une commande avec
  `--help`. (O2)
- [ ] Je peux installer un extra et dire de quel extra une commande a besoin.
  (O3)
- [ ] Je peux écrire les fichiers du cours avec `ddi2sdmx demo --with-inputs`
  et dire à quoi sert chacun. (O4)

---

!!! tip "Notes pour l'instructeur"
    - **Préparez la salle.** Si vous le pouvez, installez le cours sur chaque
      poste avant la séance : dans les salles de formation, l'accès au réseau
      est souvent lent ou filtré. Un fichier wheel copié sur une clé USB
      s'installe avec `pip install ddi2sdmx-*.whl`.
    - **Erreur fréquente :** sous Windows, les participants tapent `python` et
      tombent sur le Microsoft Store. Utilisez plutôt `py`.
    - **Erreur fréquente :** dans zsh (le shell par défaut de macOS),
      `pip install ddi2sdmx[fast]` sans guillemets échoue avec le message
      « no matches found ». Gardez les guillemets.
    - **Vérifiez les fichiers du cours.** Demandez à chacun de lancer
      `ddi2sdmx demo --with-inputs` dans un dossier vide qu'il gardera pendant
      tout le cours. Chaque module suivant part de ce dossier.
