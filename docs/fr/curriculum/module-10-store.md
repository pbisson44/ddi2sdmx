---
description: >-
  Module 10 du cours ddi2sdmx : obtenir les mêmes octets à chaque conversion,
  nommer les structures par leur contenu, et garder chaque version dans un
  magasin que vous pouvez interroger, comparer et vérifier.
---

# Module 10 : Versions reproductibles et magasin

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Rendre une conversion reproductible : fixer l'heure de l'en-tête
      avec `--prepared` ou `SOURCE_DATE_EPOCH`, et vérifier que deux
      exécutions donnent des octets identiques.
    - **O2.** Écrire une sortie canonique avec `--canonical`, et nommer une
      structure et chacun de ses artefacts par leur identifiant de contenu
      avec `result.content_ids()`.
    - **O3.** Enregistrer des versions dans un magasin avec
      `ddi2sdmx store record`, et lire l'historique d'un sujet avec
      `store history`.
    - **O4.** Comparer deux versions avec `store diff`, et trouver la version
      valide à une date, telle que connue à une autre, avec `store as-of`.
    - **O5.** Suivre la lignée d'une version avec `store lineage`, y comparer
      des fichiers d'entrée, et vérifier l'intégrité du magasin avec
      `store verify`.

**Prérequis :** [Module 9](module-09-provenance.md)

**Durée :** 40 min en autonomie / 55 min avec instructeur.

**Nouveau dans ce module :** `--prepared`, `SOURCE_DATE_EPOCH`, `--canonical`,
`--artefact-version`, `result.content_ids()`, `ddi2sdmx store record`,
`store history`, `store diff`, `store as-of`, `store lineage`,
`store verify`, `Store`

---

## 1. La même entrée, les mêmes octets

Une structure publiée est vérifiée par des gens qui ne l'ont pas produite : un
collègue, un vérificateur, une tâche d'intégration continue. Ils la
reconstruisent et comparent. Cela ne fonctionne que si la même entrée et les
mêmes paramètres donnent chaque fois les mêmes octets.

Tout ce qu'écrit `ddi2sdmx` dépend de l'entrée et des paramètres, sauf une
ligne de l'en-tête. Voici l'en-tête d'une conversion de `LFS.xml` :

<!-- docs-test: excerpt run1.xml -->

```xml
<mes:Header>
  <mes:ID>DDI2SDMX_63FC1A1C8060F223</mes:ID>
  <mes:Test>false</mes:Test>
  <mes:Prepared>2026-10-27T12:00:00Z</mes:Prepared>
  <mes:Sender id="IE_CSO"/>
</mes:Header>
```

L'`ID` du message n'est pas un nombre tiré au hasard : c'est une empreinte (un
hachage BLAKE3) des structures du message ; les mêmes structures reçoivent donc
toujours le même ID. `Prepared` est l'heure à laquelle le message a été écrit.
Lancez une conversion deux fois, à une seconde d'intervalle, et les deux
fichiers ne diffèrent que par cette ligne.

`--prepared` fixe l'heure. Donnez la même heure à deux exécutions :

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --output-sdmx run1.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --output-sdmx run2.xml
...
```

Comparez les deux fichiers octet par octet :

```python
from pathlib import Path

print(Path("run1.xml").read_bytes() == Path("run2.xml").read_bytes())
```

Sortie attendue :

```text
True
```

L'heure s'écrit en ISO 8601 ; une heure sans fuseau horaire est lue comme une
heure UTC. Dans un fichier de configuration, le même paramètre s'écrit
`prepared = 2026-10-27T12:00:00Z`.

Un système de construction peut fixer l'heure de tous les outils à la fois avec
la variable d'environnement `SOURCE_DATE_EPOCH`, la convention du projet
Reproducible Builds : un nombre de secondes depuis le 1er janvier 1970, UTC.
`ddi2sdmx` l'utilise quand vous ne donnez pas `--prepared` :

```bash
export SOURCE_DATE_EPOCH=1793102400   # Windows: $env:SOURCE_DATE_EPOCH = "1793102400"
ddi2sdmx convert --physical LFS.xml --agency IE_CSO --output-sdmx run3.xml
```

`1793102400` correspond à 2026-10-27T12:00:00Z. L'heure de l'en-tête vient
d'abord de `--prepared` (ou de `prepared` dans un fichier de configuration),
puis de `SOURCE_DATE_EPOCH`, puis de l'horloge. Les tests qui exécutent ce
cours définissent `SOURCE_DATE_EPOCH` : c'est pourquoi les conversions de ces
pages sont datées du 27 octobre 2026. Le guide
[Fichiers de configuration](../guide/config.md#reproductible) le résume.

---

## 2. Sortie canonique et identifiants de contenu

Une heure fixe rend reproductible la sortie d'un programme. Mais deux
programmes, ou deux versions d'un même programme, peuvent écrire les mêmes
structures avec une autre indentation, un autre ordre des attributs ou une
autre place pour les déclarations d'espaces de noms : le XML veut dire la même
chose, mais les octets diffèrent. `--canonical` écrit l'unique forme fixe : un
même contenu donne les mêmes octets, quel que soit l'outil qui l'a écrit :

```console
$ ddi2sdmx convert --physical LFS.xml --agency IE_CSO \
    --prepared 2026-10-27T12:00:00Z --canonical --output-sdmx LFS_c14n.xml
