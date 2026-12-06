# Assurance qualité

Comment `ddi2sdmx` est testé, quels contrôles chaque changement doit passer,
et comment la qualité est mesurée. Les règles pour écrire le code et les tests
sont dans le [guide du développeur](contributing.md) ; cette page est la
procédure.

## Principes

- **Une seule porte, partout la même.** `bash scripts/check.sh` exécute tous
  les contrôles ci-dessous, dans l'ordre, sur le poste d'un contributeur comme
  dans la CI. Un passage local réussi signifie une CI réussie.
- **Un contrôle qui peut échouer est un contrôle.** Chaque porte a un seuil qui
  fait échouer l'exécution ; rien n'est « indicatif », sauf les rapports
  marqués comme tels.
- **Le comportement d'abord.** Les tests décrivent ce sur quoi un utilisateur
  peut compter ; les scénarios Gherkin le disent en langage simple.
- **Chaque bogue reçoit un test.** Une correction arrive avec le test qui
  l'aurait détecté, écrit pour échouer d'abord.

## Sortes de tests

| Sorte | Où | Ce qu'elle détecte |
| --- | --- | --- |
| Unitaire | `tests/test_<module>.py` | Une fonction ou une classe qui se trompe |
| Comportement (Gherkin) | `tests/features/*.feature`, étapes dans `tests/test_features.py` | Une promesse visible rompue : conversion, langues, vagues, configuration, formats, erreurs, provenance, registre, fichiers non fiables |
| Propriété (Hypothesis) | `tests/test_properties.py` et les autres qui utilisent `@given` | Une règle qui ne tombe que sur une entrée inhabituelle : noms bizarres, accents, autres écritures, doublons, traductions manquantes |
| Différentiel | `test_core.py`, `test_ranges.py`, `test_json.py`, `test_writers.py` | Deux mises en œuvre en désaccord : lecteurs Rust et lxml, plages Rust et expat, orjson et json, les deux écrivains SDMX-ML 3.0 |
| Aller-retour | `test_roundtrip.py` | Une écriture qui perd quelque chose : `read(render(m)) == normal_form(m)` |
| Rejeu de fuzzing | `test_fuzz.py`, corpus dans `tests/data/fuzz/` | Un plantage ou un désaccord des lecteurs sur des fichiers abîmés |
| Contrats et preuves | `test_contracts.py` (CrossHair), `test_proofs.py` (Z3) | Un ID ou une version que le schéma SDMX refuserait, pour toute chaîne |
| Nommage et documentation | `test_naming.py`, `test_docs_site.py` | Un nom privé utilisé de l'extérieur, un module public non documenté, les deux sites désalignés |
| Réel (sur demande) | `test_live_fmr.py`, `test_ai.py` (marqués `live`) | Un vrai registre ou l'API de Claude qui se comportent autrement que leurs simulations |

## Portes qualité

| Porte | Outil | Seuil | Quand |
| --- | --- | --- | --- |
| Environnement verrouillé | `uv sync --locked` | le fichier de verrouillage correspond à `pyproject.toml` | à chaque passage |
| Vulnérabilités connues | `pip-audit --strict` sur le fichier de verrouillage | 0 avis | à chaque passage |
| Lint | ruff : pycodestyle, pyflakes, imports, pyupgrade, bugbear, compréhensions, annotations, pep8-naming, accès privé, docstrings Google, McCabe, bandit, simplifications, style pytest | 0 constat ; complexité au plus 10 | à chaque passage |
| Formatage | `ruff format --check` | aucun changement | à chaque passage |
| Types | `mypy --strict`, pour Linux et pour Windows | 0 erreur | à chaque passage |
| Markdown | pymarkdown | 0 constat | à chaque passage |
| Documentation | `zensical build --strict`, anglais et français | 0 avertissement ; référence de la CLI à jour | à chaque passage |
| Lecteur Rust | `cargo fmt`, `cargo clippy -D warnings`, `cargo test` | 0 constat, tout passe | à chaque passage |
| Tests | pytest, marqueurs et configuration stricts | tout passe ; un fichier ou une base laissés ouverts font échouer leur test | à chaque passage |
| Couverture | coverage.py, lignes et branches réunies | au moins 98 % | à chaque passage |
| Mutation | mutmut sur tout le paquet, en quatre tranches | au moins le score enregistré, 86 % | chaque semaine, et à la main |
| Versions de Python | la porte sur 3.11 à 3.15, et 3.14t / 3.15t | tout passe | CI |
| Roue installée | `ddi2sdmx demo`, `inspect`, `convert --validate` depuis une installation propre | tout passe | CI |
| Publication | construction reproductible, SBOM, attestations SLSA | octets identiques à la reconstruction | flux de publication |

`scripts/quality_report.py` affiche les chiffres derrière ces portes ; la CI
l'ajoute au résumé de la tâche de test Python 3.13.

## Définition de « terminé »

Un changement est terminé quand :

1. `bash scripts/check.sh` passe.
2. Un nouveau comportement a un test unitaire, et un scénario Gherkin quand un
   utilisateur peut le voir ; une correction a le test qui échoue sans elle.
