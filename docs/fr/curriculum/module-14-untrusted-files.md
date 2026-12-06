---
description: >-
  Module 14 du cours ddi2sdmx : ce que fait ddi2sdmx d'un fichier DDI auquel
  il ne peut pas se fier, comment régler ses limites d'entrée et son bac à
  sable, comment vérifier un fichier avec le schéma DDI, et quels codes de
  sortie un script doit vérifier.
---

# Module 14 : Les fichiers que vous n'avez pas écrits

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Dire ce que `ddi2sdmx` fait toujours du XML qu'il lit, et
      montrer qu'un fichier avec une entité externe ou une bombe d'entités
      est refusé sans dégât.
    - **O2.** Fixer les limites d'entrée en ligne de commande
      (`--max-input-mb`, `--max-objects`), dans un fichier de configuration et
      avec `InputLimits` en Python, et lire le message d'un fichier refusé.
    - **O3.** Lire un fichier dans le bac à sable avec `--sandbox`, en
      plafonner la mémoire et le temps de calcul, et dire contre quoi le bac à
      sable protège.
    - **O4.** Vérifier un fichier avec le schéma DDI officiel, au moyen de
      `--validate-input` ou d'`input_errors()`, et lire les problèmes listés.
    - **O5.** Distinguer par le code de sortie (0, 1 ou 2) un succès, un
      fichier refusé et une commande incorrecte, et intercepter
      `Ddi2SdmxError` en Python.

**Prérequis :** [Module 4](module-04-first-conversion.md)

**Durée :** 30 min en autonomie / 40 min avec instructeur.

Ce module est facultatif : suivez-le si vous convertissez des fichiers DDI
qui viennent de l'extérieur de votre équipe, par exemple d'une agence
partenaire ou d'un formulaire de téléversement, ou si vous faites tourner
`ddi2sdmx` dans un service.

**Nouveau dans ce module :** `--max-input-mb`, `--max-objects`, `--sandbox`,
`--sandbox-memory-mb`, `--sandbox-cpu-seconds`, `inspect --sandbox`,
`--validate-input`, les clés de configuration `max_input_mb`, `max_objects`, `sandbox`,
`sandbox_memory_mb` et `sandbox_cpu_seconds`, `InputLimits`,
`input_errors()`, les codes de sortie 0, 1 et 2

---

## 1. Ce que peut faire un fichier hostile

Un fichier DDI est du XML, et le XML peut faire plus que contenir du texte. Le
haut d'un fichier peut déclarer des **entités** : des noms courts qui
remplacent un bout de texte, le contenu d'un autre fichier ou une adresse Web.
Quelqu'un qui veut nuire à la machine qui convertit le fichier peut se servir
des entités, ou simplement de la taille, pour :

- **lire vos fichiers :** une entité qui pointe vers un fichier de votre
  serveur colle ce fichier dans la sortie (une attaque par *entité externe*,
  ou XXE) ;