...
Questions linked: 0
```

Pour SDMX-ML, la forme canonique est XML canonique 2.0 (Canonical XML 2.0) :
pas de déclaration XML, pas de blancs entre les éléments, des attributs dans un
ordre fixe. Le fichier tient sur une seule longue ligne :

```python
from pathlib import Path

data = Path("LFS_c14n.xml").read_bytes()
print(data[:14])
print(data.count(b"\n"))
```

Sortie attendue :

```text
b'<mes:Structure'
0
```

Pour SDMX-JSON, c'est du JSON compact à clés triées. Utilisez `--canonical`
pour un fichier que vous allez hacher, signer ou comparer avec la sortie d'un
autre outil.

Les octets canoniques dépendent encore du format et de l'en-tête. Un
**identifiant de contenu**, non : c'est l'empreinte BLAKE3 du seul contenu d'un
artefact. `result.content_ids()` en donne un pour chaque artefact, et un pour
tout le message, sa **racine** :

```python
from ddi2sdmx import convert

result = convert("LFS.xml", agency_id="IE_CSO")
ids = result.content_ids()
print(ids.root)
for name, digest in ids.artefacts.items():
    print(digest[:16], name)
```

Sortie attendue :

```text
470e16f10b678960a1809f85f1073c21e8617d8844e96c4f8498357acbd4636c
99408bff86e374c5 context
65c7fb9bb91bc27d conceptscheme
94874335f994ba2c datastructure
cae5c02f4e69a19c codelist/CL_EMPLOYMENT_STATUS
5911274bb233f51c codelist/CL_SEX
e389e192b7aad9f7 codelist/CL_REGION
05e8c86f4e626f52 codelist/CL_EDUCATION_LEVEL
```

`context` contient ce que les artefacts ont en commun : l'agence, la version,
les langues et la liste des listes de codes. Une entrée `dataflow` n'est
ajoutée que si la conversion écrit un Dataflow (`--dataflow`). Chaque liste de
codes a son propre identifiant.

Les mêmes structures ont les mêmes identifiants dans n'importe quel format,
écrites à n'importe quel moment :

```python
from datetime import datetime, timezone

later = convert(
    "LFS.xml",
    agency_id="IE_CSO",
    output_format="sdmx-json-2.0",
    prepared=datetime(2030, 1, 1, tzinfo=timezone.utc),
)
print(later.content_ids().root == ids.root)
```

Sortie attendue :

```text
True
```

Ces identifiants sont les noms sous lesquels le magasin, présenté ensuite,
garde chaque artefact. La
[référence de la sortie canonique](../reference/api/canonical.md) donne les
détails.

---

## 3. Enregistrez une première version

Un registre garde la structure en vigueur aujourd'hui. Un bureau de statistique
doit aussi pouvoir répondre, des années plus tard, à « quelle structure
avons-nous publiée pour 2020, et pouvons-nous la reconstruire ? ».
`ddi2sdmx store` garde chaque version dans un seul fichier SQLite et répond à
ces questions.

Chaque commande `store` reçoit le fichier avec `--db`. Il n'y a pas de valeur
par défaut : nommez-le chaque fois, et gardez-le avec votre projet, ici
`releases.db` dans le dossier du cours. Vérifiez le nom : si le fichier
n'existe pas, une commande `store` y crée un nouveau magasin, vide.

Une version s'enregistre à partir d'un fichier de configuration, pour qu'on
puisse la refaire. Écrivez la configuration de la première version :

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

`artefact_version` (`--artefact-version` en ligne de commande) est la version
écrite sur chaque artefact ; `1.0.0` est la valeur par défaut. `prepared` rend
la version reproductible. Vérifiez que la configuration se convertit :

```console
$ ddi2sdmx convert --config lfs_1.0.toml
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Puis enregistrez-la :

```console
$ ddi2sdmx store record --db releases.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01
lineage c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
```

- `--subject` nomme ce dont les versions sont des versions. `AGENCE:ID` est
  une bonne habitude : chaque version de la structure de l'enquête sur la
  population active va sous `IE_CSO:LFS`.
