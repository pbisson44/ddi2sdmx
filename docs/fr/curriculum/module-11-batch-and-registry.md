---
description: >-
  Module 11 du cours ddi2sdmx : lancer plusieurs conversions à la fois,
  calculer la version suivante d'une structure selon le versionnage
  sémantique SDMX, et la publier dans un Fusion Metadata Registry ou une
  .Stat Suite avec plan et apply.
---

# Module 11 : Plusieurs conversions, et la publication dans un registre

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Lancer une conversion par fichier de configuration avec
      `ddi2sdmx batch`, et choisir `--workers`, `--executor` et `--cache-dir`.
    - **O2.** Lire ce qu'affiche `batch`, trouver la configuration qui a
      échoué, et dire ce que le code de sortie apprend à un script.
    - **O3.** Dire si un changement apporté à une structure est majeur, mineur
      ou un correctif, et calculer la version suivante à partir de deux
      versions avec `snapshot`, `compare`, `level_of` et `bump`.
    - **O4.** Prévisualiser une publication dans FMR ou dans une .Stat Suite
      avec `ddi2sdmx plan`, et lire son rapport en texte ou en JSON.
    - **O5.** Publier avec `ddi2sdmx apply --yes`, avec les identifiants dans
      des variables d'environnement, et dire ce que `apply` refuse de faire.

**Prérequis :** [Module 10](module-10-store.md)

**Durée :** 45 min en autonomie / 60 min avec instructeur.

**Nouveau dans ce module :** `ddi2sdmx batch`, `--workers`, `--executor`,
`--cache-dir`, `ddi2sdmx.registry.diff` (`snapshot()`, `compare()`,
`level_of()`, `bump()`), `ddi2sdmx plan`, `ddi2sdmx apply`, `--registry`,
`--registry-type`, `--json`, `--yes`, `--action`, `--create-agency`,
`--submit-url`, `DDI2SDMX_REGISTRY_TOKEN`, `DDI2SDMX_REGISTRY_USER`,
`DDI2SDMX_REGISTRY_PASSWORD`

---

## 1. Une commande pour toutes les configurations

Depuis le [Module 5](module-05-languages-formats-config.md), chaque structure
que vous publiez a son propre fichier de configuration : un par enquête, un
par vague. Le jour de la publication, vous les lancez tous, et vous voulez voir
d'un coup d'œil lesquels ont fonctionné. `ddi2sdmx batch` prend les fichiers de
configuration et lance une conversion pour chacun, plusieurs à la fois.

Écrivez trois configurations : la version de cette année de l'enquête sur la
population active, et les deux vagues de `Survey_series.xml`, en anglais et en
français.

```toml title="lfs.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "LFS_DSD.xml"
```

```toml title="survey_2024.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2024"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX"]
validate = true
output_sdmx = "survey_2024_DSD.xml"
```

```toml title="survey_2025.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "survey_2025_DSD.xml"
```

Donnez les fichiers de configuration à `batch` :

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml
3 conversions (auto: processes).
ok      ...s  lfs.toml  LFS_DSD.xml
ok      ...s  survey_2024.toml  survey_2024_DSD.xml
ok      ...s  survey_2025.toml  survey_2025_DSD.xml
3 done, 0 failed.
```

- La première ligne dit combien de conversions sont lancées, et comment
  (section 2).
- Puis une ligne par configuration, **dans l'ordre où vous les avez données**,
  et non dans l'ordre où elles se sont terminées : `ok`, le temps qu'elle a
  pris (montré ici par `...s`, car il varie), la configuration et le fichier
  écrit.
- La dernière ligne compte les réussites et les échecs.

La première et la dernière ligne vont dans l'erreur standard, les lignes de
résultat dans la sortie standard : `ddi2sdmx batch ... > results.txt` ne garde
donc que les résultats. Il n'y a pas de résumé de conversion : chaque
configuration est lancée comme le ferait `convert --config`, avec ses propres
paramètres (`validate = true` compris), et affiche une ligne.

Chaque configuration a besoin de son propre `output_sdmx`, dans un dossier qui
existe déjà : deux configurations qui écrivent dans le même fichier s'écrasent
l'une l'autre.

---

## 2. Conversions en parallèle, processus et cache

Trois options règlent la façon dont les conversions sont lancées :

| Option | Ce qu'elle fait | Valeur par défaut |
| --- | --- | --- |
| `--workers N` | Le nombre de conversions lancées à la fois. | Le nombre de processeurs, et jamais plus que le nombre de configurations. |
| `--executor` | `process` : chaque conversion dans son propre processus. `thread` : toutes dans un seul processus. `auto` : des fils d'exécution sur un Python sans GIL (une version dite free-threaded), des processus sinon. | `auto` |
| `--cache-dir DIR` | Garde dans `DIR` chaque document DDI lu, et le réutilise tant que l'entrée ne change pas. | Pas de cache. |

Sur le Python habituel, `auto` veut dire des processus, et la première ligne
le dit : `(auto: processes)`. Le verrou global de Python (le GIL) ne laisse
qu'un seul fil à la fois exécuter du code Python ; ce sont donc des processus
séparés qui font tourner les conversions côte à côte.
Gardez `auto`, sauf si vous avez mesuré qu'un autre choix est plus rapide sur
vos fichiers.

La lecture du fichier DDI prend l'essentiel du temps d'une conversion. Avec
`--cache-dir`, chaque document lu est gardé sous une empreinte des octets de
l'entrée, des paramètres de lecture, des limites d'entrée et de la version de
`ddi2sdmx`. Changer les dimensions, le format ou les langues qui suivent la
première réutilise le document gardé ; changer la première langue, ou un seul
octet de l'entrée, fait relire le fichier. Sur la série de démonstration de
66 Mo, une conversion prend 0,2 s à partir du cache au lieu de 1,8 s.

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml \
    --workers 2 --cache-dir cache
3 conversions (auto: processes).
ok      ...s  lfs.toml  LFS_DSD.xml
ok      ...s  survey_2024.toml  survey_2024_DSD.xml
ok      ...s  survey_2025.toml  survey_2025_DSD.xml
3 done, 0 failed.
```