- **remplir votre mémoire :** des entités qui se développent les unes dans
  les autres font de quelques kilo-octets des gigaoctets (une *bombe
  d'entités*) ;
- **épuiser la machine :** un fichier de plusieurs gigaoctets, avec des
  millions d'objets ou des éléments imbriqués sur des milliers de niveaux ;
- **faire planter l'analyseur :** un fichier conçu pour toucher un défaut de
  la bibliothèque XML, qui est écrite en C.

`ddi2sdmx` lit chaque fichier XML de façon sûre, quelles que soient les
options que vous donnez :

| Élément | Ce que fait `ddi2sdmx` |
| --- | --- |
| Entités | Un fichier dont le DOCTYPE en déclare est refusé ; elles ne sont jamais développées, et un fichier ou une adresse Web qu'elles nomment n'est jamais lu |
| DTD (les règles vers lesquelles un DOCTYPE peut pointer) | Jamais chargées ; un DOCTYPE qui ne fait qu'en nommer une est lu comme s'il n'était pas là |
| Le réseau | Jamais utilisé pendant la lecture d'un fichier |
| Imbrication | Au plus 256 niveaux |
| Un seul bloc de texte | Au plus 10 Mo |
| Taille du fichier | Au plus 2048 Mo, sauf si vous la changez |
| Objets DDI dans un fichier | Au plus 10 millions, sauf si vous le changez |

Les sections qui suivent attaquent chaque protection avec un fichier écrit
pour elle, puis montrent les options qui s'y ajoutent. Vous écrivez ces
fichiers vous-même, dans le dossier du cours : le plus gros fait 2 Mo, et
aucun ne peut y faire de mal.
[Fichiers de source non fiable](../guide/untrusted-files.md) résume le tout.

---

## 2. Un fichier qui tente de lire vos fichiers

Créez un fichier qui tient lieu de secret sur votre serveur, comme un fichier
de mots de passe, et un fichier DDI qui le demande. Ce code Python écrit les
deux : il copie `Survey_series.xml`, ajoute un DOCTYPE qui déclare une entité
nommée `secret` pointant vers `secret.txt`, et met `&secret;` là où était le
libellé anglais de `SEX` :

```python
from pathlib import Path

Path("secret.txt").write_text("password=hunter2\n", encoding="utf-8")

series = Path("Survey_series.xml").read_text(encoding="utf-8")
declaration, rest = series.split("\n", 1)
doctype = (
    "<!DOCTYPE FragmentInstance [\n"
    '  <!ENTITY secret SYSTEM "secret.txt">\n'
    "]>\n"
)
Path("xxe.xml").write_text(
    declaration + "\n" + doctype + rest.replace("Sex of person", "&secret;"),
    encoding="utf-8",
)
```

Le haut du fichier, et le libellé plus bas :

<!-- docs-test: excerpt xxe.xml -->

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE FragmentInstance [
  <!ENTITY secret SYSTEM "secret.txt">
]>
...
...<r:Content xml:lang="en">&secret;</r:Content>...
```

Un analyseur qui développe les entités remplacerait `&secret;` par
`password=hunter2`, et le mot de passe se retrouverait dans le SDMX publié.
Une vraie attaque nomme un vrai fichier, comme `file:///etc/passwd`, ou une
adresse Web à l'intérieur de votre réseau. Convertissez-le :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical xxe.xml --physical-instance pi-2025 \
    --output-sdmx xxe_DSD.xml
xxe.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

Le fichier est refusé, avec le code de sortie 1, et rien n'est écrit :

```python
print(Path("xxe_DSD.xml").exists())
```

Sortie attendue :

```text
False
```

`ddi2sdmx` ne lit jamais ce que nomme une entité, ni sur le disque ni sur le
réseau. Il pourrait lire le reste du fichier en laissant l'entité de côté,
mais le texte qu'elle remplace serait alors perdu : ici, le libellé anglais
de `SEX`, remplacé sans un mot par le français. Un libellé qui disparaît en
silence est pire qu'un refus, et les exports DDI ne déclarent jamais
d'entités : `ddi2sdmx` refuse donc le fichier et dit pourquoi. `inspect`,
`--validate-input`, `--questionnaire` et `search` le refusent de la même
façon.

Certains exports anciens commencent par un DOCTYPE qui ne fait que nommer la
DTD selon laquelle ils ont été écrits. Il ne déclare rien : il est donc lu
comme s'il n'était pas là, et la DTD qu'il nomme n'est jamais chargée, ni sur
le disque ni sur le réseau :

```python
named = (
    declaration
    + '\n<!DOCTYPE FragmentInstance SYSTEM "https://example.org/ddi.dtd">\n'
    + rest
)
Path("named.xml").write_text(named, encoding="utf-8")
```

```console
$ ddi2sdmx convert --physical named.xml --physical-instance pi-2025 \
    --output-sdmx named_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 2
Dimensions     : 2
Attributes     : 0
Questions linked: 0
```

Les fichiers SDMX sont traités plus strictement encore. Quand `ddi2sdmx` lit
un message de structure SDMX, comme la réponse d'un registre au
[Module 11](module-11-batch-and-registry.md), un DOCTYPE, quel qu'il soit, est
refusé.
`snapshot()` lit un message de cette façon :

```python
from ddi2sdmx import Ddi2SdmxError
from ddi2sdmx.registry.diff import snapshot

sdmx = Path("named_DSD.xml").read_bytes()
first_line, others = sdmx.split(b"\n", 1)
hostile = (
    first_line
    + b'\n<!DOCTYPE Structure [<!ENTITY secret SYSTEM "secret.txt">]>\n'
    + others
)
try:
    snapshot(hostile)
except Ddi2SdmxError as exc:
    print(exc.message)
```

Sortie attendue :

```text
SDMX validation failed: the message declares a DOCTYPE, which SDMX messages never use.
```

---

## 3. Un fichier qui explose

Une bombe d'entités imbrique des entités : `lol1` vaut dix `lol0`, `lol2`
vaut dix `lol1`, et ainsi de suite. Neuf niveaux font un milliard de copies
de `lol`, soit 3 Go de texte, à partir d'un fichier de 16 kilo-octets.
Ce code Python met `&lol9;` là où `LFS.xml` nomme la variable `Sex` :

```python
lfs = Path("LFS.xml").read_text(encoding="utf-8")
declaration, rest = lfs.split("\n", 1)
entities = ['  <!ENTITY lol0 "lol">']
for n in range(1, 10):
    refs = f"&lol{n - 1};" * 10
    entities.append(f'  <!ENTITY lol{n} "{refs}">')
doctype = "<!DOCTYPE FragmentInstance [\n" + "\n".join(entities) + "\n]>\n"
Path("bomb.xml").write_text(
    declaration + "\n" + doctype + rest.replace(">Sex<", ">&lol9;<"),
    encoding="utf-8",
    newline="\n",  # mêmes octets sous Windows
)
print(Path("bomb.xml").stat().st_size, "bytes")
```

Sortie attendue :

```text
16090 bytes
```

Le haut de `bomb.xml` :

<!-- docs-test: excerpt bomb.xml -->

```xml
<!DOCTYPE FragmentInstance [
  <!ENTITY lol0 "lol">
  <!ENTITY lol1 "&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;&lol0;">
  <!ENTITY lol2 "&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;&lol1;">
  ...
  <!ENTITY lol9 "&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;">
]>
```

`ddi2sdmx` le refuse en une fraction de seconde, sans utiliser de mémoire
digne de ce nom :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical bomb.xml --output-sdmx bomb_DSD.xml
bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
```

La bombe n'explose jamais : elle est refusée avant qu'aucune entité soit
développée, avec le code de sortie 1. `inspect` la refuse de la même façon.
Deux gardes se rejoignent ici : `ddi2sdmx` refuse tout DOCTYPE qui déclare
des entités, et la bibliothèque XML s'arrête au-delà d'un *facteur
d'amplification* sûr, qui mesure de combien le texte dépasserait la taille
du fichier. À partir de lxml 6.2, la garde de la bibliothèque peut se
déclencher la première ; `ddi2sdmx` donne le même message dans les deux cas.

Un fichier imbriqué sur plus de 256 niveaux est refusé comme du XML non
valide, avec `Excessive depth in document: 256`. Ce message ajoute
`use XML_PARSE_HUGE option` : un conseil de la bibliothèque XML elle-même,
que `ddi2sdmx` ne suit jamais.

---

## 4. Limites de taille et d'objets

Les limites par défaut, 2048 Mo et 10 millions d'objets, dépassent de loin
toute enquête réelle : les 22 vagues de l'enquête irlandaise sur la
population active forment un fichier de 66 Mo et de 30 000 objets.
Fixez-les près de votre plus gros fichier réel, et un fichier étrange est
arrêté avant de coûter quoi que ce soit.

Créez un fichier de 2 Mo : `LFS.xml` avec un long commentaire à la fin.

```python
from pathlib import Path

lfs = Path("LFS.xml").read_text(encoding="utf-8")
padding = "<!-- " + "x" * (2 * 1024 * 1024) + " -->\n"
Path("big.xml").write_text(lfs + padding, encoding="utf-8")
```

Il se convertit avec les valeurs par défaut. `--max-input-mb` fixe la limite
de taille, en Mo :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical big.xml --max-input-mb 1 --output-sdmx big_DSD.xml
big.xml is 2.0 MB, over the input limit of 1.0 MB. If the file is trusted, raise the limit: --max-input-mb, max_input_mb in a config file, or InputLimits(max_bytes=...) in Python.
```

La taille est vérifiée avant que le fichier soit ouvert comme du XML : un
fichier de 50 Go est refusé aussi vite que celui-ci. La limite s'applique à
chaque fichier d'entrée, y compris le fichier `--questionnaire`.

Le nombre d'objets DDI (variables, listes de codes, catégories, questions,
vagues...) est plafonné par `--max-objects`, ou `max_objects` dans un fichier
de configuration. Mettez les limites dans un fichier de configuration quand
chaque conversion d'un service doit les avoir. Un fichier de configuration
est un fichier TOML avec un paramètre par ligne, que lit `convert --config`
([Module 5](module-05-languages-formats-config.md)). `LFS.xml` contient
29 objets : une vague, sa relation de données, cinq variables,
18 catégories et quatre listes de codes. Un objet placé dans un autre, comme
un code dans sa liste de codes, compte avec lui : le même contenu écrit en
objets séparés en compte davantage. Permettez-en 28 :