- `--valid-from` dit quand la version s'applique dans le monde réel : la
  période que couvrent les données, ici 2020, et non aujourd'hui.
  `--valid-to` termine cette période ; sans cette option, la version est
  valide jusqu'à ce qu'une autre la remplace.
- La dernière ligne est la **racine** de la version : son identifiant de
  contenu, comme à la section 2. Ce n'est pas la racine vue là-bas, car cette
  version a d'autres dimensions et le texte des questions. Gardez-la :
  `store diff` la prend en argument. La ligne `lineage` sert à la section 7.

`record` convertit avec la configuration et garde le résultat dans le magasin.
Il n'écrit aucun fichier SDMX : `output_sdmx` est ignoré.

---

## 4. Une deuxième version, et l'historique

Un an plus tard, le bureau ajoute la situation d'emploi à la clé : une
nouvelle version, valide à partir de 2021. Ajouter une dimension change la clé
de chaque série ; selon le versionnage sémantique SDMX, c'est donc un
changement majeur, et 1.0.0 devient 2.0.0 (le
[Module 11](module-11-batch-and-registry.md) enseigne les règles) :

```toml title="lfs_2.0.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
artefact_version = "2.0.0"
prepared = 2026-10-27T12:00:00Z
validate = true
output_sdmx = "LFS_2.0.xml"
```

```console
$ ddi2sdmx store record --db releases.db --config lfs_2.0.toml \
    --subject IE_CSO:LFS --valid-from 2021-01-01
lineage 9a46269e979e1cdfafcfe73a18755b79edff48a9dff894f6e64ee9f62a2b6c05
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

`store history` liste chaque fait enregistré sur le sujet, du plus ancien au
plus récent :

```console
$ ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
0347cc98a0f3d186  valid 2020-01-01T00:00:00+00:00 .. ...  recorded ...  superseded ...
0347cc98a0f3d186  valid 2020-01-01T00:00:00+00:00 .. 2021-01-01T00:00:00+00:00  recorded ...
4b98587c8cf9920e  valid 2021-01-01T00:00:00+00:00 .. ...  recorded ...
```

Chaque ligne est un fait : quelle version (les 16 premiers caractères de sa
racine) est valide de quand à quand, et quand cela a été enregistré. `..`
suivi de `...` veut dire : pas encore de fin. Les heures sont en UTC ; vos
heures d'enregistrement sont celles d'aujourd'hui, montrées ici par `...`.

1. Le premier enregistrement : 1.0.0, valide à partir de 2020, sans fin.
   L'enregistrement de 2.0.0 à partir de 2021 l'a contredit ; il a donc été
   marqué comme **remplacé** (`superseded`) à ce moment-là. Il n'est pas
   effacé : le magasin garde ce que l'on croyait, et quand.
2. Ce qui reste vrai de 1.0.0 : valide à partir de 2020 jusqu'au 2021-01-01.
   La date de fin est exclue.
3. 2.0.0, valide à partir de 2021, sans fin.

---

## 5. Ce qui a changé entre deux versions

`store diff` prend deux racines, l'ancienne d'abord, et liste les artefacts
ajoutés, retirés et modifiés :

```console
$ ddi2sdmx store diff --db releases.db \
    0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b \
    4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
changed  context
changed  datastructure
```

- `datastructure` a changé : la DSD a une troisième dimension.
- `context` a changé : il contient la version ; une nouvelle version le change
  donc toujours.
- Les quatre listes de codes n'apparaissent pas. Leur contenu est le même dans
  les deux versions, donc leurs empreintes aussi : le magasin garde chaque
  liste de codes une seule fois, partagée par les deux versions, et `diff`
  compare les empreintes sans lire les listes.

Les 16 caractères qu'affiche `history` suffisent, tant qu'aucun autre objet du
magasin ne commence par eux : `diff` et `lineage` retrouvent le reste.

```console
$ ddi2sdmx store diff --db releases.db 0347cc98a0f3d186 4b98587c8cf9920e
changed  context
changed  datastructure
```

---

## 6. Ce qui était valide, et quand

`store as-of` répond à « quelle version était valide à cette date ? ». Il
affiche la racine complète de la version et, avec `--output-sdmx`, réécrit la
version en SDMX-ML 3.0 :

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2020-06-30 --output-sdmx lfs_2020.xml
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2021-06-30
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

Avant 2020, rien n'était valide :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2019-06-30
No release of IE_CSO:LFS is valid then.
```