Comptez les documents du cache :

```python
from pathlib import Path

print(len(list(Path("cache").rglob("*.json"))))
```

Sortie attendue :

```text
2
```

Trois conversions, deux fichiers DDI : les deux vagues viennent du même
`Survey_series.xml` ; elles partagent donc une entrée du cache. Les fichiers du
cours sont petits, et les temps changent à peine ; sur une enquête de centaines
de mégaoctets, le cache épargne l'essentiel de l'exécution. Une entrée du cache
est reconstruite par les constructeurs du modèle lui-même, et n'est jamais
exécutée comme du code : un cache abîmé ou trafiqué ne peut donc rien exécuter.

Imposez les fils d'exécution, avec le même cache :

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml \
    --executor thread --cache-dir cache
3 conversions (threads).
...
3 done, 0 failed.
```

Le cache fonctionne aussi pour une seule conversion : `convert --cache-dir`, ou
`cache_dir` dans un fichier de configuration.
[Plusieurs conversions](../guide/batch.md) donne les détails, y compris sur le
Python sans GIL.

---

## 3. Quand une configuration échoue

Un collègue a déjà écrit la configuration de la vague de l'an prochain,
`pi-2026`. L'équipe de l'enquête ne l'a pas encore livrée :

```toml title="survey_2026.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2026"
agency = "EXAMPLE"
lang = ["en", "fr"]
dimensions = ["SEX", "REGION"]
validate = true
output_sdmx = "survey_2026_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx batch lfs.toml survey_2024.toml survey_2025.toml survey_2026.toml \
    --cache-dir cache
4 conversions (auto: processes).
ok      ...s  lfs.toml  LFS_DSD.xml
ok      ...s  survey_2024.toml  survey_2024_DSD.xml
ok      ...s  survey_2025.toml  survey_2025_DSD.xml
FAIL    ...s  survey_2026.toml  'pi-2026' is not a wave in this file. Use one of these IDs:
        pi-2024  Survey 2024
        pi-2025  Survey 2025
3 done, 1 failed.
```

Les trois autres conversions ont été lancées et ont écrit leurs fichiers : une
configuration qui échoue n'arrête pas les autres. La ligne `FAIL` montre la
première ligne de l'erreur ; la suite du message, ici la liste des vagues,
la suit, en retrait, dans l'erreur standard. Le code de sortie est 1 : un
script ou une tâche d'intégration continue voit donc que quelque chose a
échoué.

Deux sortes d'erreurs arrêtent `batch` avant qu'aucune conversion ne commence.
D'abord, une configuration qui ne peut pas être lue, comme une configuration
qui contient un paramètre mal orthographié (`language` au lieu de `lang`) :

```toml title="survey_fr.toml"
physical = "Survey_series.xml"
physical_instance = "pi-2025"
agency = "EXAMPLE"
language = ["fr", "en"]
output_sdmx = "survey_fr_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx batch lfs.toml survey_fr.toml
Unknown key(s) in survey_fr.toml: language. Allowed: physical, ...
```

Ensuite, une erreur dans la ligne de commande elle-même, comme un fichier de
configuration qui n'existe pas :

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx batch lfs.toml survey_2027.toml
Usage: ddi2sdmx batch [OPTIONS] CONFIGS...
Try 'ddi2sdmx batch --help' for help.

Error: Invalid value for 'CONFIGS...': File 'survey_2027.toml' does not exist.
```

| Ce qui s'est passé | Les conversions lancées | Code de sortie |
| --- | --- | --- |
| Chaque conversion a fonctionné | Toutes | 0 |
| Une conversion a échoué : mauvaise vague ou mauvaise dimension, validation échouée | Toutes les autres | 1 |
| Un fichier de configuration ne peut pas être lu : une erreur TOML, un paramètre inconnu | Aucune | 1 |
| Un fichier de configuration manque, ou une option est incorrecte (`--workers 0`) | Aucune | 2 |

Un code de sortie 1 ne vous dit pas de quel cas il s'agit : lisez la sortie.
[Codes de sortie](../reference/exit-codes.md) liste les codes de chaque
commande.

---

## 4. Quelle version vient ensuite

Une fois qu'une structure est dans un registre, d'autres s'appuient sur cette
version précise : le fichier d'un fournisseur de données nomme la version de
la DSD qu'il suit, et la requête d'un utilisateur la nomme aussi. Une version
publiée ne change donc jamais. Chaque changement reçoit un nouveau numéro de
version, `MAJOR.MINOR.PATCH`, et le versionnage sémantique SDMX dit quelle
partie augmente :

| Niveau | Quand | Exemple | 1.0.0 devient |
| --- | --- | --- | --- |
| **majeur** (`major`) | Une chose sur laquelle comptent les utilisateurs disparaît ou change de sens : un code, un concept ou une composante est retiré ; le rôle, la représentation ou la position d'une composante change ; une composante pointe vers un autre concept ; une dimension ou la dimension temporelle est ajoutée ; un Dataflow pointe vers une autre DSD. | Une variable passe d'attribut à dimension. | 2.0.0 |
| **mineur** (`minor`) | Une chose est ajoutée sans rien casser : un code, un concept, un attribut, un artefact entièrement nouveau ; un code change de place dans la hiérarchie. | Un Dataflow est ajouté. | 1.1.0 |
| **correctif** (`patch`) | Seuls des noms ou des descriptions changent. | Des noms français sont ajoutés. | 1.0.1 |

Le changement le plus grave fixe le niveau. `ddi2sdmx.registry.diff` applique
ces règles à deux messages de structure. Essayez-le sur deux vraies versions.

Supposons que le bureau ait publié l'an dernier la structure de l'enquête sur
la population active en version 1.0.0, sans le texte des questions. Sa
configuration a été gardée, ce qui permet de refaire cette version :

