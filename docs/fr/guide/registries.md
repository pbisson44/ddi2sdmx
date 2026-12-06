# Publier dans un registre

Préparez une structure pour le Fusion Metadata Registry ou la .Stat Suite, voyez ce qui changerait, puis publiez-la.

Les registres comme la .Stat Suite ou le Fusion Metadata Registry attendent :

- **Un Dataflow :** ajoutez `--dataflow`.
- **L'ID de votre organisme :** utilisez `--agency`.
- **Une version que vous gérez :** passez `--artefact-version 1.1.0` quand vous
  republiez une structure modifiée.
- **En général, une dimension temporelle :** ajoutez `--time-dimension` pour
  `TIME_PERIOD`.

Passez toujours `--validate` : la sortie est vérifiée avec le schéma officiel de
son format, et pour les IDs en double et les références de concepts, de listes
de codes et de Dataflow non résolues.

## Publier avec `plan` et `apply`

`ddi2sdmx` peut parler directement à un Fusion Metadata Registry (`fmr`) ou à
une .Stat Suite (`dotstat`, son service web NSI), à partir d'un fichier de
configuration :

<!-- docs-test: given health_survey.xml tests/data/ddi33_instance.xml -->

```toml title="health.toml"
physical = "health_survey.xml"
agency = "CA_STATCAN"
lang = ["en", "fr"]
dimensions = ["PROV", "GENHLTH"]
dataflow = true
validate = true
output_sdmx = "health_DSD.xml"
```

<!-- docs-test: env DDI2SDMX_REGISTRY_USER=publisher -->
<!-- docs-test: env DDI2SDMX_REGISTRY_PASSWORD=example -->

```bash
ddi2sdmx plan  --config health.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
ddi2sdmx apply --config health.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --yes
```

- **`plan`** convertit, lit la dernière version de la même DSD dans le registre
  avec les listes de codes et les concepts qu'elle utilise et les Dataflows qui
  l'utilisent, et liste chaque
  différence avec son niveau de versionnage sémantique SDMX : **majeur**
  (quelque chose est retiré, un rôle, une représentation ou une position change,
  un composant pointe vers un autre concept, une dimension ou une dimension
  temporelle est ajoutée), **mineur** (quelque chose est ajouté),
  **correctif** (noms et descriptions seulement). Il propose la version
  suivante (`1.2.0` + changement mineur donne `1.3.0`). Il n'envoie rien.
  `--json` affiche la même chose en JSON.
- **`apply`** convertit de nouveau avec cette version, dans le format accepté
  par le registre (SDMX-ML 3.0 pour FMR, 2.1 pour .Stat), le valide, fait les
  vérifications ci-dessous et montre ce qu'il enverrait. Il n'envoie qu'avec
  `--yes`, et écrit alors aussi le message dans le `output_sdmx` de la
  configuration ; sans `--yes`, il n'écrit rien. Il n'envoie rien si le
  registre a déjà le même contenu.
- **Les vérifications ont lieu avec ou sans `--yes`** : une exécution qui
  finit par `Nothing sent` ne s'y arrêtera pas une fois `--yes` ajouté. Il faut
  des identifiants, l'organisme doit exister, et rien de publié n'est écrasé.
- **Rien de publié n'est écrasé.** Avant l'envoi, `apply` demande au registre
  chaque artefact à la version qu'il va publier. S'il y en a déjà un avec un
  autre contenu (laissé par un téléversement manuel, par exemple), il s'arrête et
  le nomme ; retirez-le ou renommez-le dans le registre, puis relancez `apply`.
- **Sur FMR**, l'action d'import est choisie pour vous (`--action auto`) :
  `Append` pour une DSD que le registre n'a pas encore, `Replace` pour une
  nouvelle version d'une DSD qu'il a. FMR refuse `Append` pour toute nouvelle
  version d'un artefact qu'il détient ; `Replace` ajoute la nouvelle version et
  garde les anciennes. `--action Append`, `Merge` ou `Replace` en impose une.
- **L'organisme doit exister dans FMR.** Sinon, `apply` s'arrête et le dit. Avec
  `--create-agency`, il ajoute d'abord l'organisme au schéma d'organismes de FMR
  (`SDMX:AGENCIES`, action `Merge`, qui garde les autres organismes), et le
  dit : `Added agency IE_CSO to the registry's agency scheme (SDMX:AGENCIES).`
  Sans `--yes`, il dit plutôt `It would first add agency IE_CSO …`.
- **Un `--registry` faux est repéré quand il répond par une page Web.** Un
  404 du registre veut dire « pas encore publié », mais un 404 qui est une
  page Web veut dire que l'URL n'est pas une base SDMX REST : `plan` et
  `apply` s'arrêtent avec
  `... answered 404 with a web page, not an SDMX answer: check --registry`.
  Pour FMR, la base se termine par `/sdmxapi/rest`.