Le fichier contient la version telle qu'elle a été enregistrée. Seule l'heure
`Prepared` de l'en-tête peut différer : comme `convert`, `as-of` écrit l'heure
donnée avec `--prepared`, sinon `SOURCE_DATE_EPOCH`, sinon l'heure à laquelle
vous le lancez. Comparez le fichier avec `LFS_1.0.xml`, écrit par la
conversion de la section 3, en laissant cette ligne de côté :

```python
from pathlib import Path


def body(name):
    lines = Path(name).read_text(encoding="utf-8").splitlines()
    return [line for line in lines if "<mes:Prepared>" not in line]


print(body("LFS_1.0.xml") == body("lfs_2020.xml"))
```

Sortie attendue :

```text
True
```

Le magasin garde aussi **quand** chaque fait a été enregistré ; il peut donc
répondre à « que croyions-nous à ce moment-là ? ». `--known-at` pose cette
question. Votre magasin a été rempli aujourd'hui : tel que connu en 2021, il ne
contenait rien :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2020-06-30 --known-at 2021-06-30
No release of IE_CSO:LFS is valid then.
```

`store record` enregistre à l'heure actuelle, sauf si vous donnez
`--recorded-at`. Rejouez un historique dans un nouveau magasin, `history.db`,
avec l'heure à laquelle chaque fait a été enregistré. En mars 2022, le bureau
découvre que la version 2.0.0 était en usage depuis juillet 2020, et non
janvier 2021, et enregistre la correction :

```console
$ ddi2sdmx store record --db history.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-01-01 --recorded-at 2020-02-03
lineage c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
$ ddi2sdmx store record --db history.db --config lfs_2.0.toml \
    --subject IE_CSO:LFS --valid-from 2021-01-01 --recorded-at 2021-02-01
lineage 9a46269e979e1cdfafcfe73a18755b79edff48a9dff894f6e64ee9f62a2b6c05
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
$ ddi2sdmx store record --db history.db --config lfs_2.0.toml \
    --subject IE_CSO:LFS --valid-from 2020-07-01 --recorded-at 2022-03-15
lineage 9a46269e979e1cdfafcfe73a18755b79edff48a9dff894f6e64ee9f62a2b6c05
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

Demandez maintenant ce qui était valide en septembre 2020, tel que connu en juin 2021 et tel que connu aujourd'hui :

```console
$ ddi2sdmx store as-of --db history.db --subject IE_CSO:LFS \
    --valid-at 2020-09-30 --known-at 2021-06-30
0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b
$ ddi2sdmx store as-of --db history.db --subject IE_CSO:LFS \
    --valid-at 2020-09-30
4b98587c8cf9920e368abd6d1a8ca83c20b8de142605afe0bde5c201b58f2372
```

La première racine est la version 1.0.0, la seconde la 2.0.0. Les deux
réponses sont justes : la première est ce que le bureau croyait, à l'époque,
valide pour septembre 2020 ; la seconde, ce qu'il croit maintenant. Les heures
d'enregistrement doivent avancer : pour un sujet, une heure antérieure à la
dernière est refusée :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store record --db history.db --config lfs_1.0.toml \
    --subject IE_CSO:LFS --valid-from 2019-01-01 --recorded-at 2021-01-01
Facts about IE_CSO:LFS were recorded up to 2022-03-15T00:00:00+00:00; recording time cannot go backwards.
```

En Python, `Store.record()` prend la même heure, `recorded_at`. Le guide
[Garder chaque version](../guide/store.md) et la
[référence du magasin](../reference/api/store.md) en disent plus.

---

## 7. Lignée et intégrité

Une racine dit ce qui a été publié. La **lignée** dit d'où cela vient : les
fichiers d'entrée et les paramètres. `store record` la garde avec la version et
affiche sa racine sur la ligne `lineage`. Donnez cette racine à
`store lineage` :

```console
$ ddi2sdmx store lineage --db releases.db \
    c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7
