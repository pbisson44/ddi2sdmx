# Guide du développeur

Ce guide couvre tout ce dont vous avez besoin pour contribuer à `ddi2sdmx`.
Suivez ces règles pour garder le code propre, testable et facile à comprendre.

---

## Démarrage rapide

<!-- docs-test: skip a developer command: clones the repository and runs every check -->

```bash
git clone https://github.com/pbisson44/ddi2sdmx
cd ddi2sdmx
bash scripts/check.sh   # installe l'environnement verrouillé, puis tous les contrôles
```

`scripts/check.sh` exécute `uv sync --locked`, ruff (lint, nommage,
docstrings, complexité, sécurité, formatage), `mypy --strict` (pour Linux, puis
pour Windows), pymarkdown sur chaque fichier Markdown suivi, les deux sites de
documentation, les contrôles Rust, et pytest avec un seuil de 98 % sur la
couverture des lignes et des branches réunies. Tout avertissement fait échouer
le test qui le lève, donc aussi un fichier ou une base qu'un test laisse ouvert
(`ResourceWarning`) ; `pyproject.toml` liste les deux avertissements d'autres
bibliothèques qui sont laissés passer, et pourquoi. La CI exécute le même script : un passage local
réussi signifie une CI réussie. La CI l'exécute sur Python 3.11 à 3.15, et
chacune de ces tâches doit réussir pour une fusion. Pour l'exécuter localement sur un autre Python sans toucher à `.venv` :
`UV_PROJECT_ENVIRONMENT=.venv-315 UV_PYTHON=3.15 bash scripts/check.sh`. Les
arguments supplémentaires vont à pytest : `bash scripts/check.sh -m "not slow"`.

**Sous Windows.** L'extra `fast` construit le lecteur Rust à partir de
`rust/ddi2sdmx-core`, et Rust sous Windows utilise l'éditeur de liens C++ de
Microsoft. Si `uv sync` s'arrête sur « linker `link.exe` not found », soit
passez le lecteur Rust (ddi2sdmx lit alors avec lxml, et les tests qui en ont
besoin sont ignorés) :

<!-- docs-test: skip a developer command for Windows: installs packages -->

```powershell
uv sync --all-extras --all-groups --no-install-package ddi2sdmx-core
```

soit installez les Build Tools de Visual Studio avec la charge de travail C++,
ouvrez un nouveau terminal et relancez la synchronisation :

<!-- docs-test: skip installs the Visual Studio Build Tools on Windows -->

```powershell
winget install Microsoft.VisualStudio.2022.BuildTools --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

`scripts/check.sh` est un script bash : lancez-le depuis Git Bash ou WSL. Une
fois `ddi2sdmx-core` sur PyPI, installer `ddi2sdmx[fast]` ne demande aucun
compilateur : seule sa construction depuis ce dépôt en a besoin.

---

## Structure du paquet

<!-- docs-test: skip an annotated sketch of src/ddi2sdmx/, not a file -->

```text
src/ddi2sdmx/
├── __init__.py          # API publique : convert(), ConversionResult, etc.
├── _version.py          # (interne) Source unique pour le numéro de version
├── _json.py             # (interne) orjson s'il est installé, sinon json : mêmes octets
├── constants.py         # (interne) Tous les URI d'espaces de noms et NS_MAP
├── exceptions.py        # Ddi2SdmxError — la seule exception personnalisée
├── cli.py               # CLI Click : main() et ses commandes (reference/cli.md)
├── ai.py                # propose() : propositions de correspondance de Claude, vérifiées ici
├── input_validation.py  # input_errors() : l'entrée contre le XSD DDI officiel
├── keys.py              # (interne) Clés minimales à partir des données : --key-from
├── reuse.py             # suggest() : listes de codes et concepts à réutiliser
├── rules.py             # Règles du modèle d'information SDMX et motifs d'ID et de version
├── config.py            # ConvertConfig (pydantic), read_config(), load_config()
├── inspection.py        # inspect_file(), starter_config() — la commande inspect
├── reproducible.py      # prepared_time(), content_id(), object_hash() — sortie identique à l'octet
├── canonical.py         # canonical() (C14N 2.0, JSON trié), content_ids()
├── mapping.py           # Fichier de règles typé -> dimensions et réutilisation
├── metadata.py          # build_reference_metadata() : la documentation d'étude en métadonnées de référence SDMX
├── metadata_formats.py  # report_json(), msd_ml21() : ces métadonnées sous les formes que prennent les registres
├── proofs.py            # Preuves Z3 : IDs et versions conformes au XSD
├── model.py             # Le modèle commun : Variable, CodeList, DdiDocument...
├── batch.py             # cached_read(), convert_many() : incrémental, parallèle
├── store.py             # Store : versions adressées par contenu, bitemporelles
├── lineage.py           # build_lineage() : graphe de Merkle entrées → sorties
├── signing.py           # sign_file(), verify_file() : Sigstore, sans clé
├── coedit.py            # SharedSettings : coédition CRDT des paramètres
├── limits.py            # InputLimits : plafonds de taille et d'objets à la lecture
├── sandbox.py           # Analyse dans un processus limité ; JSON en retour, sans pickle
├── frontends/           # 1. Lire : un lecteur par norme d'entrée
│   ├── __init__.py      #    registre FRONTENDS, read_document()
│   ├── ddi_lifecycle.py #    DDI-L 3.1/3.2/3.3 (enveloppe parser/)
│   ├── lifecycle_study.py #  La documentation d'étude d'un fichier DDI-L, en chemins DDI-Codebook
│   └── ddi_codebook.py  #    DDI-Codebook 2.5 et 2.6, nCube compris
├── passes.py            # (interne) 2. Étapes : select_wave(), select_ncube(), enrich_variables()
├── transform/           # (interne)
│   ├── sdmx_builder.py  # 3. Planifier : plan_structure() ; build_sdmx_xml() (raccourci 3.0)
│   ├── cube.py          #    plan_cube() : la DSD d'un nCube
│   ├── id_utils.py      #    sdmx_id(), code_id(), UniqueIds et helpers d'identifiants
│   └── validate.py      #    Schéma + vérification des IDs et références, tous formats
├── backends/            # 4. Écrire : un rédacteur par format de sortie
│   ├── __init__.py      #    registre BACKENDS, validate_output()
│   ├── structure.py     #    StructureMessage, resolve_structure() : le contenu, une fois
│   ├── sdmx_ml30.py     #    SDMX-ML 3.0 : render(), render_stream()
│   ├── generated.py     #    Second rédacteur SDMX-ML 3.0 tiré du XSD ; cross_check()
│   ├── roundtrip.py     #    read(), normal_form() : aller-retour sans perte
│   ├── sdmx_ml21.py     #    SDMX-ML 2.1
│   └── sdmx_json20.py   #    SDMX-JSON 2.0.0
├── parser/              # (interne, sauf document.parse_document) Lecture DDI-L
│   ├── detect.py        #    detect_format(), detect_ddi_version(), build_ns()
│   ├── fragments.py     #    iter_objects(), safe_iterparse()
│   ├── physical.py, variable.py, question.py, study.py, text.py, document.py
├── schemas/             # XSD officiels SDMX-ML 3.0/2.1, schéma SDMX-JSON 2.0,
│                        # config.schema.json (voir schemas/README.md)
├── registry/            # 5. Publier : plan/apply vers FMR ou .Stat Suite
│   ├── __init__.py      #    plan(), apply(), RegistryPlan
│   ├── client.py        #    FmrRegistry, DotStatRegistry (httpx, identifiants d'env.)
│   ├── reference.py     #    metadata_plan() : publie aussi les métadonnées de référence
│   └── diff.py          #    snapshot(), compare(), bump() : versions sémantiques SDMX
├── provenance/
│   ├── prov_builder.py  # build_provenance()
│   ├── ranges.py        # element_ranges() : plages d'octets (Rust ou expat)
│   └── sparql.py        # ProvStore : Oxigraph, SPARQL sur plusieurs conversions
├── search/
│   ├── engine.py        # Catalog : FTS5, fautes, EN/FR, vecteurs, apprentissage, graphe
│   ├── index.py         # MetadataIndex (en mémoire, simple)
│   └── themes.py        # Dictionnaire CONCEPT_THEMES
└── examples/            # (interne)
    ├── run_lfs_demo.py  #    Ce que lance `ddi2sdmx demo`
    └── lfs/             #    Fichiers DDI-L d'exemple inclus