Les identifiants viennent uniquement de l'environnement :
`DDI2SDMX_REGISTRY_TOKEN` (jeton porteur ; la .Stat Suite en exige un de son
Keycloak), ou `DDI2SDMX_REGISTRY_USER` et `DDI2SDMX_REGISTRY_PASSWORD` (FMR).
Installez d'abord l'extra : `pip install 'ddi2sdmx[registry]'`.

## Publier aussi les métadonnées de référence

Avec `--metadata`, `plan` et `apply` publient aussi les
[métadonnées de référence](reference-metadata.md) de la conversion : la
structure de métadonnées `DDI_C_MSD` et ses concepts, puis le rapport de
l'étude. Chaque registre les prend sous sa propre forme, et `ddi2sdmx` les
écrit pour lui :

| | Fusion Metadata Registry | Suite .Stat |
| --- | --- | --- |
| Structure de métadonnées | SDMX-ML 3.0, avec le flux de métadonnées `MDF_<ID>` | SDMX-ML 2.1, avec une cible de métadonnées sur la clé du Dataflow |
| Comment il trouve la structure | Par le flux de métadonnées | Par une annotation `METADATA` de la DSD, dont le titre est l'URN de la structure |
| Rapport | SDMX-JSON 2.0, vers `/ws/secure/sdmx/v2/metadata` | SDMX-CSV, une ligne pour tout le Dataflow, action `R`, vers le service Transfer |
| Prérequis | L'organisme de la DSD | Un Dataflow (`dataflow = true`), le service Transfer, un jeton |

`plan --metadata` ajoute ce qui serait envoyé. Pour l'enquête sur les voyages
de la page [Écrire des métadonnées de référence](reference-metadata.md) :

<!-- docs-test: given travel.xml tests/data/ddi_codebook25_study.xml -->

```toml title="travel.toml"
physical = "travel.xml"
agency = "IE_CSO"
lang = ["en", "fr"]
dataflow = true
```

```console
$ ddi2sdmx plan --config travel.toml --registry-type fmr --metadata \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Warning: The metadata structure has no attribute for 2 kinds of study text, left out of the metadata report: stdyDscr/citation/prodStmt/software, stdyDscr/method/notes.
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:TRAVEL (not in the registry yet)
Changes  : new DSD; publish as 1.0.0.
Concepts : IE_CSO:CS_DDI_C_MSD(1.0.0) - not in the registry yet; will be added
MSD      : IE_CSO:DDI_C_MSD(1.0.0) - not in the registry yet; will be added
Flow     : IE_CSO:MDF_DF_TRAVEL(1.0.0) - not in the registry yet; will be added
Report   : IE_CSO:MDS_DF_TRAVEL(1.0.0), 51 values from codeBook, for Dataflow IE_CSO:DF_TRAVEL(1.0.0)
Unmapped : 2 kinds of DDI text (see the warning)
```

`--json` ajoute la même chose sous `metadata`. Sans `--metadata`, le plan et
son JSON restent ce qu'ils étaient.

`apply --metadata` envoie une suite de requêtes et s'arrête à la première
que le registre refuse, en la nommant :
`The registry did not accept the report (HTTP 400).` Sans `--yes`, il les
liste, avec leur taille et leur adresse, et n'envoie rien :

<!-- docs-test: env DDI2SDMX_REGISTRY_TOKEN=example -->

```console
$ ddi2sdmx apply --config travel.toml --registry-type dotstat --metadata \
    --registry https://nsi.example.org/rest \
    --transfer-url https://transfer.example.org --dataspace design
...
DSD link : the new DSD version names DDI_C_MSD (METADATA annotation)
Report   : IE_CSO:MDS_DF_TRAVEL(1.0.0), 51 values from codeBook, for Dataflow IE_CSO:DF_TRAVEL(1.0.0), as SDMX-CSV (action R)
Unmapped : 2 kinds of DDI text (see the warning)
Joined   : CITATION.AUTH_ENTY, STDY_INFO.KEYWORD, STDY_INFO.TIME_PRD (the .Stat Suite holds one value per attribute)

Nothing sent. Run again with --yes to send, in order:
  1. metadata structures: 60971 bytes to https://nsi.example.org/rest/structure
  2. structures: 4891 bytes to https://nsi.example.org/rest/structure
  3. initialisation: https://transfer.example.org/3/init/dataflow
  4. report: 2799 bytes to https://transfer.example.org/3/import/sdmxFile
```

- **Sur FMR**, l'ordre est : la DSD et ce qu'elle utilise (si elle a changé,
  comme sans `--metadata`), puis `CS_DDI_C_MSD`, `DDI_C_MSD` et le flux de
  métadonnées avec l'action `Append`, puis le rapport. `--metadata-url`
  donne l'adresse du rapport quand l'URL du registre ne contient pas `/ws/`.
