---
description: >-
  Chaque commande ddi2sdmx et chaque appel Python du cours, regroupés par
  tâche, sur une seule page.
---

# Aide-mémoire

Chaque commande et chaque appel Python du cours, par tâche. Les exemples
utilisent les fichiers du cours qu'écrit `ddi2sdmx demo --with-inputs` ; le
module entre parenthèses est celui qui les enseigne.

## Installer (module 2)

<!-- docs-test: skip installs a package -->

```bash
pip install ddi2sdmx                          # l'installation de base
pip install "ddi2sdmx[fast,sparql,proofs]"    # avec des extras
```

```bash
ddi2sdmx --version
ddi2sdmx convert --help                       # toutes les options d'une commande
ddi2sdmx demo --with-inputs                   # écrire les fichiers du cours
```

## Regarder dans un fichier (module 3)

```bash
ddi2sdmx inspect LFS.xml                      # vagues et composantes
ddi2sdmx inspect Survey_series.xml --lang fr  # libellés en français
ddi2sdmx inspect LFS.xml --json               # la même chose, en JSON
```

```python
from ddi2sdmx.inspection import inspect_file

info = inspect_file("LFS.xml")
waves = [w.id for w in info.waves]
candidates = [c.name for c in info.components if c.role == "dimension"]
```

| Colonne | Signification |
| --- | --- |
| ROLE | `dim`, `attr` ou `time` dans une conversion par défaut |
| NAME | Ce que prend `--dimension` |
| TYPE | `Code`, `Numeric`, `Text` ou `DateTime` |
| CODES | Le nombre de codes de sa liste de codes |
| MERGED | Les variables DDI fusionnées en cette composante |

## Convertir (module 4)

```bash
ddi2sdmx convert --physical LFS.xml --output-sdmx LFS_DSD.xml \
    --dimension SEX --dimension REGION \
    --agency IE_CSO --questionnaire Ireland_LabourSurvey.xml --validate
```

| Option | Effet |
| --- | --- |
| `--physical FILE` | Le fichier DDI-L (ou DDI-Codebook) |
| `--output-sdmx FILE` | Où écrire ; sans elle, la sortie standard |
| `--dimension NAME` | Une dimension ; répétez l'option pour chacune. Par défaut : chaque variable codée |
| `--agency ID` | L'agence SDMX propriétaire de la sortie |
| `--questionnaire FILE` | Un fichier DDI-L qui contient le texte des questions |
| `--validate` | Vérifier le schéma, les ID et chaque référence |
| `--dsd-id ID` | L'ID de la DSD ; par défaut : le nom du fichier |
| `--output-msd FILE`, `--output-metadata FILE` | Écrire aussi la documentation d'étude, de DDI-Codebook ou de DDI-L, en métadonnées de référence ([guide](../guide/reference-metadata.md)) |

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",
    agency_id="IE_CSO",
    dimensions=["SEX", "REGION"],
    output_sdmx="LFS_DSD.xml",
    validate=True,
)
counts = (result.stats.n_dimensions, result.stats.n_attributes)
```

## Langues, formats et fichiers de configuration (module 5)

```bash
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --lang en --lang fr --agency EXAMPLE \
    --format sdmx-json-2.0 --output-sdmx series.json --validate
ddi2sdmx inspect Survey_series.xml --write-config series.toml
```

| `--format` | Écrit |
| --- | --- |
| `sdmx-ml-3.0` | SDMX-ML 3.0 (par défaut) |
| `sdmx-ml-2.1` | SDMX-ML 2.1 |
| `sdmx-json-2.0` | SDMX-JSON 2.0 |

Un fichier de configuration, avec des chemins relatifs au fichier :

```toml title="series.toml"
physical = "Survey_series.xml"
agency = "EXAMPLE"
lang = ["en", "fr"]
physical_instance = "pi-2025"
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "series_DSD.xml"
```

```bash
ddi2sdmx convert --config series.toml
ddi2sdmx convert --config series.toml --format sdmx-ml-2.1   # la ligne de commande l'emporte
```

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

result = convert(**load_config("series.toml"))
```