```toml title="limits.toml"
physical = "LFS.xml"
agency = "IE_CSO"
max_input_mb = 1
max_objects = 28
output_sdmx = "limited_DSD.xml"
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --config limits.toml
The input has more than 28 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

La lecture s'arrête au 29e objet : un fichier de millions de variables
est arrêté dès qu'il dépasse la limite, et non à sa fin. En ligne de
commande, la même limite est `--max-objects 28` :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical LFS.xml --max-objects 28 --output-sdmx limited_DSD.xml
The input has more than 28 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
```

`inspect` prend les mêmes options de limite : vous pouvez donc examiner un
fichier venu de l'extérieur avec les limites de sa conversion.

En Python, les limites sont un `InputLimits`. Affichez-en un pour voir les
valeurs par défaut :

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

print(InputLimits())
```

Sortie attendue :

```text
InputLimits(max_bytes=2147483648, max_objects=10000000, memory_mb=4096, cpu_seconds=600)
```

`max_bytes` est en octets, et non en Mo : 2147483648 octets font 2048 Mo.
Donnez les limites à `convert()` :

```python
limits = InputLimits(max_bytes=1024 * 1024, max_objects=1000)
try:
    convert("big.xml", limits=limits)
except Ddi2SdmxError as exc:
    print(exc.message)