```toml title="lfs_published.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
dataflow = true
validate = true
output_sdmx = "LFS_published.xml"
```

```console
$ ddi2sdmx convert --config lfs_published.toml
SDMX validation passed.
...
Questions linked: 0
```

La version de cette année est `lfs.toml`, qui ajoute le texte des questions, et
que `batch` a écrite dans `LFS_DSD.xml`. `snapshot()` lit chaque fichier, en
SDMX-ML 3.0 ou 2.1, et en tire ses artefacts :

```python
from pathlib import Path

from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

published = snapshot(Path("LFS_published.xml").read_bytes())
upcoming = snapshot(Path("LFS_DSD.xml").read_bytes())
for artefact in upcoming.artefacts.values():
    print(artefact)
```

Sortie attendue :

```text
Codelist IE_CSO:CL_EMPLOYMENT_STATUS(1.0.0)
Codelist IE_CSO:CL_SEX(1.0.0)
Codelist IE_CSO:CL_REGION(1.0.0)
Codelist IE_CSO:CL_EDUCATION_LEVEL(1.0.0)
ConceptScheme IE_CSO:CS_LFS(1.0.0)
DataStructure IE_CSO:LFS(1.0.0)
Dataflow IE_CSO:DF_LFS(1.0.0)
```

`compare()` liste ce qui a changé de l'ancienne version à la nouvelle, du plus
grave au moins grave ; `level_of()` donne le niveau le plus élevé, et `bump()`
augmente l'ancienne version de ce niveau :

```python
changes = compare(published, upcoming)
for change in changes:
    print(change)
level = level_of(changes)
print(level, bump("1.0.0", level))
```

Sortie attendue :

```text
patch  ConceptScheme IE_CSO:CS_LFS: concept 'AGE': name or description changed
patch  ConceptScheme IE_CSO:CS_LFS: concept 'EMPLOYMENT_STATUS': name or description changed
patch  ConceptScheme IE_CSO:CS_LFS: concept 'SEX': name or description changed
patch 1.0.1
```

Le texte des questions est allé dans les descriptions de trois concepts
([Module 4](module-04-first-conversion.md)) : des descriptions seulement, donc
un correctif, et la version suivante est 1.0.1. Les deux fichiers portent la
version 1.0.0, et cela ne compte pas : les artefacts sont appariés par type,
agence et ID, sans tenir compte de la version. `compare()` ne regarde que ce
qui est dans la nouvelle version : `ddi2sdmx` publie, il ne supprime jamais.

Supposez maintenant que le bureau ajoute aussi la situation d'emploi à la clé :

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

settings = load_config("lfs.toml")
settings["dimensions"] = ["SEX", "REGION", "EMPLOYMENT_STATUS"]
settings["output_sdmx"] = None  # garder le résultat en mémoire
wider = snapshot(convert(**settings).sdmx_bytes)
changes = compare(published, wider)
for change in changes:
    print(change)
print(level_of(changes), bump("1.0.0", level_of(changes)))
```

Sortie attendue :

```text
major  DataStructure IE_CSO:LFS: 'EMPLOYMENT_STATUS' became a dimension (was an attribute)
major  DataStructure IE_CSO:LFS: dimension 'REGION' moved to position 3 (was 2)
major  DataStructure IE_CSO:LFS: dimension 'SEX' moved to position 2 (was 1)
...
major 2.0.0
```

`EMPLOYMENT_STATUS` était un attribut et devient une dimension : la clé de
chaque série change, et chaque fichier de données doit changer avec elle. Les
dimensions gardent l'ordre des variables dans le fichier DDI : la nouvelle
vient donc en premier et déplace les deux autres. Les trois correctifs
suivent, coupés ici. La version suivante est 2.0.0, le numéro que le Module 10
a donné au même changement. Laissez le programme calculer le numéro : il lit
chaque changement, et un changement facile à manquer à la main, comme une
dimension qui se déplace, compte quand même.

`bump()` seul :

```python
print(bump("1.2.3", "major"), bump("1.2.3", "minor"), bump("1.2.3", "patch"))
print(bump("1.0", "patch"), bump("1.2.3", "none"))
```

Sortie attendue :

```text
2.0.0 1.3.0 1.2.4
1.0.1 1.2.3
```

Une version SDMX 2.1 en deux parties, comme `1.0`, est lue comme `1.0.0`, et
`none` garde la version. La [référence du registre](../reference/api/registry.md)
documente ces fonctions.

---

## 5. Prévisualisez une publication avec `plan`

`plan` fait ce qu'a fait la section 4, mais avec le registre lui-même. Il
convertit avec la configuration (sans écrire de fichier), demande au registre
sa dernière version de la même DSD, avec les listes de codes et les concepts
qu'elle utilise et les Dataflows qui l'utilisent, compare les deux et propose
la version suivante. Il ne fait que lire : il n'envoie rien.

Il parle à deux sortes de registres :

| `--registry-type` | Registre | `--registry` : son URL de base SDMX REST |
| --- | --- | --- |
| `fmr` | Fusion Metadata Registry | `https://host/ws/public/sdmxapi/rest` |
| `dotstat` | .Stat Suite, par son service web NSI | `https://host/rest` |

`plan` et `apply` ont besoin de l'extra `registry` :

<!-- docs-test: skip installs a package -->

```bash
pip install "ddi2sdmx[registry]"
```

Les commandes des sections 5 à 7 ont besoin d'un registre. Les tests qui
vérifient ce cours les lancent sur un registre d'essai, aux adresses
`fmr.example.org` et `nsi.example.org` ; utilisez celles de votre bureau. D'abord, un registre qui n'a pas encore
l'enquête sur la population active :

```console
$ ddi2sdmx plan --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (not in the registry yet)
Changes  : new DSD; publish as 1.0.0.
```

Une première publication prend l'`artefact_version` de la configuration, 1.0.0
par défaut. Voici maintenant un registre qui contient la version 1.0.0 de la
section 4 :