## Vagues et séries (module 6)

```bash
ddi2sdmx inspect Survey_series.xml --physical-instance pi-2025
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --dataflow --output-sdmx survey_2025.xml --validate
ddi2sdmx convert --physical Survey_series.xml --physical-instance "enquête 2025" \
    --agency EXAMPLE --dataflow-id DF_SVY_2025 --output-sdmx survey_2025.xml
```

| Option | Effet |
| --- | --- |
| `--physical-instance WAVE` | Une vague, par son ID ou son libellé. Sans elle, toutes les vagues vont dans une même DSD, avec un avertissement |
| `--dataflow` | Écrire aussi un flux de données (Dataflow), `DF_` suivi de l'ID de la DSD |
| `--dataflow-id ID` | L'ID du flux de données ; en ligne de commande, elle écrit aussi le flux |

Toutes les vagues, en Python :

```python
from ddi2sdmx import convert
from ddi2sdmx.inspection import inspect_file

for wave in inspect_file("Survey_series.xml").waves:
    convert(
        "Survey_series.xml",
        physical_instance=wave.id,
        agency_id="EXAMPLE",
        lang=["en", "fr"],
        dataflow=True,
        output_sdmx=f"{wave.id}_DSD.xml",
        validate=True,
    )
```

## Réutiliser des listes de codes et des concepts (module 7)

`LFS_DSD.xml`, écrit plus haut, contient les listes de codes à réutiliser :

```bash
ddi2sdmx suggest --config series.toml --reuse-from LFS_DSD.xml
ddi2sdmx convert --config series.toml --reuse-from LFS_DSD.xml \
    --reuse "CL_SEX=IE_CSO:CL_SEX(1.0.0)" \
    --reuse-concept "OBS_VALUE=SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE"
```

| Option | Clé de configuration | Effet |
| --- | --- | --- |
| `--reuse-from FILE` | `reuse_from` | Un fichier SDMX dont les listes de codes et les concepts peuvent être réutilisés |
| `--reuse LOCAL=URN` | `reuse_codelists` | Faire référence à cette liste de codes au lieu d'en écrire une |
| `--reuse-concept ID=URN` | `reuse_concepts` | Faire référence à ce concept au lieu d'en écrire un |

La même chose dans un fichier de configuration :

```toml title="reuse.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
validate = true
output_sdmx = "reuse_DSD.xml"
reuse_from = ["LFS_DSD.xml"]
reuse_codelists = { CL_SEX = "IE_CSO:CL_SEX(1.0.0)" }
reuse_concepts = { OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE" }
```

```bash
ddi2sdmx convert --config reuse.toml
```

## Règles de correspondance et clé tirée des données (module 8)

```toml title="rules.toml"
[[rule]]
when = { name = "sex" }
role = "dimension"

[[rule]]
when = { label = "region*", coded = true }
role = "dimension"

[[rule]]
when = { representation = "Numeric" }
role = "attribute"
```

```bash
ddi2sdmx mapping rules.toml --physical LFS.xml       # la règle de chaque variable
ddi2sdmx convert --physical LFS.xml --agency IE_CSO --mapping rules.toml \
    --output-sdmx LFS_rules.xml --validate
```

| Dans `when` | Vrai quand |
| --- | --- |
| `name` | Le nom de la variable correspond à un motif, comme `"AGE*"` |
| `label` | Le libellé de la variable correspond à un motif |
| `coded` | La variable a une liste de codes (`true`) ou n'en a pas (`false`) |
| `representation` | `"Code"`, `"Numeric"`, `"Text"` ou `"DateTime"` |

Une règle peut aussi donner `codelist` et `concept`, pour les réutiliser
(module 7). Les dimensions peuvent plutôt venir d'un fichier de données : le
plus petit ensemble de colonnes codées qui distingue les lignes.

```csv title="lfs_2020.csv"
Sex,Region,Employment Status,OBS_VALUE
1,01,1,96.4
2,01,1,81.7
1,02,1,382.0
2,02,1,355.9
1,08,1,113.5
2,08,1,98.2
```

```bash
ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --key-from lfs_2020.csv --output-sdmx LFS_key.xml --validate
```