```

Sortie attendue :

```text
big.xml is 2.0 MB, over the input limit of 1.0 MB. If the file is trusted, raise the limit: --max-input-mb, max_input_mb in a config file, or InputLimits(max_bytes=...) in Python.
```

Chaque clé de limite est décrite dans la
[référence de la configuration](../reference/configuration.md).

---

## 5. Le bac à sable

Les limites sont vérifiées par `ddi2sdmx`. Un fichier conçu pour toucher un
défaut de la bibliothèque XML elle-même pourrait passer outre : la faire
tourner en boucle, lui faire utiliser toute la mémoire, ou la faire planter.
`--sandbox` lit le fichier dans un processus séparé qui :

- peut utiliser au plus `sandbox_memory_mb` de mémoire (4096 Mo par défaut)
  et `sandbox_cpu_seconds` de temps de calcul (600 s par défaut) ;
- ne peut pas écrire un seul octet dans un fichier ;
- renvoie du JSON simple, que `ddi2sdmx` reconstruit en ses propres objets.
  De cette façon, même un analyseur pris en main par un fichier hostile ne
  peut pas exécuter de code dans le programme principal.

La sortie est la même, et le coût est d'une fraction de seconde :

```console
$ ddi2sdmx convert --physical LFS.xml --sandbox --output-sdmx sandboxed_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 0
```

Les plafonds sont `--sandbox-memory-mb` et `--sandbox-cpu-seconds`, ou
`sandbox_memory_mb` et `sandbox_cpu_seconds` dans un fichier de
configuration. Pour en voir un agir en une seconde, fixez le plafond de
mémoire bien trop bas pour `big.xml`, un fichier de 2 Mo :

```toml title="sandbox.toml"
physical = "big.xml"
sandbox = true
sandbox_memory_mb = 1
output_sdmx = "big_DSD.xml"
```

<!-- docs-test: skip at a cap this tight, the parser sometimes crashes before it can report -->

```console
$ ddi2sdmx convert --config sandbox.toml
The sandboxed parser reached its memory limit of 1 MB. If the file is trusted, raise the limit: --sandbox-memory-mb, sandbox_memory_mb in a config file, or InputLimits(memory_mb=...) in Python.
```

Le programme principal a continué et a signalé le problème, avec le code de
sortie 1. Avec un plafond aussi serré, il arrive que l'analyseur plante avant
de pouvoir le signaler, et le message est alors
`The sandboxed parser was stopped by signal SIGSEGV, most likely at its memory limit of 1 MB. ...` :
le plantage reste
quand même dans le bac à sable. Avec le plafond par défaut, le même fichier
se convertit :

```console
$ ddi2sdmx convert --physical big.xml --sandbox --output-sdmx big_DSD.xml
...
Variables      : 5
...
```

Les autres messages que peut donner le bac à sable, tous avec le code de
sortie 1. Un message sur un plafond se termine, comme ci-dessus, en nommant
l'option, la clé de configuration et le champ d'`InputLimits` qui le
relèvent :

| Message | Ce qui s'est passé |
| --- | --- |
| `The sandboxed parser was stopped after using its 600 s of CPU time. ...` | Le plafond de temps de calcul a été atteint |
| `The sandboxed parser was stopped by signal SIGSEGV, most likely at its memory limit of 4096 MB. ...` | L'analyseur a planté, très probablement faute de mémoire (SIGSEGV, SIGABRT ou SIGBUS) : le plantage est resté dans le bac à sable |
| `The sandboxed parser was stopped by signal ...` | Un autre signal l'a arrêté, comme SIGTERM ou SIGKILL venu de l'extérieur |
| `The sandboxed parser did not finish within 1230 s.` | Le processus est resté bloqué ; l'attente est de deux fois le plafond de temps de calcul, plus 30 s |

`inspect --sandbox` lit lui aussi le fichier dans le bac à sable, avec les
mêmes plafonds : examinez un fichier téléversé avant de le convertir.

```console
$ ddi2sdmx inspect LFS.xml --sandbox --sandbox-memory-mb 512
...
Variables : 5
...
```

Le bac à sable demande Linux ou macOS. En Python, donnez `sandbox=True` à
`convert()` ou à `inspect_file()`, avec un
`InputLimits(memory_mb=..., cpu_seconds=...)` pour les plafonds. Les erreurs du bac à sable nomment le fichier d'entrée tel que vous
l'avez donné, comme en dehors.

---

## 6. Vérifiez le fichier avec le schéma DDI

`ddi2sdmx` est tolérant : il lit ce dont il a besoin dans un fichier DDI,
même quand le fichier enfreint le schéma DDI ailleurs. Pour un fichier venu
de l'extérieur, vous voudrez peut-être d'abord savoir qu'il est bien le DDI
qu'il prétend être. `--validate-input` vérifie le fichier avec le schéma
officiel de sa version de DDI, fourni avec `ddi2sdmx`, avant de le
convertir. Les fichiers du cours passent :

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --validate-input --output-sdmx LFS_DSD.xml

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 4
Attributes     : 1
Questions linked: 3
```

Une erreur fréquente enfreint le schéma. DDI veut un ID d'agence sous la
forme d'un nom de domaine inversé, comme `ie.cso` ; `IE_CSO` est la forme
qu'utilise SDMX. Faites une copie de `LFS.xml` qui utilise la forme SDMX :

```python
from pathlib import Path

text = Path("LFS.xml").read_text(encoding="utf-8")
Path("wrong_agency.xml").write_text(
    text.replace("ie.cso", "IE_CSO"), encoding="utf-8"
)
```

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx convert --physical wrong_agency.xml --validate-input \
    --output-sdmx wrong_DSD.xml
wrong_agency.xml is not valid DDI-L 3.3 (official DDI schema):
  line 10: Element '{ddi:reusable:3_3}Agency': [facet 'pattern'] The value 'IE_CSO' is not accepted by the pattern '[a-zA-Z0-9\-]{1,63}(\.[a-zA-Z0-9\-]{1,63})*'.
