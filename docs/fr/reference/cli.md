# Ligne de commande

Chaque commande et option de `ddi2sdmx`. `ddi2sdmx COMMANDE --help` affiche le même texte dans le terminal. Ici, les descriptions des options sont en anglais ; `--help` les affiche en français quand la langue du système est le français.

ddi2sdmx — Convertit les métadonnées DDI-L en SDMX.

Exécutez 'ddi2sdmx demo' pour tester le paquet avec un exemple
intégré. Exécutez 'ddi2sdmx convert --help' pour toutes les
options de conversion.

**Commandes:** [`apply`](#ddi2sdmx-apply), [`batch`](#ddi2sdmx-batch), [`convert`](#ddi2sdmx-convert), [`demo`](#ddi2sdmx-demo), [`inspect`](#ddi2sdmx-inspect), [`mapping`](#ddi2sdmx-mapping), [`plan`](#ddi2sdmx-plan), [`prov`](#ddi2sdmx-prov), [`prove`](#ddi2sdmx-prove), [`search`](#ddi2sdmx-search), [`sign`](#ddi2sdmx-sign), [`store`](#ddi2sdmx-store), [`suggest`](#ddi2sdmx-suggest), [`verify-signature`](#ddi2sdmx-verify-signature)

## `ddi2sdmx apply`

Publie une conversion dans un registre avec la version proposée.
Identifiants : variables d'environnement DDI2SDMX_REGISTRY_*.

```text
ddi2sdmx apply [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--config` | text |  | TOML config of the conversion (see 'convert --config'). |
| `--registry` | text |  | SDMX REST base URL of the registry, e.g. `https://host/ws/public/sdmxapi/rest` (FMR) or `https://host/rest` (.Stat Suite). |
| `--registry-type` | `fmr` \| `dotstat` |  | fmr: Fusion Metadata Registry; dotstat: .Stat Suite. |
| `--submit-url` | text |  | Where to send structures, if not the registry's usual address. |
| `--action` | `auto` \| `Append` \| `Merge` \| `Replace` | `auto` | FMR import action. auto: Append for a new structure, Replace for a new version (earlier versions are kept). Content already published at the same version is never overwritten. |
| `--create-agency` | indicateur |  | FMR: add a missing agency to the registry's agency scheme. |
| `--yes` | indicateur |  | Really send. Without it, apply only shows what it would send. |
| `--metadata` | indicateur |  | Also publish the study documentation as reference metadata: the metadata structure DDI_C_MSD, then the report. |
| `--metadata-url` | text |  | FMR, with --metadata: where to send the report, if not `https://host/ws/secure/sdmx/v2/metadata.` |
| `--transfer-url` | text |  | .Stat Suite, with --metadata: base URL of the Transfer service, without its API version. |
| `--dataspace` | text |  | .Stat Suite, with --metadata: the Transfer service's name for the data space of this NSI, e.g. design. |
| `--wait` | float range | `0.0` | .Stat Suite, with --metadata: follow the report's import for up to this long. 0 (default): stop once it is registered. |

## `ddi2sdmx batch`

Lance plusieurs conversions à la fois, une par fichier de configuration.

```text
ddi2sdmx batch [OPTIONS] CONFIGS...
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--workers` | integer range |  | How many conversions run at once; by default, one per CPU. |
| `--cache-dir` | directory |  | Reuse documents already read (see convert --cache-dir). |
| `--executor` | `auto` \| `thread` \| `process` | `auto` | auto: threads on a free-threaded Python, processes otherwise. |

## `ddi2sdmx convert`

Convertit un fichier DDI-L en définition de structure de données SDMX.

Indiquez le fichier avec --physical, ou mettez tous les paramètres
dans un fichier TOML et passez --config. Les statistiques sont
affichées sur stderr pour ne pas polluer la sortie SDMX canalisée.

```text
ddi2sdmx convert [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--config` | text |  | Read settings from a TOML config file (see 'ddi2sdmx inspect --write-config'). Flags given on the command line win. |
| `--physical` | text |  | Path to the DDI-L XML file. Required unless --config sets it. |
| `--questionnaire` | text |  | Optional DDI-L questionnaire file with question text. |
| `--agency` | text | `AGENCY` | Short code for the organisation that owns the data. Example: IE_CSO. Defaults to the agency the DDI file names, else AGENCY. |
| `--dsd-id` | text |  | ID for the output DSD. Defaults to the chosen wave's first title in the file, whatever --lang is, else the input file name in capitals, without its extension. |
| `--output-sdmx` | text |  | Write SDMX XML to this file. If omitted, write to stdout. |
| `--output-prov` | text |  | Write PROV-O provenance here: Turtle, or JSON-LD for a .jsonld or .json name. If omitted, skip provenance. |
| `--output-msd` | text |  | Write the metadata structure of the study documentation here (SDMX-ML 3.0), from DDI-Codebook or a DDI-L study. |
| `--output-metadata` | text |  | Write the study documentation here as an SDMX metadata report (SDMX-ML 3.0), from DDI-Codebook or a DDI-L study. |
| `--lang` | text … | `('en',)` | Language for labels, e.g. en or fr. Repeat for a bilingual DSD (--lang en --lang fr); the first is the primary language. |
| `--study-urn` | text |  | Optional persistent identifier for the source study. |
| `--validate` | indicateur |  | Check the output against the official SDMX-ML 3.0 schema and SDMX ID and reference rules (and with sdmx1, if installed). |
| `--dimension` | text … |  | DDI-L variable to use as a dimension. Repeat for several. Default: every coded variable. |
| `--time-dimension` | indicateur |  | Add a TIME_PERIOD time dimension. |
| `--physical-instance` | text |  | Build the DSD for one wave of a series file, by ID or label. List them with 'ddi2sdmx inspect'. |
| `--ncube` | text |  | Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, name or label: its dimensions in rank order, OBS_VALUE named after its measure, and the measure's unit, method and scale as attributes. List them with 'ddi2sdmx inspect'. |
| `--dataflow` | indicateur |  | Also write a Dataflow pointing at the DSD. |
| `--dataflow-id` | text |  | ID of the Dataflow. Default: DF_ followed by the DSD ID. |
| `--artefact-version` | text | `1.0.0` | Version of every SDMX artefact written. |
| `--prepared` | text |  | Time to write in the header, e.g. 2026-10-27T12:00:00Z. Default: SOURCE_DATE_EPOCH if set, else now. The same input and time give identical output. |
| `--format` | `sdmx-ml-3.0` \| `sdmx-ml-2.1` \| `sdmx-json-2.0` | `sdmx-ml-3.0` | Output format. --validate checks against its official schema. |
| `--sandbox` | indicateur |  | Parse the input in a separate process capped in memory and CPU time. Use for files from untrusted sources (Linux, macOS). |
| `--reuse` | text … |  | Refer to an existing codelist instead of writing a local one, e.g. CL_FREQ=SDMX:CL_FREQ(1.0). Repeat for several; see 'ddi2sdmx suggest'. |
| `--reuse-concept` | text … |  | Refer to an existing concept, e.g. FREQ=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ. |
| `--reuse-from` | file … |  | SDMX-ML file with more codelists and concepts to reuse (the SDMX COG set is built in). |
| `--cache-dir` | directory |  | Keep documents read here and reuse them while the input is unchanged. |
| `--mapping` | file |  | Mapping file: rules choosing the dimensions and what to reuse. |
| `--canonical` | indicateur |  | Write the output in canonical form (C14N 2.0, or sorted compact JSON). |
| `--key-from` | file |  | Data file whose smallest key of coded variables becomes the dimensions. Not used, with a warning, when the dimensions are given. |
| `--validate-input` | indicateur |  | Check the input and the questionnaire against the official DDI schema of their version first. |
| `--max-input-mb` | integer range |  | Refuse input files larger than this. Default 2048. |
| `--max-objects` | integer range |  | Stop reading a file past this many DDI objects. Default 10000000. |
| `--sandbox-memory-mb` | integer range |  | Memory cap of the --sandbox parser. Default 4096. |
| `--sandbox-cpu-seconds` | integer range |  | CPU-time cap of the --sandbox parser. Default 600. |

## `ddi2sdmx demo`

Exécute l'exemple du sondage sur la population active fourni.

Écrit LFS_DSD.xml et LFS_provenance.ttl dans le répertoire courant.
Aucun indicateur n'est nécessaire. Cette commande fonctionne
immédiatement après 'pip install ddi2sdmx'.

```text
ddi2sdmx demo [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--with-inputs` | indicateur |  | Also write the example DDI files (LFS.xml, Ireland_LabourSurvey.xml, Survey_series.xml), to convert them yourself. |

## `ddi2sdmx inspect`

Affiche les vagues, les tableaux et les composantes SDMX d'un fichier
DDI, pour choisir --dimension et --physical-instance, ou --ncube,
avant la conversion.

```text
ddi2sdmx inspect [OPTIONS] FILE
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--lang` | text |  | Language for labels. Default: the first found. |
| `--physical-instance` | text |  | Only look at this wave of a series file. |
| `--ncube` | text |  | Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, name or label: its dimensions in rank order, OBS_VALUE named after its measure, and the measure's unit, method and scale as attributes. List them with 'ddi2sdmx inspect'. |
| `--json` | indicateur |  | Print JSON instead of tables. |
| `--write-config` | text |  | Write a starter TOML config listing the waves, aggregate tables and dimension candidates, for 'ddi2sdmx convert --config'. |
| `--sandbox` | indicateur |  | Read the file in a separate process capped in memory and CPU time, as convert --sandbox does (Linux, macOS). |
| `--max-input-mb` | integer range |  | Refuse input files larger than this. Default 2048. |
| `--max-objects` | integer range |  | Stop reading a file past this many DDI objects. Default 10000000. |
| `--sandbox-memory-mb` | integer range |  | Memory cap of the --sandbox parser. Default 4096. |
| `--sandbox-cpu-seconds` | integer range |  | CPU-time cap of the --sandbox parser. Default 600. |

## `ddi2sdmx mapping`

Vérifie un fichier de règles et montre ce qu'il fait de chaque variable.

```text
ddi2sdmx mapping [OPTIONS] MAPPING_FILE
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--physical` | file |  | The DDI file to try the rules on. |
| `--physical-instance` | text |  | Only this wave (PhysicalInstance), by ID or label. |
| `--ncube` | text |  | Build the DSD of one aggregate table (DDI-Codebook nCube), by ID, name or label: its dimensions in rank order, OBS_VALUE named after its measure, and the measure's unit, method and scale as attributes. List them with 'ddi2sdmx inspect'. |

## `ddi2sdmx plan`

Montre ce que la publication dans un registre changerait, et propose
la version suivante. N'envoie rien.

```text
ddi2sdmx plan [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--config` | text |  | TOML config of the conversion (see 'convert --config'). |
| `--registry` | text |  | SDMX REST base URL of the registry, e.g. `https://host/ws/public/sdmxapi/rest` (FMR) or `https://host/rest` (.Stat Suite). |
| `--registry-type` | `fmr` \| `dotstat` |  | fmr: Fusion Metadata Registry; dotstat: .Stat Suite. |
| `--json` | indicateur |  | Print JSON instead of text. |
| `--metadata` | indicateur |  | Also publish the study documentation as reference metadata: the metadata structure DDI_C_MSD, then the report. |

## `ddi2sdmx prov`

Interroge en SPARQL la provenance de nombreuses conversions.

```text
ddi2sdmx prov [OPTIONS] COMMAND [ARGS]...
```

### `ddi2sdmx prov load`

Ajoute des fichiers de provenance (Turtle ou JSON-LD) à la base.

```text
ddi2sdmx prov load [OPTIONS] FILES...
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | directory |  | The database folder. |

### `ddi2sdmx prov query`

Exécute une requête SPARQL SELECT ou ASK sur tous les graphes.

```text
ddi2sdmx prov query [OPTIONS] SPARQL
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | directory |  | The database folder. |
| `--json` | indicateur |  | Print the results as JSON. |

### `ddi2sdmx prov trace`

Ce dont vient un élément SDMX (par URN) : élément DDI, fichier, ligne,
octets. La DSD et le schéma de concepts viennent du fichier entier ; un
Dataflow vient de sa DSD.

```text
ddi2sdmx prov trace [OPTIONS] URN
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | directory |  | The database folder. |

## `ddi2sdmx prove`

Prouve avec Z3 que les IDs et versions écrits respectent le schéma SDMX.

```text
ddi2sdmx prove [OPTIONS]
```

## `ddi2sdmx search`

Cherche dans les métadonnées DDI : variables, codes, concepts,
questions, en anglais et en français, avec ou sans accents.

```text
ddi2sdmx search [OPTIONS] [QUERY]...
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--file` | file … |  | DDI file to index (repeat). |
| `--db` | file |  | Index file to keep and reuse; in memory without it. |
| `--kind` | `variable` \| `codelist` \| `code` \| `concept` \| `question` … |  | Only results of this kind (repeat). |
| `--limit` | integer range | `10` | How many results to show. |
| `--vectors` | indicateur |  | Also rank by character n-gram vectors (index and query). |
| `--json` | indicateur |  | Print the results as JSON: key, kind, name, label, score. |
| `--related` | text |  | Show what KEY links to, and what links to it. |
| `--dot` | indicateur |  | With --related: a Graphviz graph. |
| `--chose` | text |  | Record that KEY was the right result for QUERY. |
| `--train` | indicateur |  | Fit the ranking to the recorded choices. |

## `ddi2sdmx sign`

Signe des fichiers avec Sigstore ; écrit FICHIER.sigstore.json.

```text
ddi2sdmx sign [OPTIONS] FILES...
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--staging` | indicateur |  | Use Sigstore's staging instance, for tests. |

## `ddi2sdmx store`

Garde les structures publiées : adressées par contenu, bitemporelles.

```text
ddi2sdmx store [OPTIONS] COMMAND [ARGS]...
```

### `ddi2sdmx store as-of`

La version valide à une date, telle que connue à une autre.

```text
ddi2sdmx store as-of [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--subject` | text |  |  |
| `--valid-at` | text |  |  |
| `--known-at` | text |  |  |
| `--output-sdmx` | file |  | Write that release as SDMX-ML 3.0. |
| `--prepared` | text |  | Time to write in the header of --output-sdmx. Default: SOURCE_DATE_EPOCH if set, else now. |

### `ddi2sdmx store diff`

Artefacts ajoutés, retirés et modifiés entre deux versions.

```text
ddi2sdmx store diff [OPTIONS] OLD NEW
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |

### `ddi2sdmx store history`

Chaque fait enregistré sur un sujet.

```text
ddi2sdmx store history [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--subject` | text |  |  |

### `ddi2sdmx store lineage`

Affiche la lignée de Merkle d'une sortie ; compare des fichiers d'entrée.

```text
ddi2sdmx store lineage [OPTIONS] ROOT
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--check` | file … |  | An input file to compare with the one recorded (repeatable). |

### `ddi2sdmx store record`

Convertit et enregistre la version comme valide à partir d'une date.

```text
ddi2sdmx store record [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |
| `--config` | path |  |  |
| `--subject` | text |  | e.g. CA_STATCAN:LFS |
| `--valid-from` | text |  |  |
| `--valid-to` | text |  |  |
| `--recorded-at` | text |  | When the fact is recorded; now by default. Use it to replay a history. For a subject, recording times must go forward. |

### `ddi2sdmx store verify`

Recalcule chaque empreinte ; échoue si un objet a changé.

```text
ddi2sdmx store verify [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--db` | file |  | The store file. |

## `ddi2sdmx suggest`

Propose des listes de codes et concepts existants à réutiliser.

```text
ddi2sdmx suggest [OPTIONS]
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--config` | file |  | Conversion settings (TOML). |
| `--reuse-from` | file … |  | More SDMX-ML references (the SDMX COG set is built in). |
| `--ai` | indicateur |  | Also ask Claude (sends names, labels and codes, never data, to the Anthropic API; needs ANTHROPIC_API_KEY and ddi2sdmx[ai]). |

## `ddi2sdmx verify-signature`

Vérifie qu'un fichier a été signé par l'identité attendue.

```text
ddi2sdmx verify-signature [OPTIONS] FILE
```

Options:

| Option | Type | Défaut | Description |
| --- | --- | --- | --- |
| `--identity` | text |  | The identity expected to have signed (an email or a workflow URL). |
| `--issuer` | text |  | The signer's sign-in service, e.g. `https://token.actions.githubusercontent.com` |
| `--bundle` | file |  | The Sigstore bundle; by default FILE.sigstore.json. |
| `--staging` | indicateur |  | Use Sigstore's staging instance, for tests. |

---

*Cette page est générée à partir du code par `scripts/gen_cli_docs.py`.*