Les preuves demandent l'extra `proofs` :

<!-- docs-test: needs z3 -->

```bash
ddi2sdmx prove
```

## Provenance (module 9)

```bash
ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --output-sdmx LFS_DSD.xml --output-prov LFS_prov.ttl
```

Un nom de fichier en `.ttl` donne du Turtle ; en `.jsonld`, du JSON-LD.
D'où vient une liste de codes, en Python :

```python
from rdflib import Graph, Namespace, URIRef

PROV = Namespace("http://www.w3.org/ns/prov#")
DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

graph = Graph()
graph.parse("LFS_prov.ttl")
codelist = URIRef(
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
)
ddi = graph.value(codelist, PROV.wasDerivedFrom)
where = (graph.value(ddi, DDI2SDMX.ddiId), graph.value(ddi, DDI2SDMX.line))
```

Plusieurs conversions dans une même base demandent l'extra `sparql` :

<!-- docs-test: needs pyoxigraph -->

```bash
ddi2sdmx prov load --db prov_db LFS_prov.ttl
ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
ddi2sdmx prov query --db prov_db \
    "ASK { ?source prov:value 'LFS.xml' ; ddi2sdmx:sha256 ?hash }"
```

## Versions reproductibles et magasin (module 10)

```bash
ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --canonical --output-sdmx LFS_c14n.xml
```

| Option | Effet |
| --- | --- |
| `--prepared TIME` | L'heure de l'en-tête ; la même entrée et la même heure donnent les mêmes octets |
| `SOURCE_DATE_EPOCH` | La même chose, par l'environnement, en secondes depuis 1970 |
| `--canonical` | Du XML canonique (C14N 2.0), ou du JSON compact trié |
| `--artefact-version VERSION` | La version de chaque artefact ; par défaut 1.0.0 |

L'identifiant de contenu ne tient compte ni du format ni de l'heure de
l'en-tête :

```python
from ddi2sdmx import convert

root = convert("LFS.xml", agency_id="IE_CSO").content_ids().root
```

Gardez chaque version dans un magasin :

```toml title="lfs_1.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.0"
prepared = 2026-10-27T12:00:00Z
validate = true
output_sdmx = "LFS_1.0.xml"
```

```bash
ddi2sdmx store record --db releases.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01
ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2020-06-30 --output-sdmx lfs_2020.xml
ddi2sdmx store verify --db releases.db
```

`diff` et `lineage` prennent les racines complètes qu'affiche `record` :

<!-- docs-test: skip OLD_ROOT, NEW_ROOT and LINEAGE_ROOT stand for the roots that store record prints -->

```bash
ddi2sdmx store diff --db releases.db OLD_ROOT NEW_ROOT
ddi2sdmx store lineage --db releases.db LINEAGE_ROOT --check LFS.xml
```

## Plusieurs conversions et registres (module 11)

```bash
ddi2sdmx batch series.toml reuse.toml lfs_1.0.toml --workers 2 --cache-dir cache
```

| Option | Effet |
| --- | --- |
| `--workers N` | Combien de conversions tournent à la fois |
| `--executor MODE` | Comment elles tournent : `thread`, `process`, ou `auto` pour le laisser choisir |
| `--cache-dir DIR` | Garder chaque fichier lu, pour l'exécution suivante |

`batch` continue après une configuration en échec, et sort avec le code 1 si
l'une d'elles a échoué. La version suivante, calculée hors ligne :

```python
from ddi2sdmx import convert
from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

published = snapshot(convert("LFS.xml", agency_id="IE_CSO", dimensions=["SEX"]).sdmx_bytes)
upcoming = snapshot(
    convert("LFS.xml", agency_id="IE_CSO", dimensions=["SEX", "REGION"]).sdmx_bytes
)
next_version = bump("1.0.0", level_of(compare(published, upcoming)))
```

| Niveau | Quand | 1.0.0 devient |
| --- | --- | --- |
| majeur (`major`) | Quelque chose est retiré ou change de sens ; une dimension est ajoutée | 2.0.0 |
| mineur (`minor`) | Quelque chose est ajouté : un code, un concept, un attribut, un artefact | 1.1.0 |
| correctif (`patch`) | Seuls des noms ou des descriptions changent | 1.0.1 |