...
```

Chaque ligne donne un numéro de ligne dans le fichier et ce que le schéma
attendait à cet endroit : ici, un ID d'agence fait de parties séparées par
des points, sans `_`. Sans `--validate-input`, `wrong_agency.xml` se
convertit : `ddi2sdmx` lit l'agence qu'il trouve et ne vérifie pas sa forme.
La vérification est stricte exprès.

Trois choses à savoir :

- Le fichier `--questionnaire` est vérifié lui aussi, avec le schéma de sa
  propre version.
- La vérification lit tout le fichier en mémoire. Ajoutez `--sandbox`, et
  elle s'exécute elle aussi dans le bac à sable.
- En Python, `convert(..., validate_input=True)` fait la même chose, et
  `input_errors()` renvoie les problèmes sous forme de liste, vide quand le
  fichier est valide. Servez-vous-en pour vérifier un fichier sans le
  convertir :

```python
from ddi2sdmx.input_validation import input_errors

print(input_errors(Path("LFS.xml")))
print(len(input_errors(Path("wrong_agency.xml"))))
```

Sortie attendue :

```text
[]
80
```

`wrong_agency.xml` nomme son agence 80 fois, et chacune est un problème.

La [référence de l'API de lecture](../reference/api/reading.md) liste les
schémas de chaque version de DDI.

---

## 7. Les codes de sortie pour les scripts

Un service ou une tâche de CI ne lit pas les messages : il lit le **code de
sortie**. `ddi2sdmx` en donne trois :

| Code | Signification | Exemple dans ce module |
| --- | --- | --- |
| 0 | Succès ; des avertissements peuvent s'afficher | `named.xml`, dont le DOCTYPE ne fait que nommer une DTD |
| 1 | L'entrée n'a pas pu être convertie, ou une vérification a échoué ; le message explique pourquoi | `xxe.xml` et `bomb.xml`, `big.xml` au-delà de sa limite, `wrong_agency.xml` avec `--validate-input` |
| 2 | La commande elle-même est incorrecte | une option inconnue, ou une valeur hors de l'intervalle permis |

Un code 2 fréquent : une limite sous 1, donnée pour dire « pas de limite ».

<!-- docs-test: exit 2 -->

```console
$ ddi2sdmx convert --physical LFS.xml --max-objects 0
Usage: ddi2sdmx convert [OPTIONS]
Try 'ddi2sdmx convert --help' for help.

Error: Invalid value for '--max-objects': 0 is not in the range x>=1.
```

Un code 1 veut dire que le fichier doit retourner à qui l'a envoyé ; un
code 2, que le script doit être corrigé. Un script shell peut les
distinguer, ici sur `xxe.xml` :

<!-- docs-test: shell -->
<!-- docs-test: exit 1 -->

```bash
ddi2sdmx convert --physical xxe.xml
status=$?
if [ "$status" -eq 1 ]; then
    echo "Refused: the message above says why." >&2
elif [ "$status" -eq 2 ]; then
    echo "The command is wrong: fix this script." >&2
fi
exit "$status"
```

`ddi2sdmx batch` ([Module 11](module-11-batch-and-registry.md)) renvoie 1
quand l'une de ses conversions échoue. En Python, il n'y a pas de code de
sortie : `convert()` lève `Ddi2SdmxError`, dont le `message` est ce
qu'afficherait la ligne de commande. Un service convertit chaque fichier
téléversé dans un `try` :

```python
from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

limits = InputLimits(max_bytes=1024 * 1024)
for name in ["LFS.xml", "bomb.xml", "big.xml"]:
    try:
        convert(name, sandbox=True, limits=limits)
        print(name, "converted")
    except Ddi2SdmxError as exc:
        print(name, "refused:", exc.message)
```

Sortie attendue :

```text
LFS.xml converted
bomb.xml refused: bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
big.xml refused: big.xml is 2.0 MB, over the input limit of 1.0 MB. If the file is trusted, raise the limit: --max-input-mb, max_input_mb in a config file, or InputLimits(max_bytes=...) in Python.
```

[Codes de sortie](../reference/exit-codes.md) donne le tableau, et la
[référence des limites et du bac à sable](../reference/api/operations.md)
donne les détails en Python.

---

## Exercices

!!! example "Scénario"
    Votre bureau ouvre un formulaire de téléversement : des agences
    partenaires envoient un fichier DDI et reçoivent en retour une structure
    SDMX, convertie par un petit service sur l'un de vos serveurs. Avant la
    mise en service, l'équipe de sécurité vous demande de montrer ce que peut
    faire un fichier hostile, de fixer des limites proches des fichiers que
    les partenaires envoient vraiment, et de faire en sorte que le service
    distingue un mauvais fichier d'une mauvaise commande.

**Exercice 1 (O1).** Un autre genre de bombe n'utilise qu'une seule entité :
50 000 caractères, utilisés 2 000 fois, ce qui fait 100 Mo de texte à partir
d'un fichier de 60 Ko. Écrivez-la dans `blowup.xml`, à partir de
`Survey_series.xml`, en utilisant l'entité là où était le libellé anglais de
`SEX`. Convertissez sa vague 2025. Que se passe-t-il, et avec quel code de
sortie ?

??? success "Réponse"
    ```python
    from pathlib import Path

    series = Path("Survey_series.xml").read_text(encoding="utf-8")
    declaration, rest = series.split("\n", 1)
    doctype = '<!DOCTYPE FragmentInstance [\n  <!ENTITY x "' + "x" * 50_000 + '">\n]>\n'
    Path("blowup.xml").write_text(
        declaration + "\n" + doctype + rest.replace("Sex of person", "&x;" * 2_000),
        encoding="utf-8",
    )
    ```

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx convert --physical blowup.xml --physical-instance pi-2025 \
        --output-sdmx blowup_DSD.xml
    blowup.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
    ```

    Le fichier est refusé aussitôt, avec le code de sortie 1 : son DOCTYPE
    déclare une entité, et les 100 Mo de texte ne sont jamais produits.
    Rien n'est écrit.