```

La conversion est une chaîne : un **lecteur** lit le fichier dans le modèle
commun, les **étapes** choisissent la vague et ajoutent le texte,
`plan_structure` décide des composantes, `resolve_structure` fixe une fois tous
les IDs et noms, et un **rédacteur** écrit ce message dans le format choisi.
Seuls les lecteurs connaissent une norme d'entrée, et seuls les rédacteurs un
format de sortie.

Le répertoire `demo/` à la racine du dépôt contient des scripts de démonstration autonomes.
Ils ne font pas partie du paquet installé.

---

## Règles : nommage

Ce qui est public est décidé par `__all__`, et le soulignement initial marque
ce qui est privé à un module :

| Forme | Sens | Règle |
| --- | --- | --- |
| Dans le `__all__` d'un module public | **API publique** | Documentée dans la référence de l'API (`docs/*/reference/api/`) ; tout changement va au CHANGELOG |
| Sans soulignement, hors de `__all__` | **Interne au paquet** : partagé entre modules, pas pour les utilisateurs | Peut être importé partout dans `ddi2sdmx` et par les tests |
| `_nom` | **Privé** à son module | Jamais importé ni atteint depuis un autre module, tests compris |
| `_module.py` | **Module interne** (`_json`, `_version`) | Tout ce qu'il contient est interne |

- **Chaque module définit `__all__`.** Un module interne le dit avec
  `__all__: list[str] = []  # internal module: nothing here is public API`.
- **Un helper partagé par deux modules est interne au paquet, pas privé.**
  Retirez le soulignement et laissez-le hors de `__all__` (par exemple
  `parser.fragments.elem_id`).
- **Les tests utilisent des noms publics ou internes au paquet.** Quand un test
  a besoin d'un helper privé, testez-le par la fonction publique, ou rendez le
  helper interne au paquet (`sandbox.run_child`, `ranges.python_ranges`).
- **Graphie :** fonctions, méthodes, variables et modules en `snake_case` ;
  classes et alias de type en `CapWords` ; constantes de module en
  `MAJUSCULES` ; pas de noms à double soulignement (`__nom`), donc pas de
  name-mangling.
- **Fichiers :** `snake_case.py`. Les tests unitaires d'un module sont dans
  `tests/test_<module>.py` ; les tests d'un comportement qui traverse plusieurs
  modules portent son nom (`test_properties.py`, `test_hardening.py`). Les
  helpers de test ne sont jamais nommés `test_*.py` (`helpers.py`,
  `strategies.py`, `fuzz_oracles.py`, `contracts_id.py`) : pytest ne les
  collecte pas.

`tests/test_naming.py` vérifie tout cela à chaque exécution : `__all__` dans
chaque module, seulement des noms publics existants dedans, chaque module public
dans la référence de l'API, et aucun nom privé utilisé depuis un autre module.
Les règles pep8-naming (`N`) et d'accès privé (`SLF`) de ruff vérifient la
graphie et l'accès aux attributs.

---

## Règles : style de code

1. **Pas de commentaires qui expliquent ce que fait le code.**
   Les fonctions et variables bien nommées le font déjà.
   Ajoutez un commentaire seulement quand le *pourquoi* n'est pas évident — une contrainte cachée, un contournement pour un bug connu, ou un invariant subtil.

2. **Pas d'abstractions inutiles.**
   Ne créez pas de fonction helper pour quelque chose utilisé une seule fois.
   Trois lignes similaires, c'est bien ; une abstraction prématurée, non.

3. **Pas de gestion d'erreurs pour des cas impossibles.**
   Faites confiance au fait que les fonctions internes reçoivent des entrées valides.
   Validez uniquement aux frontières du système : entrée utilisateur (CLI), fichiers externes, APIs externes.

4. **Jamais de chaînes `or` sur des éléments lxml.**
   `elem_a or elem_b` déclenche un `FutureWarning` de lxml.
   Utilisez toujours des gardes `if elem_a is None:` explicites.

5. **Vérifications `None` explicites pour les champs optionnels.**
   Utilisez `if x is not None` et non `if x` quand `x` pourrait être une valeur fausse non nulle.

---

## Règles : types

- Toutes les fonctions publiques doivent avoir des annotations de type complètes.
- Le paquet, les tests, `scripts/`, `fuzz/` et `demo/` doivent passer `uv run
  mypy` (strict, fichiers fixés dans `pyproject.toml`) et `uv run mypy
  --platform win32` sans erreur ; `uv run mypy .` vérifie les mêmes fichiers.
- Le code propre à POSIX (le `resource` et les signaux du bac à sable) est
  derrière `if sys.platform != "win32":` ou un `raise` précoce sous Windows,
  ce que mypy comprend ; les tests qui en dépendent portent la marque
  `needs_posix`.
- Dans les tests, `tests.helpers.found()` et `structure_of()` affirment qu'une
  valeur est présente au lieu d'ignorer le type.
- lxml et click sont listés dans `[[tool.mypy.overrides]]` avec
  `ignore_missing_imports = true` ; sdmx1 et numpy ne sont pas suivis (les
  stubs de numpy utilisent la syntaxe de Python 3.12).
- Utilisez `from __future__ import annotations` en haut de chaque module.

---

## Règles : docstrings

Chaque fonction, classe et méthode publique nécessite une **docstring bilingue**.

Format :

```python
def my_function(path: Path) -> list[str]:
    """Courte description en anglais.

    Une ou deux phrases de détail en anglais.
    Langage simple, niveau de lecture de 10e année.

    Args:
        path: Ce que cet argument représente.

    Returns:
        Ce que cette fonction retourne.

    Raises:
        Ddi2SdmxError: Quand cette erreur est levée.

    ---

    Courte description en français.

    Une ou deux phrases de détail en français.
    Langage simple, niveau de lecture de 10e année.
    """
```

Le séparateur `---` entre l'anglais et le français est obligatoire.
Les deux sections doivent être au niveau de lecture de 10e année — phrases courtes, pas de jargon inexpliqué.

Les helpers privés (préfixe underscore) ont besoin au minimum d'une docstring d'une ligne en anglais.

---

## Règles : tests

Les tests se trouvent dans `tests/`. Les tests unitaires d'un module sont dans `tests/test_<module>.py` :

| Module source | Tests unitaires |
| --- | --- |
| `__init__.py` (`convert`) | `test_convert.py`, `test_waves.py`, `test_language.py` |
| `cli.py` | `test_cli.py`, `test_inspect.py` |
| `config.py` | `test_config.py` |
| `inspection.py` | `test_inspect.py` |
| `frontends/`, `parser/document.py` | `test_parser.py`, `test_ddi_versions.py`, `test_codebook.py` |
| `parser/detect.py` | `test_detect.py` |
| `parser/fragments.py`, `physical.py`, `question.py`, `variable.py` | `test_parser.py` |
| `parser/text.py` | `test_language.py` |
| `input_validation.py` | `test_input_validation.py` |
| `limits.py`, `sandbox.py` | `test_limits.py` |
| `passes.py` | `test_passes.py` |
| `keys.py` | `test_keys.py` |
| `transform/sdmx_builder.py` | `test_sdmx_builder.py` |
| `transform/cube.py`, lecture et choix des nCubes | `test_ncube.py` |
| `transform/id_utils.py` | `test_id_utils.py`, `test_contracts.py` |
| `transform/validate.py` | `test_schema_valid.py`, `test_errors.py` |
| `backends/` (formats) | `test_formats.py` |
| `backends/generated.py`, `canonical.py` | `test_writers.py` |
| `backends/roundtrip.py` | `test_roundtrip.py` |
| `reproducible.py` | `test_reproducible.py` |
| `rules.py` | `test_rules.py` |
| `proofs.py` | `test_proofs.py` |
| `mapping.py` | `test_mapping.py` |
| `reuse.py` | `test_reuse.py` |
| `metadata.py` | `test_metadata.py` |
| `ai.py` | `test_ai.py` |
| `registry/` | `test_registry.py` (simulé), `test_live_fmr.py` (réel, sur demande) |
| `provenance/prov_builder.py` | `test_prov_builder.py`, `test_provenance_elements.py` |
| `provenance/ranges.py` | `test_ranges.py` |
| `lineage.py`, `provenance/sparql.py`, `signing.py` | `test_lineage.py` |
| `store.py`, `coedit.py` | `test_store.py` |
| `batch.py` | `test_batch.py` |
| `_json.py` | `test_json.py` |
| `search/index.py` | `test_search.py` |
| `search/engine.py` | `test_search_engine.py` |

Les tests d'un comportement qui traverse plusieurs modules :

| Fichier de test | Ce qu'il vérifie |
| --- | --- |
| `test_properties.py` | Règles vraies pour toute enquête (Hypothesis) |
| `test_core.py` | Le lecteur Rust et lxml donnent le même document |
| `test_hardening.py` | Une entrée hostile échoue sans danger |
| `test_errors.py` | Un test par ligne du tableau des erreurs |
| `test_fuzz.py` | Rejoue le corpus de fuzzing ; dommages qui suivent la structure |
| `test_features.py` | Les scénarios Gherkin de `tests/features/` |
| `test_naming.py` | Les règles de nommage ci-dessus |
| `test_docs_site.py` | Les deux sites de documentation restent alignés |
| `test_docs_pages.py`, `test_docs_curriculum.py` | Chaque bloc de code de la documentation tourne et montre sa sortie réelle |
| `test_docstring_examples.py` | Les exemples des docstrings tournent |

Les fixtures de test (chemins vers les fichiers DDI-L d'exemple) sont définies dans `tests/conftest.py`.

Les tests qui nécessitent `sdmx1` doivent être protégés :

<!-- docs-test: needs sdmx -->

```python
import pytest

sdmx = pytest.importorskip("sdmx")
```

**Tests de propriétés.** `tests/test_properties.py` vérifie des règles qui
doivent tenir pour *toute* enquête, sur des enquêtes aléatoires tirées par
Hypothesis (`tests/strategies.py` : noms étranges, accents, autres écritures,
valeurs de code en double, traductions manquantes) : la sortie est du SDMX
valide, deux exécutions donnent les mêmes octets, l'ordre des Fragments ne
compte pas, l'analyse redonne ce qui a été écrit, et le texte français n'est
jamais inventé. Un passage rapide (40 exemples chacun) fait partie de chaque
exécution ; pour un passage approfondi :

<!-- docs-test: skip a developer command, run from a clone -->

```bash
uv run pytest tests/test_properties.py --hypothesis-profile=ci   # 400 chacun
```

Quand Hypothesis trouve un échec, il affiche le plus petit exemple ; ajoutez-le
comme test ordinaire à côté de la correction.

**Avec un vrai FMR.** `tests/test_registry.py` sert les réponses du registre
depuis une simulation. `tests/test_live_fmr.py` publie deux vagues dans un vrai
Fusion Metadata Registry, sous un nouvel organisme à chaque exécution ; il est
ignoré tant que vous ne lui indiquez pas un registre où vous pouvez écrire :

<!-- docs-test: skip needs Docker and a Fusion Metadata Registry you may write to -->

```bash
docker run -d --name fmr -p 127.0.0.1:8080:8080 sdmxio/fmr   # puis terminez sa configuration web
DDI2SDMX_LIVE_FMR=http://127.0.0.1:8080 DDI2SDMX_REGISTRY_USER=root \
DDI2SDMX_REGISTRY_PASSWORD=... uv run pytest tests/test_live_fmr.py --no-cov
```

Liez le conteneur à `127.0.0.1` comme ci-dessus, pas à toutes les interfaces.

`test_publish_reference_metadata`, dans le même fichier, publie l'étude de
`tests/data/study33_instance.xml` avec `--metadata`, ce qui vérifie le point
d'accès des métadonnées de FMR. **Avec une vraie suite .Stat**,
`tests/test_live_dotstat.py` fait de même par ses services NSI et Transfer,
avec un nouvel ID de DSD à chaque exécution :

<!-- docs-test: skip needs a .Stat Suite you may write to -->

```bash
DDI2SDMX_LIVE_DOTSTAT_NSI=https://nsi-design.example.org/rest \
DDI2SDMX_LIVE_DOTSTAT_TRANSFER=https://transfer.example.org \
DDI2SDMX_LIVE_DOTSTAT_DATASPACE=design DDI2SDMX_LIVE_DOTSTAT_AGENCY=MY_AGENCY \
DDI2SDMX_REGISTRY_TOKEN=... uv run pytest tests/test_live_dotstat.py --no-cov
```

---

## Règles : dépendances optionnelles

`sdmx1` est une dépendance **optionnelle**.
Elle ne doit jamais être importée au chargement du module.
Le seul pattern d'import autorisé est :

```python
def _check_with_sdmx1(xml_bytes: bytes) -> None:
    try:
        import sdmx
    except ImportError:
        return  # sdmx1 est une vérification de plus ; le schéma a été vérifié
    ...
```

La validation elle-même n'a besoin que de `lxml` : elle utilise les fichiers XSD
fournis dans `ddi2sdmx/schemas/sdmx_ml30`.

`rdflib` est une dépendance principale (pas optionnelle). Elle est importée normalement.

---

## Règles : XML et espaces de noms

- Tous les URI d'espaces de noms DDI-L se trouvent dans `constants.py` dans `NS_MAP`.
- Ne jamais coder en dur un URI d'espace de noms en dehors de `constants.py`.
- Toujours utiliser le dict `ns` retourné par `build_ns(version)` lors de l'analyse.
- Tous les URI d'espaces de noms SDMX se trouvent également dans `constants.py`.

---

## Ajouter une norme d'entrée

1. Écrivez un lecteur `read_x(path, version, lang) -> DdiDocument` dans
   `frontends/x.py`. Utilisez `parser.fragments.iter_objects` (ou
   `safe_iterparse`) pour lire le fichier en flux et de façon sûre.
2. Apprenez à `parser/detect.py:detect_format()` à reconnaître l'espace de
   noms de la norme et à retourner `("x", version)`.
3. Ajoutez `"x": Frontend("X", read_x)` à `FRONTENDS` dans
   `frontends/__init__.py`.
4. Ajoutez un petit fichier de test valide selon le schéma officiel de la norme,
   et des tests comme `tests/test_codebook.py`. Tout ce qui suit la lecture est
   commun.

## Ajouter un format de sortie

1. Écrivez `render(message: StructureMessage) -> bytes` dans `backends/x.py`.
   Il ne fait que mettre en forme `message` : tous les IDs, URN et noms sont
   déjà fixés.
2. Fournissez le schéma officiel du format dans `schemas/` (sans modification,
   source notée dans `schemas/README.md`) et ajoutez une vérification
   `errors(data) -> list[str]` qui l'applique avec
   `transform.validate.artefact_errors()`.
3. Enregistrez les deux dans `BACKENDS` (`backends/__init__.py`), et ajoutez le
   nom aux choix de `--format` dans `cli.py` et à `ConvertConfig.format`.
4. Ajoutez le format à `FORMATS` dans `tests/test_formats.py` : les tests
   existants vérifient alors la validité et que le contenu est le même que
   dans les autres formats.

Le SDMX-ML 3.0 a deux rédacteurs écrits séparément : `sdmx_ml30.render` (lxml,
à la main) et `generated.render_generated` (des données remises à
`xmlschema`, qui les écrit à partir du XSD officiel). `tests/test_writers.py`
applique `generated.cross_check` à chaque fichier de test et à des enquêtes
générées : toute modification de `sdmx_ml30.py` doit aussi être faite dans
`generated.py`. Les URN ne sont construites que par `Ref.urn(kind)` et lues
que par `Ref.from_urn`.

## Ajouter une nouvelle version DDI-L

1. Ajoutez les URI d'espaces de noms de la nouvelle version dans `NS_MAP` dans `constants.py`.
2. Mettez à jour `detect_ddi_version()` dans `parser/detect.py` pour reconnaître le nouvel espace de noms.
3. Ajoutez un test dans `tests/test_detect.py` avec un petit fragment XML synthétique.
4. Exécutez toute la suite de tests pour vérifier les régressions.

---

## Ajouter une nouvelle fonctionnalité d'analyse

1. Écrivez la fonctionnalité dans le module d'analyse approprié (`physical.py`, `variable.py`, etc.).
2. Gardez-la comme helper privé (`_mon_helper`) si elle ne fait pas partie de l'API publique.
3. Exportez-la depuis `__init__.py` seulement si les utilisateurs ont besoin de l'appeler directement.
4. Ajoutez des tests qui couvrent le chemin heureux et le chemin avec élément manquant.
5. Mettez à jour `docs/fr/mapping.md` si la nouvelle fonctionnalité change la correspondance DDI-L vers SDMX.

---

## Portes qualité

<!-- docs-test: skip developer commands, run from a clone -->

```bash
bash scripts/check.sh            # toutes les portes, comme la CI

uv run ruff format src/ tests/   # auto-formatage (modifie les fichiers)
uv build && uv run twine check dist/*   # vérification du build
```

Les versions des outils sont fixées exactement dans `pyproject.toml` (extra
`dev`) : une nouvelle version d'un vérificateur ne peut pas changer un résultat
par surprise. Mettez-les à jour volontairement, dans leur propre commit. Toutes
les portes doivent passer avant de fusionner vers main.

---

## Le site de documentation

Le site est en fait deux sites construits par [Zensical](https://zensical.org) :
l'anglais sur <https://pbisson44.github.io/ddi2sdmx/> à partir de `docs/en/`
(`zensical.toml`), et le français sur <https://pbisson44.github.io/ddi2sdmx/fr/>
à partir de `docs/fr/` (`zensical.fr.toml`). Les deux arbres contiennent les
mêmes pages sous les mêmes noms : le sélecteur de langue de l'en-tête mène à la
même page dans l'autre langue.

<!-- docs-test: skip developer commands, run from a clone (docs extra) -->

```bash
uv sync --extra docs                       # ou --all-extras, comme la porte
uv run zensical serve                      # aperçu anglais, rechargement à chaud
uv run zensical serve -f zensical.fr.toml  # aperçu français
bash scripts/build_docs.sh                 # ce que lance la porte : les deux, en strict
```

- **Une nouvelle page** va dans `docs/en/` et dans `docs/fr/`, sous le même
  chemin, et dans le `nav` des deux configurations. `tests/test_docs_site.py`
  échoue si les deux menus diffèrent, si une page manque à un menu, ou si les
  configurations divergent autrement que par la langue.
- **La référence de l'API** (`reference/api/`) vient des docstrings par
  mkdocstrings. `scripts/griffe_docs.py` garde la moitié anglaise de chaque
  docstring sur le site anglais et la moitié française sur le site français, et
  affiche les rôles Sphinx (`:func:`) comme du code. Un nouveau module public
  reçoit un bloc `::: module` dans les deux langues.
- **La référence de la ligne de commande** (`reference/cli.md`) est générée à
  partir des commandes Click : lancez `uv run python scripts/gen_cli_docs.py`
  après avoir modifié une commande ou une option. La porte échoue tant que les
  pages ne sont pas à jour.
- **Chaque bloc de code tourne.** `tests/test_docs_pages.py` exécute chaque
  page des deux sites, le README et ce guide, dans un dossier neuf où
  `ddi2sdmx demo --with-inputs` a tourné, à une heure fixe. Les blocs `bash`
  et `console` lancent leurs commandes `ddi2sdmx`, les blocs `python`
  tournent dans un même espace de noms, et un bloc qui suit « Sortie
  attendue : » doit correspondre à la sortie réelle (`...` tient lieu de
  n'importe quel texte). Un bloc qui ne peut pas tourner, ou qui montre un
  fichier, le dit par un marqueur sur la ligne au-dessus,
  `<!-- docs-test: MARQUEUR -->` :

  | Marqueur | Sens |
  | --- | --- |
  | `skip RAISON` | Ne tourne pas, pour la raison donnée. Il est quand même vérifié : le Python compile, chaque commande et option `ddi2sdmx` existe, le shell passe `bash -n` |
  | `output` | Montre la sortie du bloc précédent |
  | `excerpt FICHIER` | Tiré de `FICHIER`, écrit plus haut sur la page ou présent dans le dépôt |
  | `exit N` | Chaque commande se termine avec le code `N` |
  | `given NOM SOURCE` | Le dossier de la page contient une copie de `SOURCE` sous le nom `NOM` |
  | `needs MODULE`, `env`, `warns`, `shell`, `registry`, `skip-page` | Voir `tests/docs_harness.py` |

  L'animation du terminal des pages d'accueil doit montrer ce qu'affiche
  `ddi2sdmx demo`. `uv run pytest -m course` exécute toutes les pages, y
  compris le cours. Les exemples des docstrings tournent comme doctests, dans
  le même genre de dossier (`tests/test_docstring_examples.py`).
- **Les notes de version et la politique de sécurité** sont incluses depuis
  `CHANGELOG.md` et `SECURITY.md` grâce aux marqueurs
  `<!-- --8<-- [start:...] -->` qu'ils contiennent ; gardez-les en modifiant
  ces fichiers.
- **Le thème** est dans `docs/overrides/` : logo, couleurs (`assets/site.css`),
  bandeau d'annonce (`main.html`), sélecteur de langue et animation du terminal
  (`assets/site.js`), et les textes français des pages de l'API.
- Les liens entre pages sont des chemins relatifs vers le fichier `.md` : ils
  fonctionnent sur GitHub comme sur le site, et la construction stricte échoue
  sur un lien brisé.
- `.github/workflows/docs.yml` publie les deux sites à chaque push vers main qui
  touche la documentation ou le code. Pages doit être activé une fois :
  Settings → Pages → Source: GitHub Actions.

---

## Tests de mutation

La couverture de lignes montre le code que les tests *exécutent* ; les tests de
mutation montrent s'ils *remarqueraient* un bogue à cet endroit. `mutmut` apporte
des milliers de petites modifications au code (inverser `==` en `!=`, changer une
chaîne, retirer un argument) et lance les tests sur chacune. Une modification
qu'aucun test ne détecte est un **survivant** et signale souvent une assertion
manquante.

<!-- docs-test: skip a developer command; a whole mutation run takes hours -->

```bash
HYPOTHESIS_PROFILE=mutation uv run mutmut run --max-children 4   # tout le paquet
uv run mutmut results                 # liste les survivants
uv run mutmut show ddi2sdmx.passes.x_select_wave__mutmut_3   # ce qu'un survivant a changé
uv run python .github/scripts/mutation_report.py   # score par module
```

Une exécution sur tout le paquet produit environ 12 000 mutants et demande
quelque six heures de tests (environ 90 minutes sur quatre cœurs).
`HYPOTHESIS_PROFILE=mutation` lance chaque test de propriété avec 8 exemples au
lieu de 40, puisque mutmut répète les tests des milliers de fois. mutmut
travaille dans un dossier `mutants/`, ignoré par git, et y garde ses
résultats : un second `mutmut run` ne relance que les mutants dont la fonction
a changé. Il ne remarque pas les nouveaux tests : après en avoir ajouté,
relancez les survivants par leur nom (`mutmut run` accepte des noms et des
motifs `*`) :

<!-- docs-test: skip developer commands, run from a clone after a mutation run -->

```bash
uv run mutmut run "ddi2sdmx.limits.*"          # un module
uv run mutmut run $(uv run mutmut results | grep survived | cut -d: -f1)
```

Lancez-le avant une version et après une modification du code d'analyse, des IDs
ou des langues. Il ne fait pas partie de chaque exécution de l'intégration
continue parce qu'il est lent. Sur GitHub, il tourne chaque lundi et à la main
depuis **Actions → Mutation testing → Run workflow**, en quatre tranches côte à
côte (`.github/scripts/mutation_shards.py` les énumère) ; une dernière tâche
réunit les tranches et applique le seuil.

En lisant les survivants :

- **Ajoutez un test** quand le mutant change un comportement visible : un ID, un
  libellé, une étiquette de langue, un rôle, un résultat de validation, un
  message.
- **Laissez-le** quand le mutant est *équivalent* : il ne change rien
  d'observable, comme `upper=None` au lieu de `upper=False`, un message de
  journal ou une docstring. N'écrivez pas de tests juste pour les éliminer.

**Le seuil.** `uv run python .github/scripts/mutation_report.py --min SCORE`
échoue sous SCORE pour cent ; le seuil du flux de travail est
`MUTATION_MIN_SCORE` dans `.github/workflows/mutation.yml`, le score enregistré
arrondi vers le bas. Il ne fait que monter. Le paquet entier obtenait 86,7 %
le 2026-11-22 (10 343 mutants détectés sur 11 933) ; la page
[Assurance qualité](quality.md#tests-de-mutation) donne le score par module.

**Deux limites à connaître.**

- Les tests marqués `rocksdb` (ils ouvrent un magasin Oxigraph sur disque) sont
  exclus des exécutions de mutation : mutmut crée chaque processus enfant par
  `fork` depuis un processus où RocksDB a déjà lancé ses fils d'arrière-plan,
  et l'enfant attendrait sans fin. `tests/conftest.py` les exclut dès que
  `MUTANT_UNDER_TEST` est défini ; la suite normale les exécute toujours.
- Le code qui ne s'exécute qu'à l'import (les décorateurs d'options de la CLI)
  et dans le processus enfant du bac à sable ne peut pas être tué ou n'est pas
  atteint (« no tests »).

## Fuzzing et contrats

Trois autres outils cherchent les entrées auxquelles les tests n'ont pas pensé.
Ils partagent un **oracle**, `tests/fuzz_oracles.py::check` : `convert` réussit
ou lève `Ddi2SdmxError`, rien d'autre ; le résultat est le même avec ou sans le
lecteur Rust ; les deux calculs de plages d'octets concordent ; la forme
canonique est stable.

**Fuzzing guidé par la couverture** avec atheris (Linux, Python 3.12+) :

<!-- docs-test: skip fuzzes for ten minutes; needs atheris (Linux, Python 3.12+) -->

```bash
uv run python fuzz/fuzz_ddi.py -max_total_time=600 fuzz/corpus
```

Copiez toute entrée qui échoue dans `tests/data/fuzz/` : la suite rejoue ce
dossier à chaque exécution. Ses 40 premières minutes ont trouvé cinq bogues,
tous corrigés, dont un nom d'espace de noms que le lecteur Rust acceptait et que
libxml2 refuse.

**Dommages structurels.** `tests/test_fuzz.py` supprime, copie, échange et
déplace des éléments et change leur texte : les fichiers restent bien formés.
Le générateur d'enquêtes est lui-même vérifié contre le schéma DDI-L 3.3.

**Contrats.** `tests/contracts_id.py` énonce les promesses des fonctions d'ID
en lignes `post:` (PEP 316). Hypothesis les vérifie à chaque exécution ;
CrossHair cherche un contre-exemple symboliquement :

<!-- docs-test: skip a developer command, run from a clone -->

```bash
uv run crosshair check --analysis_kind=PEP316 tests/contracts_id.py
```

## Preuves et allers-retours

**Preuves** (`proofs.py`, `ddi2sdmx prove`). Chaque théorème dit qu'un langage
régulier est inclus dans un autre : la forme de ce qu'écrit ddi2sdmx, ou une
vérification de `rules.py`, contre les motifs d'un type XSD lus dans
`schemas/sdmx_ml30`. Z3 tranche pour toutes les chaînes ; les vérifications sont
prouvées dans les deux sens. Un test compare la traduction XSD vers Z3 à `re`.

**Allers-retours** (`backends/roundtrip.py`). `read(render(m)) ==
normal_form(m)` et `render(normal_form(m)) == render(m)` : l'écriture SDMX-ML 3.0
ne perd que ce que le format ne peut contenir.

---

## Performance

Mesuré sur la série LFS d'Irlande de 65,9 Mo (`demo/`, 9 181 variables, 513
listes de codes, 1,48 million de lignes), médiane de trois exécutions,
Python 3.13 :

| | Lecteur Python (lxml) | Lecteur Rust |
| --- | --- | --- |
| Lire le fichier | 1,67 s | 0,69 s |
| `convert()` complet | 1,93 s | 0,84 s |
| Mémoire maximale | 75 Mo | 140 Mo |

Après la lecture : choisir la vague et ajouter les textes prend 3 ms,
planifier 33 ms, fixer les IDs et noms 23 ms, écrire le SDMX-ML 3.0 40 ms, et
valider (XSD et règles) 650 ms sur demande.

Le lecteur Python lit le fichier en flux et libère chaque objet une fois lu ;
libxml2 filtre les événements par balise, et Python ne voit que les quelque
14 000 objets utiles au lieu de 2,3 millions d'événements. Le lecteur Rust garde
le fichier en mémoire (au-delà de 1 Go, c'est le lecteur Python qui lit) et
passe environ 0,4 s en Rust, dont 0,17 s pour le découpage de quick-xml
lui-même ; le reste sert à transformer sa réponse JSON en modèle.

## Le lecteur Rust

`rust/ddi2sdmx-core/` est un second lecteur DDI-L, publié sous le nom
`ddi2sdmx-core` et installé par l'extra `fast`. `frontends/ddi_lifecycle.py`
l'utilise s'il est installé (`DDI2SDMX_CORE=auto` ; `off` impose le lecteur
Python, `on` échoue sans le lecteur Rust).

**Toujours la même réponse.** C'est un portage de `parser/document.py` et des
fonctions qu'il appelle, fonction par fonction, jusqu'aux particularités de
lxml :

- `.text` est le texte avant le premier nœud enfant, commentaires compris ;
- `sourceline` est la ligne où se termine la balise ouvrante et, au-delà de la
  ligne 65 535, suit `xmlGetLineNo` de libxml2 (premier enfant, sinon un voisin,
  sur cinq niveaux), car libxml2 garde les lignes des éléments sur 16 bits ;
- un objet hérite de l'organisme déclaré jusque-là par les éléments qui
  l'englobent.

Tout ce qu'il ne peut pas lire avec certitude comme libxml2 (un DOCTYPE, un
encodage autre qu'UTF-8, XML 1.1, une entité inconnue, un balisage mal formé, un
nom d'espace de noms qui n'est pas clairement une URI) est rendu, et lxml lit le
fichier : même les messages d'erreur sont identiques.

**Comment c'est vérifié** (`tests/test_core.py`) :

- les deux lecteurs, sur chaque fichier de test et sur la série de 1,48 million
  de lignes, en trois langues, doivent donner des documents égaux, numéros de
  ligne compris ;
- de même sur des enquêtes aléatoires de `tests/strategies.py` ;
- des fichiers de test abîmés au hasard (balisage inséré, références, CDATA,
  caractères de contrôle, texte coupé) : chaque fois que le lecteur Rust rend un
  document, lxml doit lire le fichier aussi et donner le même. 21 000 fichiers
  abîmés ont révélé cinq écarts pendant le développement, tous maintenant
  rendus à lxml ; le test en ajoute 300 à chaque exécution ;
- `cargo test` couvre l'analyseur sur de petits documents, dont chaque raison
  de rendre un fichier.

**Y travailler.** `uv sync` le construit depuis ce dépôt (`[tool.uv.sources]`
dans `pyproject.toml`) ; après une modification du code Rust, lancez
`uv sync --reinstall-package ddi2sdmx-core`. `scripts/check.sh` lance
`cargo fmt --check`, `cargo clippy -D warnings` et `cargo test`. Pour mesurer le
côté Rust seul :

<!-- docs-test: skip needs Rust and cargo, from a clone -->

```bash
cd rust/ddi2sdmx-core
cargo run --release --example bench -- ../../demo/Ireland_LFS_Series.xml
cargo run --release --example floor -- ../../demo/Ireland_LFS_Series.xml  # quick-xml seul
```

**Python sans GIL.** Le module déclare `gil_used = false` (`parse_lifecycle`
ne partage aucun état et libère le GIL). abi3 ne couvre pas les interpréteurs
sans GIL : le flux de publication construit donc aussi une roue pour `python3.14t`
et une pour `python3.15t`, et les tâches de CI *Free-threaded Python (3.14t)* et *(3.15t)* en construisent
une et y exécutent les tests du lecteur, des lots, des plages d'octets, du JSON,
des rédacteurs et des allers-retours. Le même ensemble a passé sur 3.15.2t
(2026-12-04), avec le même comportement du GIL. Vérifié sur 3.14.6t (2026-11-18) : le module Rust seul garde
le GIL désactivé ; lxml 6.1.3 le réactive à son chargement, donc `convert_many`
utilise des processus (0,42 s) ; avec `-X gil=0`, des fils (0,12 s). orjson n'a
pas de version sans GIL : il est dans l'extra `fast`, et `ddi2sdmx._json` se
rabat sur le module `json` standard, avec les mêmes octets.

**Publier.** `ddi2sdmx-core` a sa propre version, la même dans `Cargo.toml` et
dans son `pyproject.toml`, et il est publié avant `ddi2sdmx`, dont l'extra
`fast` le fixe : voyez [Publier une version](#publier-une-version).

## Publier une version

Les publications sont automatiques. `.github/workflows/release.yml` s'exécute à
chaque poussée sur `main` et publie chaque paquet dont la version n'a pas
encore d'étiquette :

1. **ddi2sdmx-core**, quand `rust/ddi2sdmx-core/Cargo.toml` donne une version
   sans étiquette `core-vX.Y.Z` : ses roues (abi3 pour Linux, macOS et
   Windows, et une pour chaque Python sans GIL) et sa sdist, puis l'étiquette.
2. **ddi2sdmx**, quand `src/ddi2sdmx/_version.py` donne une version sans
   étiquette `vX.Y.Z` : sa roue et sa sdist, puis l'étiquette et une
   publication GitHub (GitHub Release) dont les notes sont la section du
   CHANGELOG de cette version.

Le lecteur Rust passe en premier, car l'extra `fast` fixe sa version. La porte
complète s'exécute avant toute construction, et la publication s'arrête à la
première étape qui échoue ; la relancer ne publie que ce qui manque.

Pour publier, relevez la version, ajoutez sa section du CHANGELOG avec la date,
en anglais et en français, et fusionnez dans `main`. Avant toute construction,
`scripts/release.py` refuse une version sans section dans le CHANGELOG, ou un
extra `fast` qui fixe une version de `ddi2sdmx-core` ni publiée ni comprise
dans la publication. `tests/test_release_script.py` vérifie que la version
courante a sa section : une version relevée sans notes échoue en CI avant
d'atteindre `main`.

À la main, pousser une étiquette `vX.Y.Z` ou `core-vX.Y.Z` publie ce paquet
seul, si l'étiquette correspond à sa version. **Actions → Release → Run
workflow** publie les deux sur TestPyPI, à blanc.

Mise en place, une seule fois :

- Sur PyPI et sur TestPyPI, pour `ddi2sdmx` et pour `ddi2sdmx-core`, un
  éditeur de confiance (trusted publisher) qui nomme `pbisson44/ddi2sdmx`, le
  flux `release.yml` et l'environnement `pypi` (`testpypi` sur TestPyPI).
  Aucun jeton n'est conservé. Nommez toujours l'environnement : un éditeur
  valable pour tout environnement permet à n'importe quelle tâche de
  `release.yml` de publier, sans attendre votre approbation.
- Avant sa première version, un paquet n'a pas encore de projet : son
  éditeur est donc un éditeur *en attente* (pending publisher), ajouté sous
  **Your account → Publishing**. Deux éditeurs en attente qui nomment le
  même dépôt, le même flux et le même environnement ne fonctionnent pas
  ensemble : une tâche peut recevoir celui de l'autre paquet. Ajoutez-les
  donc un à la fois : celui de `ddi2sdmx-core`, puis approuvez « Publish
  ddi2sdmx-core », qui crée son projet ; ensuite celui de `ddi2sdmx`, avant
  d'approuver « Publish ddi2sdmx ». Après la première version, l'éditeur de
  chaque projet se trouve sous ses propres **Settings → Publishing**, et il
  n'y a plus rien à mettre en place.
- Si une tâche de publication échoue avec « Non-user identities cannot
  create new projects », son jeton venait de l'éditeur en attente de l'autre
  paquet, qui a créé ce projet-là, vide. Ajoutez l'éditeur en attente qui
  manque, puis **Re-run failed jobs**. Sur TestPyPI, si ses tâches ne
  demandent aucune approbation, c'est ainsi que se passe la première
  publication à blanc.
- Dans GitHub, les environnements `pypi` et `testpypi` (**Settings →
  Environments**). Pour approuver chaque publication avant son départ,
  inscrivez-vous comme relecteur obligatoire (required reviewer) de `pypi`.

## Des versions vérifiables

- **Constructions reproductibles.** Les dates des archives viennent de
  `SOURCE_DATE_EPOCH` (le dernier commit) et la construction Rust retire les
  chemins de la machine. `bash scripts/reproducible_build.sh` construit deux
  fois et compare les fichiers octet pour octet (`--core` : aussi la roue Rust) ;
  le flux de publication l'exécute avant de publier.
- **SBOM.** Le flux de publication liste chaque dépendance installée de la roue
  dans un fichier CycloneDX (artefact `sbom`). Chaque roue Rust porte le SBOM
  des crates de maturin dans `.dist-info/sboms/`.
- **Provenance.** `actions/attest-build-provenance` signe une déclaration de
  provenance SLSA pour chaque fichier construit, et `actions/attest-sbom` lie le
  SBOM à la roue. Vérifiez un téléchargement avec `gh attestation verify
  FICHIER --repo pbisson44/ddi2sdmx`.

## La CI sur votre propre machine

Chaque tâche de CI s'exécute sur `ubuntu-latest`, sauf si la variable de dépôt
`CI_RUNNER` nomme une autre étiquette, comme `self-hosted` :

1. Sur une machine Linux que vous contrôlez, ajoutez un exécuteur :
   **Settings → Actions → Runners → New self-hosted runner**, puis suivez les
   commandes affichées. Installez `git`, `curl`, un compilateur C et Rust.
2. Définissez la variable **`CI_RUNNER` = `self-hosted`**. Supprimez-la pour
   revenir aux machines de GitHub.

N'utilisez un exécuteur auto-hébergé que sur un dépôt privé, ou avec
approbation obligatoire des demandes de tirage venant de forks : il exécute le
code qu'elles apportent. Les flux de publication utilisent toujours les machines
de GitHub.

## Versionnement

Le numéro de version se trouve dans `src/ddi2sdmx/_version.py` :

```python
__version__ = "0.0.1"
```

Changez-le ici seulement. `pyproject.toml` le lit dynamiquement via hatchling.

Utilisez le [versionnement sémantique](https://semver.org) :

- Patch (`0.0.x`) : corrections de bugs sans changements d'API.
- Mineure (`0.x.0`) : nouvelles fonctionnalités, rétrocompatibles.
- Majeure (`x.0.0`) : changements d'API non rétrocompatibles.

Mettez à jour `CHANGELOG.md` avec une nouvelle entrée bilingue à chaque changement de version.
Fusionner ce changement dans `main` publie la version
([Publier une version](#publier-une-version)).