La publication demande un registre et l'extra `registry`. Les identifiants
viennent seulement de `DDI2SDMX_REGISTRY_TOKEN`, ou de
`DDI2SDMX_REGISTRY_USER` et `DDI2SDMX_REGISTRY_PASSWORD` :

<!-- docs-test: env DDI2SDMX_REGISTRY_USER=publisher -->
<!-- docs-test: env DDI2SDMX_REGISTRY_PASSWORD=example -->

```bash
ddi2sdmx plan --config lfs_1.0.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
ddi2sdmx apply --config lfs_1.0.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --yes
```

Ajoutez `--metadata` pour publier aussi les métadonnées de référence ; sur
une suite .Stat, `apply --metadata` demande aussi `--transfer-url` et
`--dataspace`.

## Recherche (module 13, facultatif)

```bash
ddi2sdmx search --file LFS.xml --file Ireland_LabourSurvey.xml \
    --file Survey_series.xml --db catalog.db
ddi2sdmx search sexe --db catalog.db --kind variable --limit 3
ddi2sdmx search --db catalog.db --related LFS.xml:variable:V_SEX
```

| Option | Effet |
| --- | --- |
| `--file FILE` | Ajouter un fichier DDI à l'index ; répétez l'option pour chacun |
| `--db FILE` | Garder l'index dans ce fichier, et le réutiliser |
| `--kind KIND` | Seulement `variable`, `codelist`, `code`, `concept` ou `question` |
| `--related KEY` | Ce à quoi l'élément est lié ; ajoutez `--dot` pour un graphe Graphviz |
| `--chose KEY`, `--train` | Noter le bon résultat, puis ajuster le classement aux choix |

```python
from ddi2sdmx.search.engine import Catalog

with Catalog("catalog.db") as catalog:
    hits = catalog.search("sexe", limit=4, kinds=["variable", "codelist"])
```

## Les fichiers que vous n'avez pas écrits (module 14, facultatif)

```bash
ddi2sdmx convert --physical LFS.xml --sandbox --max-input-mb 50 \
    --output-sdmx LFS_safe.xml
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --validate-input --output-sdmx series_checked.xml
```

| Clé de configuration | Option | Effet |
| --- | --- | --- |
| `max_input_mb` | `--max-input-mb N` | Refuser un fichier de plus de N Mo |
| `max_objects` | `--max-objects N` | Refuser un fichier de plus de N objets DDI |
| `sandbox` | `--sandbox` | Lire le fichier dans un processus à part, sans réseau |
| `sandbox_memory_mb`, `sandbox_cpu_seconds` | `--sandbox-memory-mb N`, `--sandbox-cpu-seconds N` | La mémoire et le temps de calcul de ce processus |
| `validate_input` | `--validate-input` | Vérifier d'abord le fichier et le questionnaire avec le schéma DDI officiel |

| Code de sortie | Signifie |
| --- | --- |
| 0 | Terminé ; des avertissements peuvent s'afficher |
| 1 | L'entrée a été refusée, ou une vérification a échoué : le message dit pourquoi |
| 2 | La commande elle-même est erronée |

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

try:
    convert("LFS.xml", sandbox=True, limits=InputLimits(max_bytes=50 * 1024 * 1024))
except Ddi2SdmxError as exc:
    reason = exc.message
```

## Signature (module 15, facultatif)

La signature demande Sigstore et le réseau, et une identité fournie par le
système de CI ou par `DDI2SDMX_SIGSTORE_TOKEN`. Chaque fichier reçoit un
paquet de signature, `FILE.sigstore.json` :

<!-- docs-test: skip signs with Sigstore, which needs an identity and the network -->

```bash
ddi2sdmx sign LFS_1.0.xml
ddi2sdmx verify-signature LFS_1.0.xml \
    --identity https://github.com/example-office/lfs-release/.github/workflows/publish.yml@refs/heads/main \
    --issuer https://token.actions.githubusercontent.com
```