**Exercice 2 (O2).** Vos partenaires envoient des fichiers comme
`Survey_series.xml`. Écrivez `partner.toml` pour sa vague 2025, qui
appartient à `EXAMPLE`, avec `max_input_mb = 1` et le plus petit
`max_objects` avec lequel le fichier se convertit encore. Trouvez ce nombre
par essais. La vague 2024 compte-t-elle ?

??? success "Réponse"
    Avec 12 objets, le fichier est refusé :

    ```toml title="partner.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    max_input_mb = 1
    max_objects = 12
    output_sdmx = "partner_DSD.xml"
    ```

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx convert --config partner.toml
    The input has more than 12 DDI objects, over the input limit. If the file is trusted, raise the limit: --max-objects, max_objects in a config file, or InputLimits(max_objects=...) in Python.
    ```

    Avec 13, il se convertit :

    ```toml title="partner.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    max_input_mb = 1
    max_objects = 13
    output_sdmx = "partner_DSD.xml"
    ```

    ```console
    $ ddi2sdmx convert --config partner.toml

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 2
    Codelists      : 2
    Dimensions     : 2
    Attributes     : 0
    Questions linked: 0
    ```

    Les 13 objets sont deux vagues, deux DataRelationship, deux listes de
    codes, quatre catégories et trois variables. La vague 2024 compte : la
    limite s'applique pendant la lecture de tout le fichier, avant qu'une
    vague soit choisie. En usage réel, laissez de la marge au-dessus de votre
    plus gros fichier.

**Exercice 3 (O3, O5).** Le service doit lire chaque fichier téléversé dans
le bac à sable, avec au plus 512 Mo de mémoire et 60 s de temps de calcul.
Écrivez `upload.toml` pour la vague 2025 de `Survey_series.xml`, qui
appartient à `EXAMPLE`, avec ces paramètres, et convertissez-le. Ensuite, en
Python, convertissez la même vague et `bomb.xml` avec les mêmes plafonds :
affichez le nombre de variables de la première, et le message d'erreur du
second.

??? success "Réponse"
    ```toml title="upload.toml"
    physical = "Survey_series.xml"
    physical_instance = "pi-2025"
    agency = "EXAMPLE"
    sandbox = true
    sandbox_memory_mb = 512
    sandbox_cpu_seconds = 60
    output_sdmx = "upload_DSD.xml"
    ```

    ```console
    $ ddi2sdmx convert --config upload.toml

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 2
    Codelists      : 2
    Dimensions     : 2
    Attributes     : 0
    Questions linked: 0
    ```

    ```python
    from ddi2sdmx import Ddi2SdmxError, InputLimits, convert

    caps = InputLimits(memory_mb=512, cpu_seconds=60)
    result = convert(
        "Survey_series.xml", physical_instance="pi-2025", sandbox=True, limits=caps
    )
    print(result.stats.n_variables)
    try:
        convert("bomb.xml", sandbox=True, limits=caps)
    except Ddi2SdmxError as exc:
        print(exc.message)
    ```

    Sortie attendue :

    ```text
    2
    bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
    ```

    Les plafonds ne changent pas le résultat pour un bon fichier : l'analyseur
    a besoin de bien moins. La bombe est refusée dans le bac à sable dès que
    son DOCTYPE est lu, avant qu'aucun plafond soit atteint, et `convert()`
    lève `Ddi2SdmxError`, comme pour tout refus en Python.

**Exercice 4 (O4).** Lesquels de ces fichiers passent le schéma DDI
officiel : les trois fichiers du cours, et `wrong_agency.xml` de la section 6 ?
Vérifiez chacun en Python avec `input_errors()`, et affichez `valid` ou le
premier problème.

??? success "Réponse"
    ```python
    from pathlib import Path

    from ddi2sdmx.input_validation import input_errors

    names = [
        "LFS.xml",
        "Ireland_LabourSurvey.xml",
        "Survey_series.xml",
        "wrong_agency.xml",
    ]
    for name in names:
        problems = input_errors(Path(name))
        print(name, "valid" if not problems else problems[0])
    ```

    Sortie attendue :

    ```text
    LFS.xml valid
    Ireland_LabourSurvey.xml valid
    Survey_series.xml valid
    wrong_agency.xml line 10: Element '{ddi:reusable:3_3}Agency': [facet 'pattern'] The value 'IE_CSO' is not accepted by the pattern '[a-zA-Z0-9\-]{1,63}(\.[a-zA-Z0-9\-]{1,63})*'.
    ```

    Les trois fichiers du cours passent. `wrong_agency.xml` ne passe pas :
    son agence est sous la forme SDMX. `ddi2sdmx` le convertit, mais un
    service qui convertit avec `--validate-input` le refuse.

**Exercice 5 (O5).** Le service lance trois commandes. Donnez le code de
sortie de chacune, et dites si la faute vient du fichier ou du script :

1. `ddi2sdmx convert --physical LFS.xml --max-input-mb 0`
2. `ddi2sdmx convert --physical bomb.xml --sandbox`
3. `ddi2sdmx convert --config partner.toml --sandbox --validate-input`

??? success "Réponse"
    La première est une commande incorrecte : code de sortie 2. La faute
    vient du script.

    <!-- docs-test: exit 2 -->

    ```console
    $ ddi2sdmx convert --physical LFS.xml --max-input-mb 0
    Usage: ddi2sdmx convert [OPTIONS]
    Try 'ddi2sdmx convert --help' for help.

    Error: Invalid value for '--max-input-mb': 0 is not in the range x>=1.
    ```

    La deuxième est un fichier refusé : code de sortie 1. La faute vient du
    fichier. Dans le bac à sable, le message est le même qu'en dehors :

    <!-- docs-test: exit 1 -->

    ```console
    $ ddi2sdmx convert --physical bomb.xml --sandbox
    bomb.xml declares XML entities in its DOCTYPE. ddi2sdmx never expands entities, so their text would be lost; DDI files never need them. Ask for the file without its DOCTYPE.
    ```

    La troisième réussit : code de sortie 0. `Survey_series.xml` passe le
    schéma et reste dans les limites de `partner.toml`.

    ```console
    $ ddi2sdmx convert --config partner.toml --sandbox --validate-input
    ...
    Variables      : 2
    ...
    ```

---

## Quiz

???+ question "Question 1 (O1) : Un fichier DDI déclare une entité qui pointe vers `file:///etc/passwd` et l'utilise dans un libellé. Qu'est-ce qui se retrouve dans le SDMX qu'écrit `ddi2sdmx` ?"
    **A.** Le contenu de `/etc/passwd`.

    **B.** Rien de ce fichier : l'entité est lue comme du vide, et le libellé
    est donc vide.

    **C.** Le texte `&secret;`.

    **D.** Rien : le fichier est refusé parce que son DOCTYPE déclare une
    entité, et aucun SDMX n'est écrit.

    ??? success "Réponse"
        **D.** Les entités ne sont jamais développées : le fichier qu'elles
        nomment n'est donc jamais lu, et un fichier qui en déclare est refusé
        avec le code de sortie 1 : le lire sans elles ferait perdre le
        libellé. B est ce que faisait une version plus ancienne de
        `ddi2sdmx`. Un DOCTYPE qui ne fait que nommer une DTD, sans rien
        déclarer, n'est pas refusé.