c11692b6e1d2a5b3  output    {"blake3": "4692793fd4ee68f15573ba72e0b4b58e3c42007e8873d713e34f8ff2c93fa980", "format"...
6d42d8bcbcaf610e  message   {"id": "0347cc98a0f3d18658c219324ea9b1820b64998d0452c90ae64e1263ce8f3f5b"}
043c68c0d5b49354  artefact  {"name": "codelist/CL_EDUCATION_LEVEL", "id": "05e8c86f4e626f52baa24e2e1a61b012bfbd4efa...
...
080a98396119f3c9  input     {"name": "LFS.xml", "blake3": "4ce3af9e60de31ddfbd23ce2b26f9d4b2733c7f9dfb92c29a8191ee6...
72ccdaa80b7b434c  settings  {"settings": {"agency": "IE_CSO", "artefact_version": "1.0.0", "canonical": false, "dat...
d608e5f2472b07b2  input     {"name": "Ireland_LabourSurvey.xml", "blake3": "00e947ac8b887119a9cfbeb312975d01fe37a91...
```

Lisez-la de haut en bas. Le nœud `output` contient le format et l'empreinte
des octets SDMX ; le nœud `message`, la racine de la version ; un nœud
`artefact` par artefact ; puis le nœud `settings` et un nœud `input` par
fichier, avec l'empreinte de ses octets. Le nom d'un nœud, s'il en a un, vient
en premier, et les contenus longs sont coupés à 90 caractères. Chaque nœud est nommé par l'empreinte de son contenu et des noms
des nœuds placés sous lui, comme dans Git : changez un octet d'une entrée ou un
paramètre, et chaque nom au-dessus change.

Comme la configuration fixe l'heure, les octets SDMX sont ceux de
`LFS_1.0.xml`, que la même configuration a écrit à la section 3. Un fichier
publié peut être relié à sa version par son empreinte :

```python
from pathlib import Path

from ddi2sdmx.lineage import file_hash

print(file_hash(Path("LFS_1.0.xml")))
```

Sortie attendue :

```text
4692793fd4ee68f15573ba72e0b4b58e3c42007e8873d713e34f8ff2c93fa980
```

`--check` compare des fichiers sur le disque avec les entrées enregistrées, par
nom de fichier. Quand deux entrées portaient le même nom (venant de dossiers
différents), un fichier correspond s'il est l'une des deux :

```console
$ ddi2sdmx store lineage --db releases.db \
    c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7 \
    --check LFS.xml --check Ireland_LabourSurvey.xml
...
matches       LFS.xml
matches       Ireland_LabourSurvey.xml
```

Les deux fichiers sont ceux à partir desquels la version a été faite. Faites
maintenant une copie de `LFS.xml` dans un autre dossier, avec un mot changé :
la région 01, `Border`, devient `Borders`.

```python
from pathlib import Path

Path("edited").mkdir(exist_ok=True)
text = Path("LFS.xml").read_text(encoding="utf-8")
Path("edited/LFS.xml").write_text(text.replace("Border", "Borders"), encoding="utf-8")
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store lineage --db releases.db \
    c11692b6e1d2a5b3dd7f93f25792677839f95b26cc7a4a65deeae067ac7e54d7 \
    --check edited/LFS.xml
...
changed       LFS.xml
```

`changed` et un code de sortie 1 : ce fichier ne donnerait pas la
version 1.0.0. Un fichier qui n'était pas une entrée est signalé comme
`not an input`, et échoue aussi.

Enfin, `store verify` recalcule l'empreinte de chaque objet du magasin et la
compare avec le nom sous lequel l'objet est gardé :

```console
$ ddi2sdmx store verify --db releases.db
All objects match their hashes.
```

Pour le voir échouer, abîmez exprès une copie du magasin. Le magasin est un
fichier SQLite ; ce code modifie la liste de codes `CL_SEX` qui y est gardée
(identifiant de contenu `5911274b...`, comme à la section 2) sans changer son
nom :

```python
import shutil
import sqlite3

shutil.copy("releases.db", "damaged.db")
db = sqlite3.connect("damaged.db")
(data,) = db.execute(
    "SELECT data FROM objects WHERE hash LIKE '5911274b%'"
).fetchone()
db.execute(
    "UPDATE objects SET data = ? WHERE hash LIKE '5911274b%'",
    (data.replace(b"Female", b"Woman"),),
)
db.commit()
db.close()
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx store verify --db damaged.db
changed: 5911274bb233f51cdc7824ac89f9b92c9981c68f1baef0f6f3d66cbce00bc9cb
```

Lancez `store verify` à intervalles réguliers : un code de sortie non nul
arrête une tâche d'intégration continue. Le guide
[Provenance](../guide/provenance.md#lignée) présente la lignée à côté de la
provenance PROV-O du [Module 9](module-09-provenance.md).

---

## Exercices

!!! example "Scénario"
    Votre bureau publie la structure de l'enquête 2025 (agence `EXAMPLE`). La
    version 1.0.0, en anglais, s'applique à partir du 1er janvier 2025. En
    avril, les traducteurs livrent les libellés français, et la version 1.0.1,
    en anglais et en français, s'applique à partir du 1er avril 2025. Deux ans
    plus tard, un vérificateur demande quelle structure était en vigueur en
    février 2025, et si on peut encore la reconstruire à partir du fichier DDI.

**Exercice 1 (O1, O2).** Convertissez deux fois la vague 2025 de
`Survey_series.xml`, avec l'agence `EXAMPLE`, en SDMX-JSON canonique, avec
l'heure fixée à 2025-01-02T09:00:00Z : `survey_a.json` et `survey_b.json`.
Vérifiez en Python que les deux fichiers sont identiques, et que la conversion
a la même racine d'identifiants de contenu en SDMX-JSON qu'en SDMX-ML.

??? success "Réponse"
    ```console
    $ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
        --agency EXAMPLE --format sdmx-json-2.0 --canonical \
        --prepared 2025-01-02T09:00:00Z --output-sdmx survey_a.json
    ...
    $ ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
        --agency EXAMPLE --format sdmx-json-2.0 --canonical \
        --prepared 2025-01-02T09:00:00Z --output-sdmx survey_b.json
    ...
    ```

    ```python
    from pathlib import Path

    from ddi2sdmx import convert

    print(Path("survey_a.json").read_bytes() == Path("survey_b.json").read_bytes())
    as_json = convert(
        "Survey_series.xml",
        physical_instance="pi-2025",
        agency_id="EXAMPLE",
        output_format="sdmx-json-2.0",
    )
    as_xml = convert("Survey_series.xml", physical_instance="pi-2025", agency_id="EXAMPLE")
    print(as_json.content_ids().root == as_xml.content_ids().root)
    ```

    Sortie attendue :

    ```text
    True
    True
    ```

    L'heure fixe rend les octets reproductibles ; l'identifiant de contenu ne
    tient compte ni du format ni de l'en-tête : il est donc le même pour les
    deux formats.

**Exercice 2 (O3).** Écrivez `series_1.0.toml` (la vague 2025, `EXAMPLE`,
l'anglais, les dimensions `SEX` et `REGION`, la version 1.0.0, préparée le
2025-01-02 à 9 h UTC) et `series_1.0.1.toml` (la même chose en anglais et en
français, version 1.0.1, préparée le 2025-04-01 à 9 h UTC). Enregistrez-les
dans `survey.db` sous le sujet `EXAMPLE:SURVEY`, valides à partir du
2025-01-01 et du 2025-04-01, et affichez l'historique. Quelle ligne dit que
1.0.0 n'est plus valide à partir d'avril ?

??? success "Réponse"
    ```toml title="series_1.0.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    lang = ["en"]
    dimensions = ["SEX", "REGION"]
    artefact_version = "1.0.0"
    prepared = 2025-01-02T09:00:00Z
    validate = true
    ```

    ```toml title="series_1.0.1.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    lang = ["en", "fr"]
    dimensions = ["SEX", "REGION"]
    artefact_version = "1.0.1"
    prepared = 2025-04-01T09:00:00Z
    validate = true
    ```

    ```console
    $ ddi2sdmx store record --db survey.db --config series_1.0.toml \
        --subject EXAMPLE:SURVEY --valid-from 2025-01-01
    lineage 048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d
    517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
    $ ddi2sdmx store record --db survey.db --config series_1.0.1.toml \
        --subject EXAMPLE:SURVEY --valid-from 2025-04-01
    lineage aabf7fcfaa94da8449a0ef2a5e7b26abbd1722bd49d08c6df777db135ca0ec29
    ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
    $ ddi2sdmx store history --db survey.db --subject EXAMPLE:SURVEY
    517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. ...  recorded ...  superseded ...
    517067746324ffb0  valid 2025-01-01T00:00:00+00:00 .. 2025-04-01T00:00:00+00:00  recorded ...
    ff18de3ed8da9cd3  valid 2025-04-01T00:00:00+00:00 .. ...  recorded ...
    ```

    La deuxième ligne : 1.0.0 (`517067746324ffb0`) est valide du 2025-01-01
    jusqu'au 2025-04-01. La première ligne, sans fin, a été remplacée quand
    1.0.1 a été enregistrée.

**Exercice 3 (O4).** Quels artefacts ont changé entre les deux versions, et
pourquoi ? Répondez ensuite au vérificateur : écrivez la version en vigueur le
15 février 2025 dans `audit.xml`, et vérifiez en Python qu'elle n'a pas de
français.

??? success "Réponse"
    ```console
    $ ddi2sdmx store diff --db survey.db \
        517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891 \
        ff18de3ed8da9cd3749a95da977be457a1f40d36c9fd8c652c6a0a682312c7ab
    changed  codelist/CL_REGION
    changed  codelist/CL_SEX
    changed  conceptscheme
    changed  context
    changed  datastructure
    ```

    Les deux listes de codes, le schéma de concepts et la DSD ont reçu des noms
    français ; `context` contient les langues et la version. Rien n'a été
    ajouté ni retiré. Seuls des noms ont changé ; selon le versionnage
    sémantique SDMX, c'est donc un correctif, et 1.0.0 devient 1.0.1 (le
    [Module 11](module-11-batch-and-registry.md) enseigne les règles).

    ```console
    $ ddi2sdmx store as-of --db survey.db --subject EXAMPLE:SURVEY \
        --valid-at 2025-02-15 --output-sdmx audit.xml
    517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891
    ```

    ```python
    from pathlib import Path

    print(b'xml:lang="fr"' in Path("audit.xml").read_bytes())
    ```

    Sortie attendue :

    ```text
    False
    ```

    La racine est celle de 1.0.0, la version en anglais seulement.

**Exercice 4 (O5).** La version 1.0.0 peut-elle encore être reconstruite à
partir du `Survey_series.xml` d'aujourd'hui ? Comparez ce fichier avec la
lignée de la version, puis vérifiez tout le magasin.

??? success "Réponse"
    Utilisez la ligne `lineage` que `record` a affichée pour 1.0.0 :

    ```console
    $ ddi2sdmx store lineage --db survey.db \
        048e4f4e16527bf0122b7358905576bb9e2004508e5236610286d37181c8da6d \
        --check Survey_series.xml
    048e4f4e16527bf0  output    ...
    a6bdf85959df00d4  message   {"id": "517067746324ffb0d10ad8218ea5af2eb5ccfc026c4553155dab19b9fa4b6891"}
    ...
    matches       Survey_series.xml
    $ ddi2sdmx store verify --db survey.db
    All objects match their hashes.
    ```

    `matches` : le fichier est celui à partir duquel 1.0.0 a été faite, et
    `series_1.0.toml` contient les paramètres ; la version peut donc être
    reconstruite. `verify` montre que rien n'a changé dans le magasin depuis
    l'enregistrement.

---

## Quiz

???+ question "Question 1 (O1) : Vous lancez la même conversion deux fois, à une minute d'intervalle, sans `--prepared` ni `SOURCE_DATE_EPOCH`. Qu'est-ce qui diffère entre les deux fichiers ?"
    **A.** L'ID du message.

    **B.** L'heure `Prepared` de l'en-tête.

    **C.** L'ordre des listes de codes.

    **D.** Rien.

    ??? success "Réponse"
        **B.** L'ID du message est une empreinte des structures : il reste
        donc le même. Seule l'heure d'écriture diffère ; `--prepared` la fixe.

???+ question "Question 2 (O1) : `SOURCE_DATE_EPOCH` est définie, et vous donnez aussi `--prepared 2027-01-01T00:00:00Z`. Quelle heure est écrite ?"
    **A.** L'heure de `SOURCE_DATE_EPOCH`.

    **B.** 2027-01-01T00:00:00Z.

    **C.** L'heure actuelle.

    **D.** Aucune : la commande échoue, car les deux ne concordent pas.

    ??? success "Réponse"
        **B.** `--prepared` (ou `prepared` dans un fichier de configuration)
        passe en premier, puis `SOURCE_DATE_EPOCH`, puis l'horloge.

???+ question "Question 3 (O2) : Lequel de ces changements modifie la racine des identifiants de contenu d'une structure ?"
    **A.** Écrire du SDMX-JSON plutôt que du SDMX-ML.

    **B.** Une autre heure `--prepared`.

    **C.** Ajouter `--canonical`.

    **D.** Ajouter des libellés français.

    ??? success "Réponse"
        **D.** Un identifiant de contenu est l'empreinte du seul contenu des
        artefacts : ni le format, ni l'en-tête, ni la mise en forme du
        fichier. Les libellés français changent le contenu.

???+ question "Question 4 (O3) : Une ligne de `store history` se termine par `superseded` et une heure. Qu'est-ce que cela veut dire ?"
    **A.** La version a été supprimée du magasin.

    **B.** Un enregistrement plus récent a remplacé ce que l'on croyait ; la
    ligne reste comme trace de ce que l'on croyait jusque-là.

    **C.** La version a échoué à `store verify`.

    **D.** Le fichier SDMX de la version a été écrasé.

    ??? success "Réponse"
        **B.** Le magasin n'efface jamais un fait. Un enregistrement qui le
        contredit le marque comme remplacé, et enregistre de nouveau la partie
        qui reste vraie.

???+ question "Question 5 (O4) : Une nouvelle version ne change que `artefact_version`, de 1.0.0 à 1.1.0. Que liste `store diff` ?"
    **A.** Rien.

    **B.** `changed  context`

    **C.** Chaque artefact : chacun porte la version.

    **D.** `added` pour chaque liste de codes.

    ??? success "Réponse"
        **B.** La version est gardée dans `context`. Les listes de codes, le
        schéma de concepts et la DSD ont le même contenu, donc les mêmes
        empreintes, et n'apparaissent pas.

???+ question "Question 6 (O4) : Un vérificateur demande quelle structure vous avez publiée comme valide pour juin 2020, telle que vous la connaissiez en janvier 2021. Quelles options répondent ?"
    **A.** `--valid-at 2021-01-15 --known-at 2020-06-30`

    **B.** `--valid-at 2020-06-30 --known-at 2021-01-15`

    **C.** `--valid-from 2020-06-30`

    **D.** `--valid-at 2020-06-30` seule.

    ??? success "Réponse"
        **B.** `--valid-at` est le moment, dans le monde réel, auquel la
        version s'applique ; `--known-at` est le moment de ce que vous
        croyiez. Sans `--known-at`, `as-of` répond avec ce que vous croyez
        aujourd'hui, ce qui peut inclure des corrections faites plus tard.

???+ question "Question 7 (O5) : `store lineage ... --check LFS.xml` affiche `changed LFS.xml` et se termine avec le code 1. Qu'est-ce que cela vous apprend ?"
    **A.** Le magasin est abîmé.

    **B.** `LFS.xml` n'est pas le fichier à partir duquel la version a été
    faite : ses octets ont changé.

    **C.** `LFS.xml` n'était pas une entrée de la version.

    **D.** La version a été remplacée.

    ??? success "Réponse"
        **B.** La lignée garde l'empreinte de chaque fichier d'entrée. Un
        fichier qui n'était pas une entrée est signalé comme `not an input` ;
        un magasin abîmé, c'est ce que trouve `store verify`.

???+ question "Question 8 (O5) : Que vérifie `store verify` ?"
    **A.** Chaque version avec le schéma SDMX.

    **B.** Que chaque objet du magasin correspond encore à l'empreinte sous
    laquelle il est gardé.

    **C.** Que les fichiers d'entrée n'ont pas changé.

    **D.** Que le magasin correspond au registre.

    ??? success "Réponse"
        **B.** Il recalcule l'empreinte de chaque objet. Une modification sur
        le disque apparaît comme `changed:` suivi de l'empreinte, avec le code
        de sortie 1.

---

## Faites le point

- [ ] Je peux rendre une conversion reproductible avec `--prepared` ou
  `SOURCE_DATE_EPOCH`, et vérifier que deux exécutions donnent des octets
  identiques. (O1)
- [ ] Je peux écrire une sortie canonique avec `--canonical`, et obtenir des
  identifiants de contenu avec `result.content_ids()`. (O2)
- [ ] Je peux enregistrer des versions avec `store record` et lire
  l'historique avec `store history`. (O3)
- [ ] Je peux comparer deux versions avec `store diff`, et trouver la version
  valide à une date, telle que connue à une autre, avec `store as-of`. (O4)
- [ ] Je peux suivre une lignée avec `store lineage`, comparer des entrées
  avec `--check`, et vérifier le magasin avec `store verify`. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Montrez la seule ligne qui diffère.** Avant la section 1, assurez-vous
      que `SOURCE_DATE_EPOCH` n'est pas définie, convertissez `LFS.xml` deux
      fois sans `--prepared`, et comparez les fichiers (`diff` sous Linux et
      macOS, `fc` sous Windows). Les apprenants voient que seule la ligne
      `Prepared` diffère, et que l'ID du message, lui, ne change pas.
    - **Erreur fréquente :** les apprenants donnent la racine de la version à
      `store lineage`. Symptôme : `... is not a lineage node.` La racine de la
      lignée est sur la ligne `lineage` qu'affiche `record`.
    - **Erreur fréquente :** une faute de frappe dans `--db`. Seul `record`
      crée un magasin ; les autres commandes s'arrêtent avec
      `Error: Invalid value for '--db': File 'releses.db' does not exist.`
    - **Erreur fréquente :** `--valid-from` fixé au jour de l'enregistrement.
      Le magasin garde lui-même cette heure ; `--valid-from` est la période que
      décrit la structure.
    - **Discussion :** `CL_SEX` a le même identifiant de contenu dans l'enquête
      sur la population active et dans la version anglaise seulement de
      l'enquête 2025 (`5911274b...`) : un seul magasin la garde donc une seule
      fois. La version bilingue 1.0.1 ajoute les noms français : son `CL_SEX`
      a donc un autre identifiant. En SDMX, ce sont pourtant deux listes de
      codes, de deux agences. Demandez quand le partage du contenu
      est ce que vous voulez, et quand l'agence et la version comptent
      davantage.
    - **Activité d'approfondissement :** les plus rapides enregistrent la
      vague 2024 de `Survey_series.xml` sous son propre sujet, valide du
      2024-01-01 au 2025-01-01 avec `--valid-to`, et interrogent `as-of` sur
      une date de 2024 et une de 2025.