<!-- docs-test: registry LFS_published.xml -->

```console
$ ddi2sdmx plan --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
Changes  : 3 (patch)
  patch  ConceptScheme IE_CSO:CS_LFS: concept 'AGE': name or description changed
  patch  ConceptScheme IE_CSO:CS_LFS: concept 'EMPLOYMENT_STATUS': name or description changed
  patch  ConceptScheme IE_CSO:CS_LFS: concept 'SEX': name or description changed
Version  : 1.0.0 -> 1.0.1
```

Ce sont les trois mêmes changements qu'à la section 4. `plan` demande du
SDMX-ML 2.1, que les deux sortes de registres servent, et compare le contenu,
pas le format. La version proposée est la version du registre augmentée du
niveau : l'`artefact_version` de la configuration ne compte que pour une
première publication ; vous ne modifiez donc pas la configuration avant chaque
version. Quand le registre a déjà le même contenu, `plan` affiche
`Changes  : none; nothing to publish.`

Pour un script, `--json` affiche le même plan en JSON :

```console
$ ddi2sdmx plan --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --json
{
  "registry": "fmr https://fmr.example.org/ws/public/sdmxapi/rest",
  "dsd": "IE_CSO:LFS",
  "remote_version": "1.0.0",
  "level": "patch",
  "proposed_version": "1.0.1",
  "changes": [
    {
      "level": "patch",
      "artefact": "ConceptScheme IE_CSO:CS_LFS",
      "what": "concept 'AGE': name or description changed"
    },
    ...
  ]
}
```

`remote_version` vaut `null` pour une première publication, et `level` vaut
alors `new`. Une chaîne de publication peut s'arrêter sur `major` et demander
à une personne de vérifier.

Pour une .Stat Suite, changez le type et l'URL ; le rapport est le même :

```console
$ ddi2sdmx plan --config lfs.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest
Registry : dotstat https://nsi.example.org/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
Changes  : 3 (patch)
...
Version  : 1.0.0 -> 1.0.1
```

Un registre répond « introuvable » (not found) quand il n'a pas la DSD. Une
URL fausse reçoit d'habitude « introuvable » elle aussi, mais sous forme de
page Web : `plan` et `apply` s'arrêtent alors avec
`... answered 404 with a web page, not an SDMX answer: check --registry`. Une
URL qui atteint un service SDMX, mais pas le bon, donne simplement
`not in the registry yet`. Si `plan` dit cela pour une structure que vous savez
publiée, vérifiez d'abord `--registry`.
[Publier dans un registre](../guide/registries.md) en dit plus.

---

## 6. Les identifiants viennent de l'environnement

Lire un registre est souvent ouvert à tous ; publier demande un compte.
`ddi2sdmx` lit les identifiants dans des variables d'environnement, et nulle
part ailleurs :

| Variable | Ce qu'elle contient | Pour |
| --- | --- | --- |
| `DDI2SDMX_REGISTRY_TOKEN` | Un jeton porteur. Quand elle est définie, elle l'emporte sur un utilisateur et un mot de passe. | .Stat Suite (un jeton de son Keycloak), ou FMR |
| `DDI2SDMX_REGISTRY_USER` et `DDI2SDMX_REGISTRY_PASSWORD` | Un nom d'utilisateur et un mot de passe. | FMR |

Pourquoi pas dans le fichier de configuration, ou en ligne de commande ?

- Un fichier de configuration est fait pour être partagé et gardé sous
  contrôle de version (modules 5 et 10). Un jeton qu'il contient va partout
  où va le fichier, et reste dans l'historique Git après que vous l'avez
  supprimé.
- Une ligne de commande est gardée dans l'historique de votre shell et,
  pendant que la commande tourne, les autres utilisateurs de la machine
  peuvent la lire dans la liste des processus.
- Une variable d'environnement ne vit que dans votre session, et un système
  d'intégration continue peut la remplir à partir de ses secrets.

Il n'y a donc pour eux ni option ni paramètre :

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx apply --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --password secret
Usage: ddi2sdmx apply [OPTIONS]
Try 'ddi2sdmx apply --help' for help.

Error: No such option '--password'.
```

Dans un fichier de configuration, `password` est un paramètre inconnu et
arrête la conversion, comme `language` à la section 3.

Définissez-les dans le terminal d'où vous publiez. `read -rs` demande le mot
de passe sans l'afficher, et le garde hors de l'historique du shell :

<!-- docs-test: skip reads a password from the keyboard -->
<!-- docs-test: env DDI2SDMX_REGISTRY_USER=publisher -->
<!-- docs-test: env DDI2SDMX_REGISTRY_PASSWORD=example -->

```bash
export DDI2SDMX_REGISTRY_USER=publisher
read -rs DDI2SDMX_REGISTRY_PASSWORD   # tapez le mot de passe, puis Entrée
export DDI2SDMX_REGISTRY_PASSWORD
```

Sous Windows, dans PowerShell 7.1 ou plus récent, définissez l'utilisateur avec
`$env:DDI2SDMX_REGISTRY_USER = "publisher"` et demandez le mot de passe avec
`$env:DDI2SDMX_REGISTRY_PASSWORD = Read-Host -MaskInput "Password"`.

Les identifiants sont envoyés avec chaque requête, y compris les lectures de
`plan` : `plan` fonctionne donc aussi avec un registre dont les lectures
demandent un compte. `ddi2sdmx` ne les affiche jamais. Quand vous avez
terminé, retirez-les avec `unset DDI2SDMX_REGISTRY_PASSWORD`, ou fermez le
terminal.

---

## 7. Publiez avec `apply`

`apply` fait le plan, puis convertit de nouveau avec la version proposée, dans
le format qu'accepte le registre (SDMX-ML 3.0 pour FMR, SDMX-ML 2.1 pour la
.Stat Suite), et valide le résultat. Sans `--yes`, il s'arrête là et vous dit
ce qu'il enverrait :

```console
$ ddi2sdmx apply --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
Changes  : 3 (patch)
...
Version  : 1.0.0 -> 1.0.1