???+ question "Question 2 (O1) : Pourquoi un fichier de 8 Ko avec des entités imbriquées est-il dangereux pour un analyseur imprudent ?"
    **A.** Ce n'est pas du XML valide.

    **B.** Ses entités se développent les unes dans les autres, en
    gigaoctets de texte.

    **C.** Il télécharge un virus.

    **D.** Il a trop d'objets DDI.

    ??? success "Réponse"
        **B.** Neuf niveaux de dix copies font un milliard. Le fichier est
        refusé avant qu'aucune entité soit développée, avec le code de
        sortie 1 : `ddi2sdmx` refuse un DOCTYPE qui déclare des entités, et
        la garde d'amplification de la bibliothèque XML double cette
        vérification.

???+ question "Question 3 (O2) : Vous voulez refuser les fichiers de plus de 50 Mo et ceux de plus de 100 000 objets DDI. Qu'écrivez-vous ?"
    **A.** `--max-input-mb 50 --max-objects 100000`

    **B.** `--max-input-mb 50000000 --max-objects 100000`

    **C.** `--max-objects 100000` : la taille découle du nombre d'objets.

    **D.** `InputLimits(max_bytes=50, max_objects=100000)` en Python.

    ??? success "Réponse"
        **A.** Les deux mêmes limites s'écrivent `max_input_mb = 50` et
        `max_objects = 100000` dans un fichier de configuration. B compte en
        Mo : il permet donc 50 To. C laisse la limite de taille à sa valeur
        par défaut, 2048 Mo : les deux limites sont distinctes. D compte en
        octets : il refuse donc tout fichier de plus de 50 octets.

???+ question "Question 4 (O3) : Contre quoi `--sandbox` protège-t-il, que les limites ne couvrent pas ?"
    **A.** Un fichier de plus de 2048 Mo.

    **B.** Un défaut de la bibliothèque XML elle-même, déclenché par un
    fichier hostile.

    **C.** Des libellés français manquants.

    **D.** Une DSD qu'un registre refuserait.

    ??? success "Réponse"
        **B.** Les limites sont vérifiées par `ddi2sdmx` ; le bac à sable
        contient aussi ce que `ddi2sdmx` ne peut pas vérifier. L'analyseur
        tourne dans un processus séparé, plafonné en mémoire et en temps de
        calcul, incapable d'écrire des fichiers, et ne renvoie que du JSON
        simple.