- **Sur la suite .Stat**, c'est l'ordre de son Data Lifecycle Manager : la
  structure de métadonnées, puis la DSD avec son annotation `METADATA`, puis
  l'initialisation du Dataflow, puis le rapport. Si le registre a déjà la
  DSD à cette version sans l'annotation, la DSD seule est renvoyée avec
  elle. Le rapport passe par le service Transfer : `--transfer-url` est son
  URL de base (sans `/3`), `--dataspace` son nom pour l'espace de données de
  ce NSI, et le jeton de `DDI2SDMX_REGISTRY_TOKEN` sert pour les deux. Le
  service Transfer importe en arrière-plan : `apply` affiche le numéro de la
  requête, et `--wait 120` la suit pendant deux minutes au plus et affiche
  son issue.
- **`DDI_C_MSD` 1.0.0 n'est envoyée qu'une fois.** La structure et ses
  concepts sont nommés en anglais et en français quel que soit `--lang`, si
  bien que chaque exécution écrit la même version 1.0.0. Si le registre en a
  une copie identique, elle n'est pas renvoyée
  (`same in the registry; not sent`). Le rapport et le flux de métadonnées
  prennent la version de la DSD.
- **Une valeur par attribut sur la suite .Stat.** Un attribut présent plus
  d'une fois, comme deux auteurs, voit ses textes joints, langue par
  langue, par un point-virgule et une espace : `Ann Lee; Bo Chan`. Le plan
  le nomme sur une ligne `Joined`.
- **Le rapport remplace le précédent.** FMR remplace le jeu de métadonnées
  de même ID et de même version ; sur la suite .Stat, l'action `R` remplace
  toutes les valeurs du Dataflow.
- **`output_sdmx` est la DSD telle que convertie.** Sur la suite .Stat, la
  DSD envoyée porte en plus l'annotation `METADATA` ; le fichier, comme sa
  provenance, ne la porte pas.

`apply --metadata` s'arrête avant de rien envoyer dans ces cas :

| Cas | Ce qu'affiche `apply` |
| --- | --- |
| Le registre a une autre `DDI_C_MSD` ou un autre `CS_DDI_C_MSD` en 1.0.0 | `The registry already has different content at these versions, …: MetadataStructure IE_CSO:DDI_C_MSD(1.0.0). ddi2sdmx never changes DDI_C_MSD or its concepts at version 1.0.0, so the registry's copy was changed by hand. …` |
| Sur la suite .Stat, la DSD nomme une autre structure de métadonnées | `The registry's DSD IE_CSO:TRAVEL(1.0.0) names another metadata structure, urn:…. Remove that METADATA annotation in the .Stat Data Lifecycle Manager, then run apply again.` |
| Sur la suite .Stat, pas de Dataflow | `The .Stat Suite attaches reference metadata to a Dataflow: convert with --dataflow (dataflow = true).` |
| Sur la suite .Stat, pas de `--transfer-url`, de `--dataspace` ou de jeton | `… pass --transfer-url …`, `Pass --dataspace …`, `The .Stat Transfer service needs a Bearer token: set DDI2SDMX_REGISTRY_TOKEN.` |
| Sur FMR, une URL de registre sans `/ws/` | `Cannot tell where this FMR takes metadata reports: pass --metadata-url …` |
| Sur la suite .Stat, une autre initialisation du Dataflow est en cours | `Another initialisation of IE_CSO:DF_TRAVEL(1.0.0) is running in design: run apply again in a minute.` |

`--metadata-url` est pour FMR, et `--transfer-url`, `--dataspace` et `--wait`
pour la suite .Stat ; chacune va avec `--metadata`, et est refusée sinon.

!!! warning "Pas encore essayé sur un vrai registre"
    Le point d'accès des métadonnées de FMR
    (`POST /ws/secure/sdmx/v2/metadata`, FMR 11.6 et suivants) et les
    réponses du service Transfer sont écrits d'après leur documentation, et
    testés avec des substituts. Que le NSI de la suite .Stat accepte la DSD
    renvoyée à la même version avec seulement l'annotation en plus, comme le
    fait le Data Lifecycle Manager, n'est pas vérifié non plus. Deux tests
    facultatifs publient vers un vrai FMR et une vraie suite .Stat : voir le
    [guide du développeur](../about/contributing.md).

## Un registre encore en SDMX 2.1, ou une API JSON ?

Choisissez le format avec
`--format sdmx-ml-2.1` ou `--format sdmx-json-2.0` (clé de configuration
`format`). Le contenu est le même qu'en SDMX-ML 3.0 par défaut ; `--validate`
vérifie le XSD 2.1 ou le schéma JSON SDMX-JSON 2.0.
