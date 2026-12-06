# Contributing / Contribuer

## English

Thank you for helping improve `ddi2sdmx`.

1. Open an issue first for anything larger than a small fix, so we can agree on
   the approach.
2. Set up a development environment:

   <!-- docs-test: skip a developer command: clones the repository and installs its environment -->

   ```bash
   git clone https://github.com/pbisson44/ddi2sdmx.git
   cd ddi2sdmx
   uv sync --locked --all-extras
   ```

3. Before you push, run the same checks as CI:

   <!-- docs-test: skip a developer command: runs every check, as CI does -->

   ```bash
   bash scripts/check.sh
   ```

4. Add a test for every change in behaviour. A DDI-L input that converts badly
   is the most useful bug report and test: put a small example in `tests/data/`.
5. Write public docstrings and user-facing text in English and French.
6. Add a line to `CHANGELOG.md` under `Unreleased`, in both languages.

The [developer guide](docs/en/about/contributing.md) has the full rules on naming,
types, tests and XML handling, and the
[quality assurance page](docs/en/about/quality.md) the checks, the definition of
done and the review checklist.

---

## Français

Merci de contribuer à `ddi2sdmx`.

1. Ouvrez d'abord un ticket pour tout changement plus important qu'une petite
   correction, afin de convenir de l'approche.
2. Préparez l'environnement de développement avec les commandes ci-dessus.
3. Avant de pousser, lancez les mêmes vérifications que l'intégration continue
   (voir ci-dessus).
4. Ajoutez un test pour chaque changement de comportement. Une entrée DDI-L mal
   convertie est le rapport de bogue le plus utile : placez un petit exemple dans
   `tests/data/`.
5. Rédigez les docstrings publiques et les textes destinés aux utilisateurs en
   anglais et en français.
6. Ajoutez une ligne au `CHANGELOG.md` sous `Unreleased`, dans les deux langues.

La page [assurance qualité](docs/fr/about/quality.md) donne les contrôles, la
définition de « terminé » et la liste de relecture. Le
[guide du développeur](docs/fr/about/contributing.md) détaille les règles de
nommage, de typage, de tests et de traitement XML.