???+ question "Question 5 (O4) : `wrong_agency.xml` se convertit, mais échoue avec `--validate-input`. Pourquoi ?"
    **A.** `--validate-input` vérifie la sortie SDMX, et la sortie est
    incorrecte.

    **B.** Le fichier enfreint le schéma DDI officiel à un endroit que
    `ddi2sdmx` ne vérifie pas, et la vérification est stricte exprès.

    **C.** `--validate-input` a besoin du réseau.

    **D.** Le questionnaire manque.

    ??? success "Réponse"
        **B.** `ddi2sdmx` lit ce dont il a besoin et tolère le reste.
        `--validate-input` vérifie les fichiers d'entrée, le fichier
        `--physical` et le questionnaire, avec les schémas de la DDI Alliance
        fournis avec `ddi2sdmx` ; pour vérifier la sortie, c'est `--validate`.

???+ question "Question 6 (O5) : Une tâche de CI s'arrête avec le code de sortie 2 après une étape `ddi2sdmx convert`. Où regardez-vous d'abord ?"
    **A.** Le fichier d'entrée : il a été refusé.

    **B.** La commande dans la tâche : une option inconnue ou une mauvaise
    valeur.

    **C.** Les plafonds du bac à sable.

    **D.** Nulle part : 2 veut dire un succès avec des avertissements.

    ??? success "Réponse"
        **B.** Le code de sortie 2 veut dire que la ligne de commande
        elle-même est incorrecte. Un fichier refusé ou non valide donne 1, et
        un succès donne 0, avec ou sans avertissements.

???+ question "Question 7 (O2, O5) : Un script appelle `convert()` en Python sur un fichier qui dépasse la limite de taille. Que se passe-t-il ?"
    **A.** Le script se termine avec le code 1.

    **B.** `convert()` lève `Ddi2SdmxError`, dont le `message` dit que le
    fichier dépasse la limite d'entrée.

    **C.** `convert()` renvoie un résultat sans variables.

    **D.** `convert()` ne lit que les 2048 premiers Mo.

    ??? success "Réponse"
        **B.** En Python, chaque refus est un `Ddi2SdmxError` ; interceptez-le
        et lisez `message`. Seule la ligne de commande le transforme en code
        de sortie 1.

---

## Faites le point

- [ ] Je peux dire ce que `ddi2sdmx` fait toujours du XML qu'il lit, et
  montrer qu'un fichier avec une entité externe ou une bombe d'entités est
  refusé sans dégât. (O1)
- [ ] Je peux fixer les limites d'entrée avec `--max-input-mb` et
  `--max-objects`, dans un fichier de configuration et avec `InputLimits`, et
  lire le message d'un fichier refusé. (O2)
- [ ] Je peux lire un fichier dans le bac à sable, en plafonner la mémoire et
  le temps de calcul, et dire contre quoi le bac à sable protège. (O3)
- [ ] Je peux vérifier un fichier avec le schéma DDI, au moyen de
  `--validate-input` ou d'`input_errors()`, et lire les problèmes listés. (O4)
- [ ] Je peux distinguer les codes de sortie 0, 1 et 2 dans un script, et
  intercepter `Ddi2SdmxError` en Python. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Démonstration : le secret.** Faites la section 2 en direct : le
      refus, et aucun `xxe_DSD.xml`. Demandez ensuite ce qu'aurait coûté la
      lecture du fichier sans son entité : le libellé anglais de `SEX`,
      perdu sans avertissement. C'est pourquoi le fichier est refusé plutôt
      que lu en partie.
    - **Montrez que rien ne passe par le réseau.** Sous Linux, remplacez
      l'entité par une adresse `http://` et lancez la conversion sous
      `strace -f -e trace=connect` : il n'y a aucun appel `connect`.
    - **Erreur fréquente :** `--max-objects 0` pour dire « pas de limite ».
      Le symptôme est le code de sortie 2 et `0 is not in the range x>=1`.
      Pour faire confiance à un fichier, donnez une limite au-dessus de lui.
    - **Erreur fréquente :** `InputLimits(max_bytes=50)`, voulu comme 50 Mo.
      Chaque fichier est refusé. En Python, la taille est en octets ; dans un
      fichier de configuration et en ligne de commande, elle est en Mo.
    - **Erreur fréquente :** un ID d'agence SDMX, comme `IE_CSO`, dans un
      fichier DDI. `ddi2sdmx` le convertit et `--validate-input` le refuse.
      Servez-vous-en pour discuter de ce que veut dire « DDI valide », et de
      la raison pour laquelle le convertisseur est tolérant par défaut.
    - **Un plantage au plafond de 1 Mo :** un apprenant qui fait la section 5
      plusieurs fois peut voir `stopped by signal SIGSEGV, most likely at its
      memory limit of 1 MB` au lieu du message
      sur la mémoire. Profitez-en : l'analyseur a planté, et le programme
      principal l'a signalé et a continué ; c'est à cela que sert le bac à
      sable.
    - **Windows :** `--sandbox` demande Linux ou macOS. Les apprenants sous
      Windows peuvent le lancer dans WSL, ou sauter la section 5 et la lire.
    - **Discussion :** demandez à chaque équipe de deux le plus gros fichier
      DDI que convertit leur bureau, et les limites qu'elle fixerait pour le
      fichier d'un partenaire. Quelle marge au-dessus de ce fichier
      suffit ?
    - **Activité d'approfondissement :** les plus rapides peuvent écrire un
      fichier imbriqué sur 300 niveaux (300 éléments `<Fragment>` les uns dans
      les autres) et lire le refus, puis dire laquelle des protections de la
      section 1 il a touchée.