3. Les noms publics suivent les [règles de nommage](contributing.md#règles--nommage),
   ont des docstrings au style Google en anglais et en français, et figurent
   dans la référence de l'API.
4. Les changements visibles sont dans la documentation (anglais et français)
   et dans le CHANGELOG (anglais et français).
5. Un relecteur a parcouru la liste ci-dessous.

## Liste de relecture

- [ ] Les tests échouent sans le changement (ou la PR explique pourquoi on ne peut pas le montrer).
- [ ] Aucun test n'a été ignoré, supprimé ou affaibli pour passer la porte.
- [ ] Aucun `# noqa`, `# type: ignore` ou `# pragma: no cover` sans raison sur la même ligne.
- [ ] Aucun nouveau nom privé utilisé depuis un autre module.
- [ ] Les erreurs destinées aux utilisateurs sont des `Ddi2SdmxError` qui disent quoi faire.
- [ ] Les entrées non fiables passent toujours par `safe_iterparse` et les limites d'entrée.
- [ ] La sortie reste identique à l'octet pour la même entrée et la même heure `prepared`.
- [ ] Documentation et CHANGELOG à jour dans les deux langues.

## Liste de publication

1. CI au vert sur `main` pour chaque version de Python, test de la roue compris.
2. Une exécution de mutation sur `main` au seuil ou au-dessus.
3. `pip-audit` propre sur le fichier de verrouillage.
4. Version et date du CHANGELOG fixées, en anglais et en français ; version de
   `ddi2sdmx-core` relevée si le lecteur Rust a changé.
5. Fusion dans `main` : le flux de publication exécute la porte, la
   vérification de reproductibilité, le SBOM et les attestations, puis publie,
   pose les étiquettes et crée la publication GitHub
   ([Publier une version](contributing.md#publier-une-version)).

## Tests de mutation

Les tests de mutation modifient le code par petites touches (un `<` devient
`<=`, un `True` devient `False`, une ligne disparaît) et vérifient qu'un test
échoue pour chacune. Une modification qu'aucun test ne remarque (un
*survivant*) montre un test trop faible, ou du code qui ne compte pas.

<!-- docs-test: skip a developer command; a whole mutation run takes hours -->

```bash
HYPOTHESIS_PROFILE=mutation uv run mutmut run --max-children 4
uv run mutmut results                 # les survivants, par nom
uv run mutmut show ddi2sdmx.passes.x_select_wave__mutmut_3   # la modification d'un survivant
uv run python .github/scripts/mutation_report.py   # score par module
```

Pour chaque survivant :

1. **Test faible.** Ajoutez ou resserrez un test pour tuer le mutant, puis
   relancez mutmut sur ce module.
2. **Mutant équivalent.** La modification ne peut pas changer le comportement
   (par exemple une valeur par défaut jamais utilisée). Laissez-le, et
   expliquez pourquoi dans la PR.
3. **Code mort.** Rien n'en dépend : supprimez le code.

Le flux hebdomadaire (`mutation.yml`) traite tout le paquet en quatre tranches
côte à côte et échoue sous son seuil, `MUTATION_MIN_SCORE`. Le seuil ne fait
que monter : quand une exécution obtient mieux, montez-le au nouveau score,
arrondi vers le bas. Les tests marqués `rocksdb` sont exclus des exécutions de
mutation (voir le [guide du développeur](contributing.md#tests-de-mutation)).

### Score au 2026-11-22

Les scores les plus bas sont dans du code fait surtout de formulations et de
câblage : la CLI (ses décorateurs d'options s'exécutent à l'import, où mutmut
ne peut pas les tuer), les invites de la correspondance assistée par Claude,
et le processus enfant du bac à sable. Les survivants y sont surtout du texte
de message. Dans le chemin de conversion, les lecteurs, la planification, les
écrivains et la provenance dépassent pour la plupart 90 % ; les plus faibles y
sont la validation (`transform.validate`, 78 %) et le magasin SPARQL (82 %,
dont les tests sur disque sont exclus des exécutions de mutation).

| Module | Score | Détectés | Mutants |
| --- | --- | --- | --- |
| `ddi2sdmx.cli` | 43,9 % | 105 | 239 |
| `ddi2sdmx.ai` | 62,4 % | 339 | 543 |
| `ddi2sdmx.input_validation` | 66,7 % | 22 | 33 |
| `ddi2sdmx.sandbox` | 69,9 % | 248 | 355 |
| `ddi2sdmx.batch` | 71,1 % | 138 | 194 |
| `ddi2sdmx.search.engine` | 73,1 % | 514 | 703 |
| `ddi2sdmx.search.index` | 75,4 % | 98 | 130 |
| `ddi2sdmx.registry.client` | 76,8 % | 327 | 426 |
| `ddi2sdmx.signing` | 77,0 % | 47 | 61 |
| `ddi2sdmx.transform.validate` | 78,0 % | 390 | 500 |
| `ddi2sdmx.coedit` | 79,7 % | 47 | 59 |
| `ddi2sdmx.rules` | 80,3 % | 98 | 122 |
| `ddi2sdmx.reuse` | 81,2 % | 281 | 346 |
| `ddi2sdmx.proofs` | 81,7 % | 263 | 322 |
| `ddi2sdmx.provenance.sparql` | 82,2 % | 83 | 101 |
| `ddi2sdmx.parser.fragments` | 84,3 % | 129 | 153 |
| `ddi2sdmx.inspection` | 85,0 % | 119 | 140 |
| `ddi2sdmx.registry` | 85,1 % | 114 | 134 |
| `ddi2sdmx.parser.question` | 86,3 % | 82 | 95 |
| `ddi2sdmx.registry.diff` | 87,7 % | 507 | 578 |
| `ddi2sdmx.provenance.ranges` | 88,8 % | 119 | 134 |
| `ddi2sdmx.store` | 89,5 % | 426 | 476 |
| `ddi2sdmx.config` | 90,4 % | 113 | 125 |
| `ddi2sdmx.frontends.ddi_codebook` | 90,6 % | 300 | 331 |
| `ddi2sdmx.parser.physical` | 91,1 % | 164 | 180 |
| `ddi2sdmx.parser.detect` | 91,8 % | 67 | 73 |
| `ddi2sdmx.mapping` | 91,8 % | 112 | 122 |
| `ddi2sdmx.limits` | 92,3 % | 24 | 26 |
| `ddi2sdmx.canonical` | 93,2 % | 41 | 44 |
| `ddi2sdmx.provenance.prov_builder` | 93,4 % | 369 | 395 |
| `ddi2sdmx.backends.roundtrip` | 94,7 % | 391 | 413 |
| `ddi2sdmx.backends.sdmx_ml21` | 95,0 % | 760 | 800 |
| `ddi2sdmx.backends.generated` | 95,3 % | 362 | 380 |
| `ddi2sdmx.keys` | 95,5 % | 147 | 154 |
| `ddi2sdmx.transform.sdmx_builder` | 96,3 % | 184 | 191 |
| `ddi2sdmx.frontends.ddi_lifecycle` | 96,8 % | 61 | 63 |
| `ddi2sdmx.backends.sdmx_json20` | 97,1 % | 237 | 244 |
| `ddi2sdmx.parser.variable` | 97,5 % | 499 | 512 |
| `ddi2sdmx._json` | 98,0 % | 49 | 50 |
| `ddi2sdmx.lineage` | 98,1 % | 152 | 155 |
| `ddi2sdmx` | 98,1 % | 419 | 427 |
| `ddi2sdmx.backends.sdmx_ml30` | 98,9 % | 707 | 715 |
| `ddi2sdmx.backends` | 100,0 % | 41 | 41 |
| `ddi2sdmx.backends.structure` | 100,0 % | 264 | 264 |
| `ddi2sdmx.exceptions` | 100,0 % | 2 | 2 |
| `ddi2sdmx.frontends` | 100,0 % | 16 | 16 |
| `ddi2sdmx.model` | 100,0 % | 34 | 34 |
| `ddi2sdmx.parser.document` | 100,0 % | 21 | 21 |
| `ddi2sdmx.parser.text` | 100,0 % | 77 | 77 |
| `ddi2sdmx.passes` | 100,0 % | 110 | 110 |
| `ddi2sdmx.reproducible` | 100,0 % | 36 | 36 |
| `ddi2sdmx.transform.id_utils` | 100,0 % | 88 | 88 |
| **Tout le paquet** | **86,7 %** | **10 343** | **11 933** |

## Tests instables

Un test qui échoue parfois est un bogue du test ou du code. Ne relancez pas la
CI pour passer outre et ne l'ignorez pas. Reproduisez-le (`-p no:randomly`, un
`--hypothesis-seed` fixe, la même version de Python), trouvez la cause, et
corrigez-la dans le même changement ou un changement dédié.

## Couverture

Lignes et branches sont comptées ensemble et doivent rester à 98 % ou plus. Le
code qui ne peut pas s'exécuter en test (une branche pour une autre
plateforme, un contrôle défensif que les types excluent déjà) peut porter
`# pragma: no cover` avec la raison sur la même ligne. Préférez un test.

## Sécurité

- **Code :** règles bandit (ruff `S`) partout ; pas d'`assert` dans le paquet
  pour les contrôles qui comptent.
- **Entrées :** un fichier qui déclare des entités XML est refusé ; tout autre
  fichier XML est analysé sans DTD ni accès réseau, avec des limites de taille
  et d'objets ; `--sandbox` ajoute un
  processus limité. Voir
  [Fichiers de source non fiable](../guide/untrusted-files.md).
- **Dépendances :** `pip-audit` à chaque passage ; Dependabot pour Python,
  Rust et GitHub Actions, chaque mois.
- **Publications :** constructions reproductibles, SBOM CycloneDX et provenance
  SLSA.
- **Signalement :** voir la [politique de sécurité](security.md).