Nothing sent. Run again with --yes to submit 8003 bytes to https://fmr.example.org/ws/secure/sdmxapi/rest.
```

Sur FMR, les structures sont envoyées à l'adresse sécurisée : `/ws/secure/` au
lieu de `/ws/public/`. Si votre registre les reçoit ailleurs, donnez
`--submit-url`. Sans `--yes`, `apply` n'écrit rien. Pour lire le message
avant de l'envoyer, convertissez-le vous-même avec la version proposée :
`ddi2sdmx convert --config lfs.toml --artefact-version 1.0.1`. Avec `--yes`,
`apply` écrit le message envoyé dans l'`output_sdmx` de la configuration.

Une fois les identifiants définis, ajoutez `--yes` :

```console
$ ddi2sdmx apply --config lfs.toml --registry-type fmr \
    --registry https://fmr.example.org/ws/public/sdmxapi/rest --yes
Registry : fmr https://fmr.example.org/ws/public/sdmxapi/rest
DSD      : IE_CSO:LFS (registry has 1.0.0)
...
Version  : 1.0.0 -> 1.0.1
  Success urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EMPLOYMENT_STATUS(1.0.1)
  ...
  Success urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IE_CSO:DF_LFS(1.0.1)
Published IE_CSO:LFS 1.0.1 to https://fmr.example.org/ws/secure/sdmxapi/rest.
```

Les lignes `Success` sont la réponse du registre lui-même, ici une par
artefact ; leur formulation dépend du registre. Chaque artefact est envoyé en
1.0.1, les listes de codes inchangées aussi : une publication, une version. Si
le registre refuse quelque chose, ses lignes `Failure` ou `Error` sont
affichées, puis `The registry did not accept everything`, et le code de sortie
est 1.

Sur FMR, `--action` choisit l'action d'import. La valeur par défaut, `auto`,
utilise `Append` pour une DSD que le registre n'a pas encore, et `Replace` pour
une nouvelle version d'une DSD qu'il a : FMR refuse `Append` pour une nouvelle
version d'un artefact qu'il détient, et `Replace` ajoute la nouvelle version en
gardant les anciennes. `--action Append`, `Merge` ou `Replace` en impose une.

Une .Stat Suite reçoit du SDMX-ML 2.1 à `{registry}/structure`, avec un jeton :

```console
$ ddi2sdmx apply --config lfs.toml --registry-type dotstat \
    --registry https://nsi.example.org/rest --yes
Registry : dotstat https://nsi.example.org/rest
...
Version  : 1.0.0 -> 1.0.1
...
Published IE_CSO:LFS 1.0.1 to https://nsi.example.org/rest/structure.
```

`apply` refuse d'envoyer dans quatre cas. Dans les trois premiers, il affiche
pourquoi et se termine avec le code 1 ; dans le dernier, il n'y a rien à
faire, et il se termine avec le code 0.

| Cas | Ce qu'affiche `apply` |
| --- | --- |
| Pas d'identifiants dans l'environnement | `No registry credentials: set DDI2SDMX_REGISTRY_TOKEN, or DDI2SDMX_REGISTRY_USER and DDI2SDMX_REGISTRY_PASSWORD.` |
| FMR ne connaît pas l'agence | `The registry has no agency IE_CSO. Ask its administrator to add it, or pass --create-agency to add it to the registry's agency scheme (SDMX:AGENCIES).` |
| Le registre a déjà un autre contenu à la version qu'il publierait, laissé par un téléversement manuel, par exemple | `The registry already has different content at these versions, and sending would overwrite it: ConceptScheme IE_CSO:CS_LFS(1.0.1). Remove or rename them in the registry, then run apply again.` |
| Le registre a déjà le même contenu | Le plan, qui se termine par `Changes  : none; nothing to publish.` |

Pour le troisième cas, `apply` demande au registre chaque artefact à la
version qu'il s'apprête à publier : une version publiée n'est jamais écrasée.
Les trois premières vérifications se font avec ou sans `--yes` : une
exécution sans `--yes` qui se termine par `Nothing sent` ne s'arrêtera donc
sur aucune d'elles une fois que vous ajoutez `--yes`. `--create-agency`
ajoute d'abord une agence manquante au schéma d'agences de FMR, en gardant
les autres agences, et le dit :
`Added agency IE_CSO to the registry's agency scheme (SDMX:AGENCIES).`
Sans `--yes`, il dit plutôt `It would first add agency IE_CSO …`. Demandez à
l'administrateur de votre registre avant de l'utiliser.

