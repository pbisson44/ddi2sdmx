# Fichier de configuration

Chaque clé qu'un fichier de configuration TOML peut contenir. `ddi2sdmx inspect
FICHIER --write-config NOM.toml` écrit un fichier de départ ; le guide
[Fichiers de configuration](../guide/config.md) montre comment l'utiliser.

<!-- docs-test: given my_survey.xml tests/data/household_survey.xml -->

```toml title="my_survey.toml"
#:schema https://raw.githubusercontent.com/pbisson44/ddi2sdmx/main/src/ddi2sdmx/schemas/config.schema.json
physical = "my_survey.xml"     # chemins relatifs à ce fichier
agency = "CA_STATCAN"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
time_dimension = true
dataflow = true
validate = true
output_sdmx = "my_survey_DSD.xml"
```

Lancez-le avec :

```bash
ddi2sdmx convert --config my_survey.toml
```

## Clés

| Clé | Type | Comme |
| --- | --- | --- |
| `physical` | chemin | `--physical` |
| `questionnaire` | chemin | `--questionnaire` |
| `agency` | texte | `--agency` |
| `dsd_id` | texte | `--dsd-id` |
| `lang` | texte ou liste | `--lang` |
| `dimensions` | liste | `--dimension` (une liste vide veut dire automatique) |
| `time_dimension` | vrai/faux | `--time-dimension` |
| `physical_instance` | texte | `--physical-instance` |
| `ncube` | texte | `--ncube` |
| `dataflow` | vrai/faux | `--dataflow` |
| `dataflow_id` | texte | `--dataflow-id` |
| `artefact_version` | texte | `--artefact-version` |
| `study_urn` | texte | `--study-urn` |
| `output_sdmx` | chemin | `--output-sdmx` |
| `output_prov` | chemin | `--output-prov` |
| `output_msd` | chemin | `--output-msd` |
| `output_metadata` | chemin | `--output-metadata` |
| `validate` | vrai/faux | `--validate` |
| `prepared` | date-heure TOML, ex. `2026-10-27T12:00:00Z` | `--prepared` |
| `format` | `"sdmx-ml-3.0"`, `"sdmx-ml-2.1"` ou `"sdmx-json-2.0"` | `--format` |
| `sandbox` | vrai/faux | `--sandbox` |
| `validate_input` | vrai/faux | `--validate-input` |
| `key_from` | chemin | `--key-from` |
| `cache_dir` | chemin | `--cache-dir` |
| `canonical` | vrai/faux | `--canonical` |
| `mapping` | chemin | `--mapping` |
| `reuse_codelists` | table, ex. `{ CL_FREQUENCY = "SDMX:CL_FREQ(1.0)" }` | `--reuse` |
| `reuse_concepts` | table, ex. `{ FREQ = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ" }` | `--reuse-concept` |
| `reuse_from` | liste de chemins | `--reuse-from` |
| `max_input_mb` | entier (défaut 2048) | `--max-input-mb` |
| `max_objects` | entier (défaut 10 000 000) | `--max-objects` |
| `sandbox_memory_mb` | entier (défaut 4096) | `--sandbox-memory-mb` |
| `sandbox_cpu_seconds` | entier (défaut 600) | `--sandbox-cpu-seconds` |

Les chemins sont relatifs au fichier de configuration. Les clés inconnues et les
mauvais types sont des erreurs. Une option donnée en ligne de commande l'emporte
sur la configuration.

## Schéma

Le paquet fournit `ddi2sdmx/schemas/config.schema.json`, un schéma JSON pour ce
fichier. Les éditeurs qui comprennent la ligne `#:schema` (VS Code avec *Even
Better TOML*, ou tout outil fondé sur Taplo) signalent les clés inconnues et les
mauvais types pendant la saisie.