Avec `--metadata`, `plan` et `apply` publient aussi la documentation d'étude
en métadonnées de référence
([Écrire des métadonnées de référence](../guide/reference-metadata.md)) :
la structure de métadonnées `DDI_C_MSD` une fois, puis le rapport de chaque
diffusion. `plan --metadata` ajoute une ligne par artefact et une pour le
rapport. `apply --metadata` liste ses requêtes dans l'ordre, et s'arrête à
la première que le registre refuse. Sur une suite .Stat, le rapport passe
par son service Transfer : `apply` demande donc aussi `--transfer-url` et
`--dataspace`.
[Publier dans un registre](../guide/registries.md#publier-aussi-les-métadonnées-de-référence)
donne le détail.

---

## Exercices

!!! example "Scénario"
    Vous publiez l'enquête 2025 (agence `EXAMPLE`) dans le Fusion Metadata
    Registry de votre bureau et dans sa .Stat Suite. La version 1.0.0, en
    anglais et sans Dataflow, est déjà dans les deux. Les traducteurs ont
    livré les libellés français, et la .Stat Suite a besoin d'un Dataflow. Un
    collègue a aussi préparé une configuration pour le tableau de l'emploi de
    l'enquête sur la population active.

**Exercice 1 (O1, O2).** Écrivez `survey_en.toml` (la vague 2025, `EXAMPLE`,
l'anglais, les dimensions `SEX` et `REGION`, validée, sortie `survey_en.xml`)
et `survey_bi.toml` (la même chose en anglais et en français, avec un
Dataflow, sortie `survey_bi.xml`). La configuration de votre collègue est
ci-dessous. Lancez les trois, deux à la fois, avec un cache dans `cache`.
Quelle configuration a échoué, pourquoi, et quel code de sortie `batch`
a-t-il renvoyé ? Corrigez-la et relancez les trois.

```toml title="lfs_emp.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "EMPLOYMNET_STATUS"]
validate = true
output_sdmx = "lfs_emp.xml"
```

??? success "Réponse"
    ```toml title="survey_en.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    lang = ["en"]
    dimensions = ["SEX", "REGION"]
    validate = true
    output_sdmx = "survey_en.xml"
    ```

    ```toml title="survey_bi.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    lang = ["en", "fr"]
    dimensions = ["SEX", "REGION"]
    dataflow = true
    validate = true
    output_sdmx = "survey_bi.xml"
    ```

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx batch survey_en.toml survey_bi.toml lfs_emp.toml \
        --workers 2 --cache-dir cache
    3 conversions (auto: processes).
    ok      ...s  survey_en.toml  survey_en.xml
    ok      ...s  survey_bi.toml  survey_bi.xml
    FAIL    ...s  lfs_emp.toml  Unknown dimension variable(s): EMPLOYMNET_STATUS. Use the DDI-L variable names.
    2 done, 1 failed.
    ```

    `lfs_emp.toml` a échoué : `EMPLOYMNET_STATUS` est une faute de frappe pour
    `EMPLOYMENT_STATUS`. Les deux configurations de l'enquête ont quand même
    été lancées et ont écrit leurs fichiers, et le code de sortie est 1.
    Corrigez la dimension :

    ```toml title="lfs_emp.toml"
    physical = "LFS.xml"
    agency = "IE_CSO"
    dimensions = ["SEX", "EMPLOYMENT_STATUS"]
    validate = true
    output_sdmx = "lfs_emp.xml"
    ```

    ```console
    $ ddi2sdmx batch survey_en.toml survey_bi.toml lfs_emp.toml \
        --workers 2 --cache-dir cache
    3 conversions (auto: processes).
    ok      ...s  survey_en.toml  survey_en.xml
    ok      ...s  survey_bi.toml  survey_bi.xml
    ok      ...s  lfs_emp.toml  lfs_emp.xml
    3 done, 0 failed.
    ```

**Exercice 2 (O3).** `survey_en.xml` est ce que le registre contient en
version 1.0.0, et `survey_bi.xml` est la nouvelle version. En Python, comptez
les changements de chaque niveau, et calculez la version suivante. Quel
changement, à lui seul, en fait plus qu'un correctif ?

??? success "Réponse"
    ```python
    from collections import Counter
    from pathlib import Path

    from ddi2sdmx.registry.diff import bump, compare, level_of, snapshot

    changes = compare(
        snapshot(Path("survey_en.xml").read_bytes()),
        snapshot(Path("survey_bi.xml").read_bytes()),
    )
    print(Counter(change.level for change in changes))
    print(changes[0])
    print(bump("1.0.0", level_of(changes)))
    ```

    Sortie attendue :

    ```text
    Counter({'patch': 11, 'minor': 1})
    minor  Dataflow EXAMPLE:DF_SURVEY_2025: new artefact
    1.1.0
    ```

    Les onze correctifs sont les noms français des listes de codes, des codes,
    des concepts et de la DSD. Le nouveau Dataflow est un artefact entièrement
    nouveau : un changement mineur. Le changement le plus grave fixe le
    niveau ; la version suivante est donc 1.1.0. Sans le Dataflow, ce serait
    1.0.1.

**Exercice 3 (O4).** Écrivez la commande qui montre, en JSON, ce que
changerait la publication de `survey_bi.toml` dans le FMR à l'adresse
`https://fmr.example.org/ws/public/sdmxapi/rest`. Quels champs donnent le
niveau et la version à publier, et pourquoi n'est-ce pas la version de
`survey_bi.toml` ?

??? success "Réponse"
    <!-- docs-test: registry survey_en.xml -->

    ```console
    $ ddi2sdmx plan --config survey_bi.toml --registry-type fmr \
        --registry https://fmr.example.org/ws/public/sdmxapi/rest --json
    {
      "registry": "fmr https://fmr.example.org/ws/public/sdmxapi/rest",
      "dsd": "EXAMPLE:SURVEY_2025",
      "remote_version": "1.0.0",
      "level": "minor",
      "proposed_version": "1.1.0",
      "changes": [
        {
          "level": "minor",
          "artefact": "Dataflow EXAMPLE:DF_SURVEY_2025",
          "what": "new artefact"
        },
        ...
      ]
    }
    ```

    `level` vaut `minor` et `proposed_version` vaut `1.1.0`, comme à
    l'exercice 2, mais par rapport à ce que le registre contient vraiment.
    `survey_bi.toml` ne donne pas de version : son `artefact_version` est donc
    1.0.0, ce qui ne compte que pour une première publication. Ici, le
    registre a la DSD : `plan` augmente donc la version du registre,
    `remote_version`.

**Exercice 4 (O5).** Publiez `survey_bi.toml` dans la .Stat Suite à l'adresse
`https://nsi.example.org/rest`. Vous avez un jeton de son Keycloak. Écrivez
les commandes, de la définition du jeton jusqu'à la publication, de sorte que
le jeton ne soit jamais écrit dans un fichier ni sur une ligne de commande.
Quel format `apply` envoie-t-il, et à quelle adresse ?

??? success "Réponse"
    <!-- docs-test: skip reads a token from the keyboard -->
    <!-- docs-test: env DDI2SDMX_REGISTRY_TOKEN=example -->

    ```bash
    read -rs DDI2SDMX_REGISTRY_TOKEN   # collez le jeton, puis Entrée
    export DDI2SDMX_REGISTRY_TOKEN
    ```

    D'abord sans `--yes`, pour voir ce qui serait envoyé :

    ```console
    $ ddi2sdmx apply --config survey_bi.toml --registry-type dotstat \
        --registry https://nsi.example.org/rest
    Registry : dotstat https://nsi.example.org/rest
    DSD      : EXAMPLE:SURVEY_2025 (registry has 1.0.0)
    Changes  : 12 (minor)
      minor  Dataflow EXAMPLE:DF_SURVEY_2025: new artefact
    ...
    Version  : 1.0.0 -> 1.1.0

    Nothing sent. Run again with --yes to submit 5014 bytes to https://nsi.example.org/rest/structure.
    ```

    Puis pour de vrai, et retirez le jeton :

    ```console
    $ ddi2sdmx apply --config survey_bi.toml --registry-type dotstat \
        --registry https://nsi.example.org/rest --yes
    ...
    Version  : 1.0.0 -> 1.1.0
    ...
    Published EXAMPLE:SURVEY_2025 1.1.0 to https://nsi.example.org/rest/structure.
    ```

    ```bash
    unset DDI2SDMX_REGISTRY_TOKEN
    ```

    Pour une .Stat Suite, `apply` envoie du SDMX-ML 2.1, le format qu'accepte
    son service web NSI, à `https://nsi.example.org/rest/structure`. Le jeton
    a été saisi en réponse à `read` : il n'est donc dans aucun fichier, sur
    aucune ligne de commande, ni dans l'historique du shell.

---

## Quiz

???+ question "Question 1 (O1) : Vous lancez `ddi2sdmx batch` avec `--executor auto` sur le Python habituel, qui a le GIL. Comment les conversions sont-elles lancées ?"
    **A.** L'une après l'autre, dans un seul fil d'exécution.

    **B.** Dans des fils d'exécution, dans un seul processus.

    **C.** Dans des processus séparés, côte à côte.

    **D.** Cela dépend de `--cache-dir`.

    ??? success "Réponse"
        **C.** `auto` n'utilise des fils d'exécution que sur un Python sans
        GIL. Avec le GIL, un seul fil à la fois exécute du code Python :
        `batch` utilise donc des processus.

???+ question "Question 2 (O1) : Avec `--cache-dir cache`, quel changement fait relire le fichier DDI à la conversion suivante ?"
    **A.** Une autre `--dimension`.

    **B.** `--lang en --lang fr` au lieu de `--lang en`.

    **C.** `--format sdmx-json-2.0`.

    **D.** Un libellé corrigé dans le fichier DDI.

    ??? success "Réponse"
        **D.** La clé du cache est une empreinte des octets de l'entrée, avec
        les paramètres de lecture, les limites et la version de `ddi2sdmx`.
        Les dimensions, le format et une deuxième langue ne changent pas ce
        qui est lu. Changer la première langue ferait aussi relire le fichier.

???+ question "Question 3 (O2) : Vous lancez `batch` sur quatre configurations, et la deuxième nomme une vague qui n'est pas dans son fichier. Que se passe-t-il ?"
    **A.** `batch` s'arrête à la deuxième configuration ; la troisième et la
    quatrième ne sont pas lancées.

    **B.** Les trois autres sont lancées et écrivent leurs fichiers ; la
    deuxième ligne dit `FAIL` ; le code de sortie est 1.

    **C.** Les quatre sont lancées, et le code de sortie est 0, car trois ont
    fonctionné.

    **D.** Rien n'est lancé, et le code de sortie est 2.

    ??? success "Réponse"
        **B.** Une conversion qui échoue n'arrête pas les autres, et les
        résultats sont affichés dans l'ordre donné. Le moindre échec donne le
        code de sortie 1.

???+ question "Question 4 (O2) : `ddi2sdmx batch a.toml b.toml` se termine avec le code 2 et ne convertit rien. Quelle est la cause probable ?"
    **A.** `b.toml` nomme une dimension inconnue.

    **B.** `b.toml` n'existe pas.

    **C.** `b.toml` contient un paramètre mal orthographié.

    **D.** La validation a échoué pour `a.toml`.

    ??? success "Réponse"
        **B.** Le code de sortie 2 veut dire que la ligne de commande elle-même
        était incorrecte, par exemple parce qu'un fichier de configuration
        n'existe pas. Un paramètre mal orthographié arrête aussi tout, mais
        avec le code 1 ; une dimension inconnue ou une validation échouée ne
        fait échouer qu'une seule conversion.

???+ question "Question 5 (O3) : Le registre a une DSD en version 2.3.1. Votre nouvelle version retire un code d'une liste de codes et ajoute des noms français. Quelle version publiez-vous ?"
    **A.** 2.3.2

    **B.** 2.4.0

    **C.** 3.0.0

    **D.** 2.3.1, la même : aucune dimension n'a changé.

    ??? success "Réponse"
        **C.** Retirer un code est un changement majeur : les données qui
        l'utilisent ne sont plus valides. Le changement le plus grave fixe le
        niveau, et un changement majeur donne 3.0.0.

???+ question "Question 6 (O3) : Que fait `compare(old, new)` d'un Dataflow qui est dans `old` et pas dans `new` ?"
    **A.** Il le signale comme un changement majeur : retiré.

    **B.** Il l'ignore : seuls les artefacts de `new` sont comparés.

    **C.** Il le signale comme un changement mineur.

    **D.** Il lève une erreur.

    ??? success "Réponse"
        **B.** `ddi2sdmx` publie et ne supprime jamais : seul ce qui est dans
        la nouvelle version est comparé avec le registre.

???+ question "Question 7 (O4) : Qu'est-ce que `ddi2sdmx plan` envoie au registre ?"
    **A.** La nouvelle structure, marquée comme brouillon.

    **B.** Rien : il lit la dernière version du registre et compare.

    **C.** La nouvelle structure, que le registre garde sans la publier.

    **D.** Seulement les artefacts modifiés.

    ??? success "Réponse"
        **B.** `plan` ne fait que lire. C'est `apply` qui envoie, et seulement
        avec `--yes`.

???+ question "Question 8 (O4) : `plan` dit `not in the registry yet` pour une structure que vous avez publiée le mois dernier. Que vérifiez-vous d'abord ?"
    **A.** L'URL de `--registry`.

    **B.** L'`artefact_version` de la configuration.

    **C.** Le cache.

    **D.** Vos identifiants.

    ??? success "Réponse"
        **A.** Le registre répond « introuvable » pour une DSD qu'il n'a pas.
        Un chemin faux qui répond par une page Web arrête `plan` avec
        `check --registry`, mais un chemin qui atteint un autre service SDMX,
        ou le mauvais registre, ressemble en tout point à une DSD absente.
        `artefact_version` ne joue aucun rôle dans la recherche, qui utilise
        l'agence et l'ID de la DSD.

???+ question "Question 9 (O5) : Où donnez-vous le mot de passe FMR à `apply` ?"
    **A.** Dans le fichier de configuration, comme `password`.

    **B.** En ligne de commande, avec `--password`.

    **C.** Dans les variables d'environnement `DDI2SDMX_REGISTRY_USER` et
    `DDI2SDMX_REGISTRY_PASSWORD`.

    **D.** Dans l'URL du registre, sous la forme `https://user:password@host/...`.

    ??? success "Réponse"
        **C.** Les identifiants ne viennent que de l'environnement. Un fichier
        de configuration est partagé et gardé sous contrôle de version ; une
        ligne de commande, URL comprise, est gardée dans l'historique du shell
        et visible dans la liste des processus. Il n'y a ni paramètre
        `password` ni option `--password`.

???+ question "Question 10 (O5) : `apply --yes` s'arrête avec `The registry already has different content at these versions`. Que s'est-il passé ?"
    **A.** Vos identifiants ont été refusés.

    **B.** Le registre contient déjà un artefact à la version que `apply` a
    proposée, avec un autre contenu, et `apply` ne l'écrasera pas.

    **C.** La structure n'a aucun changement.

    **D.** Le registre ne connaît pas votre agence.

    ??? success "Réponse"
        **B.** Une version publiée ne change jamais. Retirez ou renommez dans le
        registre l'artefact que nomme le message, puis relancez `apply`.

---

## Faites le point

- [ ] Je peux lancer une conversion par fichier de configuration avec
  `ddi2sdmx batch`, et choisir `--workers`, `--executor` et `--cache-dir`. (O1)
- [ ] Je peux lire ce qu'affiche `batch`, trouver la configuration qui a
  échoué, et dire ce que veut dire le code de sortie. (O2)
- [ ] Je peux dire si un changement est majeur, mineur ou un correctif, et
  calculer la version suivante avec `snapshot`, `compare`, `level_of` et
  `bump`. (O3)
- [ ] Je peux prévisualiser une publication dans FMR ou dans une .Stat Suite
  avec `plan`, en texte ou en JSON. (O4)
- [ ] Je peux publier avec `apply --yes`, avec les identifiants dans des
  variables d'environnement, et dire ce que `apply` refuse de faire. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Utilisez un registre d'essai.** Ne faites jamais la démonstration de
      `apply --yes` sur le registre de production. Si votre bureau n'a pas
      d'instance d'essai de FMR ou de .Stat Suite, présentez les sections 5 à
      7 à partir de la sortie enregistrée sur cette page, et consacrez ce
      temps à la section 4, qui fonctionne hors ligne et donne les mêmes
      versions.
    - **Montrez l'ordre.** À la section 1, faites remarquer que les lignes de
      résultat viennent dans l'ordre des configurations sur la ligne de
      commande, et non dans l'ordre où elles se sont terminées. Les apprenants
      qui redirigent la sortie vers un fichier peuvent compter sur cet ordre.
    - **Erreur fréquente :** deux configurations avec le même `output_sdmx`.
      Les deux lignes disent `ok`, et la dernière à se terminer l'emporte.
      Donnez à chaque configuration son propre fichier de sortie, dans un
      dossier qui existe.
    - **Erreur fréquente :** `--registry` réglé sur l'adresse de la page Web
      du registre, ou sans le `/rest` final. Symptôme : `plan` s'arrête avec
      `answered 404 with a web page, not an SDMX answer: check --registry`.
      Quand l'URL fausse atteint quand même un service SDMX, `plan` dit plutôt
      `not in the registry yet`, et sur FMR, `apply` dit ensuite que le
      registre n'a pas l'agence. Utilisez l'URL de base SDMX REST du tableau
      de la section 5.
    - **Erreur fréquente :** `--registry-type FMR` en majuscules. Symptôme :
      le code de sortie 2 et `'FMR' is not one of 'fmr', 'dotstat'`.
    - **Erreur fréquente :** `export DDI2SDMX_REGISTRY_PASSWORD=...` tapé en
      entier. Cela fonctionne, mais le mot de passe est maintenant dans
      l'historique du shell. Montrez `read -rs` et, en intégration continue,
      les variables secrètes de la tâche.
    - **Discussion :** le Module 10 a numéroté 2.0.0 la version qui ajoute une
      dimension, et la section 4 montre que les règles sont d'accord.
      Demandez ce que verrait un fournisseur de données qui envoie des
      fichiers conformes à 1.0.0 si cette version avait été numérotée 1.1.0,
      et pourquoi un numéro majeur l'avertit.
    - **Activité d'approfondissement :** les plus rapides qui ont un registre
      d'essai écrivent un court script Python qui appelle
      `ddi2sdmx.registry.plan()` pour chaque configuration (avec
      `make_registry()` et `load_config()`), et qui s'arrête avec un message
      quand le `level` d'un plan est `major`. La
      [référence du registre](../reference/api/registry.md) documente
      `plan()` et `make_registry()`.
