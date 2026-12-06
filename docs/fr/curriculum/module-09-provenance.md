---
description: >-
  Module 9 du cours ddi2sdmx : enregistrer l'origine de chaque artefact SDMX,
  lire le graphe PROV-O à l'œil et en Python, et interroger en SPARQL la
  provenance de nombreuses conversions.
---

# Module 9 : Provenance : d'où vient chaque partie

!!! info "Objectifs d'apprentissage"
    À la fin de ce module, vous pouvez :

    - **O1.** Écrire un fichier de provenance avec `convert --output-prov`, en
      Turtle ou en JSON-LD, et dire à quelles questions il répond quand la DSD
      ne le peut pas.
    - **O2.** Lire un graphe de provenance : pour un artefact SDMX, trouver
      l'objet DDI dont il vient (son URN, sa ligne et sa plage d'octets), les
      empreintes du fichier d'entrée, ainsi que l'heure, les paramètres et les
      agents de la conversion.
    - **O3.** Charger un fichier de provenance avec rdflib et répondre aux
      mêmes questions en Python, y compris dire si un fichier d'entrée est
      bien celui que la conversion a lu.
    - **O4.** Garder la provenance de nombreuses conversions dans un magasin
      avec `ddi2sdmx prov load`, et remonter d'un élément SDMX à sa source DDI
      avec `ddi2sdmx prov trace`.
    - **O5.** Poser une question à toutes les conversions à la fois avec
      `ddi2sdmx prov query`, en SPARQL.

**Prérequis :** [Module 8](module-08-mapping-rules.md)

**Durée :** 40 min en autonomie / 55 min avec instructeur.

**Nouveau dans ce module :** `--output-prov`, `ddi2sdmx prov load`,
`ddi2sdmx prov trace`, `ddi2sdmx prov query`, `--db`, `--json`,
`rdflib.Graph`, `result.prov_graph`

---

## 1. Pourquoi garder la provenance

Une structure publiée soulève des questions auxquelles la structure elle-même
ne peut pas répondre :

- Un **utilisateur** des tableaux de l'Enquête sur la population active
  demande d'où vient le code `03` de `CL_REGION`, et ce que l'enquête voulait
  dire par là.
- Un **vérificateur** vous demande de montrer que la liste de codes publiée
  `CL_EDUCATION_LEVEL` a été faite à partir du fichier DDI de l'enquête
  elle-même, de quelle copie de ce fichier, et avec quels paramètres.

La DSD ne peut pas le leur dire. Elle décrit le tableau publié : ses codes, ses
concepts et ses dimensions. Elle ne dit pas de quel objet DDI vient chacun
d'eux, et elle n'a pas de place pour la plupart de ce que DDI sait d'une
variable : sa question, à qui on l'a posée, comment elle a été dérivée. Même
les noms changent en chemin : il n'y a pas de `CL_EDUCATION_LEVEL` dans
`LFS.xml`. La liste de codes DDI est `CL_EDLEVEL`, et son ID SDMX est fait à
partir de son nom, « Education Level » (voyez
[Comment fonctionne la correspondance](../concepts/mapping.md)).

Un fichier de **provenance** comble cet écart. Pour chaque artefact SDMX, il
enregistre l'objet DDI à partir duquel il a été fait, par son URN DDI et par sa
place exacte dans le fichier d'entrée. Il enregistre aussi la conversion
elle-même : quand, à partir de quels fichiers, avec quels paramètres, par qui.
Tout ce que DDI sait de cet objet n'est alors qu'à un pas, dans le fichier DDI.

---

## 2. Écrivez un fichier de provenance

Donnez à `--output-prov` un nom de fichier, à côté des options habituelles de
la conversion :

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --output-sdmx LFS_DSD.xml --output-prov LFS_prov.ttl --validate
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 5
Codelists      : 4
Dimensions     : 2
Attributes     : 3
Questions linked: 3
```

Le résumé ne change pas ; la provenance va dans `LFS_prov.ttl`. Sans
`--output-prov`, aucune provenance n'est écrite.

Le fichier est en **PROV-O**, le vocabulaire du W3C pour la provenance, écrit
en RDF : un ensemble d'énoncés, chacun de la forme *sujet, propriété, valeur*
(un *triplet*). Le nom du fichier choisit la syntaxe RDF :

| Nom du fichier | Syntaxe | Lu par |
| --- | --- | --- |
| `LFS_prov.ttl` | Turtle | les personnes, les outils RDF |
| `LFS_prov.jsonld` | JSON-LD | les applications Web, tout lecteur JSON |

```console
$ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
    --agency IE_CSO --dimension SEX --dimension REGION \
    --output-sdmx LFS_DSD.xml --output-prov LFS_prov.jsonld
...
```

Les deux fichiers contiennent les mêmes énoncés. Le JSON-LD est une liste de
nœuds, un par sujet, avec des noms complets :

<!-- docs-test: excerpt LFS_prov.jsonld -->

```json
{
  "@id": "urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).SEX",
  "@type": [
    "http://www.w3.org/ns/prov#Entity"
  ],
  "http://www.w3.org/ns/prov#wasDerivedFrom": [
    {
      "@id": "urn:ddi:ie.cso:V_SEX:1.0.0"
    }
  ],
  ...
}
```

L'heure enregistrée est l'heure de préparation de l'en-tête SDMX : `--prepared`
quand vous le donnez, sinon `SOURCE_DATE_EPOCH` quand cette variable est
définie, sinon l'heure actuelle. Avec les mêmes entrées, les mêmes paramètres
et la même heure, le fichier de provenance est identique octet pour octet,
comme la sortie SDMX.

---

## 3. Ce que contient le graphe

Ouvrez `LFS_prov.ttl` dans n'importe quel éditeur de texte. Turtle regroupe les
énoncés par sujet : `a` veut dire « est un », `;` commence une autre propriété
du même sujet, `,` donne une autre valeur, et `.` termine le sujet.

**Chaque artefact SDMX, et l'objet DDI dont il vient.** Chaque liste de codes,
code, concept, dimension et attribut est une `prov:Entity` nommée par son URN
SDMX. `prov:wasDerivedFrom` pointe vers l'objet DDI à partir duquel il a été
fait, nommé par son URN DDI quand le fichier en donne un :

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
<urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)> a prov:Entity ;
    prov:wasDerivedFrom <urn:ddi:ie.cso:CL_EDLEVEL:1.0.0> ;
    prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
    ddi2sdmx:sdmxType "Codelist" .

<urn:ddi:ie.cso:CL_EDLEVEL:1.0.0> a prov:Entity ;
    ddi2sdmx:byteEnd 15274 ;
    ddi2sdmx:byteStart 13629 ;
    ddi2sdmx:ddiId "CL_EDLEVEL" ;
    ddi2sdmx:ddiType "CodeList" ;
    ddi2sdmx:inFile ddi2sdmx:source_LFS ;
    ddi2sdmx:line 175 .
```

Ainsi, `CL_EDUCATION_LEVEL` est la liste de codes DDI `CL_EDLEVEL`, qui
commence à la ligne 175 de `LFS.xml`. La plage d'octets est sa place exacte
dans le fichier : du `<` de sa balise ouvrante (octet 13629) jusqu'à juste après
sa balise fermante (octet 15274). Un concept, une dimension ou un attribut
dérive de sa variable DDI ; celui qui est fusionné à partir de plusieurs
variables dérive de chacune d'elles.

La DSD et le schéma de concepts sont faits à partir du fichier entier : ils
dérivent de `ddi2sdmx:source_LFS`, et non d'un seul objet DDI.

**Les fichiers d'entrée.** Chaque entrée est une entité avec son nom de fichier
(jamais son chemin, qui dirait où il se trouvait sur votre ordinateur) et deux
empreintes de son contenu :

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
ddi2sdmx:source_LFS a prov:Entity ;
    prov:value "LFS.xml" ;
    ddi2sdmx:blake3 "4ce3af9e60de31dd..." ;
    ddi2sdmx:sha256 "eeb0757212201397..." .
```

Le questionnaire, `Ireland_LabourSurvey.xml`, est enregistré de la même façon.
Un seul octet modifié dans un fichier change ses empreintes : elles vous
permettent de prouver quelle copie d'un fichier la conversion a lue. Deux
entrées du même nom, venant de dossiers différents, restent distinctes : la
seconde est `source_LFS_2`.

**Les questions.** Un concept dont la description est le texte d'une question
dérive aussi de cette question, dans le fichier d'où elle a été lue :

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
<urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_LFS(1.0.0).AGE> a prov:Entity ;
    prov:wasDerivedFrom ddi2sdmx:ddi_QuestionItem_Q_AGE,
        <urn:ddi:ie.cso:V_AGE:1.0.0> ;
    prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
    ddi2sdmx:sdmxType "Concept" .

ddi2sdmx:ddi_QuestionItem_Q_AGE a prov:Entity ;
    ddi2sdmx:byteEnd 1920 ;
    ddi2sdmx:byteStart 1607 ;
    ddi2sdmx:ddiId "Q_AGE" ;
    ddi2sdmx:ddiType "QuestionItem" ;
    ddi2sdmx:inFile ddi2sdmx:source_Ireland_LabourSurvey .
```

La dimension `AGE` elle-même ne dérive que de la variable : la question a
donné les mots de son concept, pas ses codes.

**La conversion et ses agents.** La conversion est une `prov:Activity` avec son
heure, chaque paramètre utilisé (en JSON), et les deux agents qui en sont
responsables : l'agence et le logiciel :

<!-- docs-test: excerpt LFS_prov.ttl -->

```turtle
ddi2sdmx:conversion_activity a prov:Activity ;
    prov:endedAtTime "2026-10-27T12:00:00+00:00"^^xsd:dateTime ;
    prov:startedAtTime "2026-10-27T12:00:00+00:00"^^xsd:dateTime ;
    prov:wasAssociatedWith ddi2sdmx:agent_IE_CSO,
        ddi2sdmx:software_ddi2sdmx ;
    ddi2sdmx:lineageRoot "c11692b6e1d2a5b3..." ;
    ddi2sdmx:settings "{\"agency\": \"IE_CSO\", ... \"dimensions\": [\"SEX\", \"REGION\"], ...}" ;
    ddi2sdmx:toolVersion "..." .

ddi2sdmx:agent_IE_CSO a prov:Agent,
        prov:Organization .

ddi2sdmx:software_ddi2sdmx a prov:SoftwareAgent ;
    prov:value "ddi2sdmx ..." .
```

`ddi2sdmx:lineageRoot` est une seule empreinte, calculée sur les entrées, les
paramètres, chaque artefact et la sortie : deux conversions qui ont la même
racine avaient les mêmes entrées, les mêmes paramètres et la même sortie.

Le fichier contient aussi `ddi2sdmx:sdmx_output`, le message SDMX, avec un
`prov:hadMember` par artefact, et une entité de synthèse par variable et par
liste de codes DDI (`ddi2sdmx:variable_V_SEX`, `ddi2sdmx:codelist_CL_SEX`...).

Les propriétés à retenir :

| Propriété | Sur | Dit |
| --- | --- | --- |
| `prov:wasDerivedFrom` | un artefact SDMX | l'objet DDI à partir duquel il a été fait |
| `ddi2sdmx:sdmxType` | un artefact SDMX | `Codelist`, `Code`, `Concept`, `Dimension`, `DataAttribute`... |
| `ddi2sdmx:ddiType`, `ddi2sdmx:ddiId` | un objet DDI | son type et son ID dans le fichier |
| `ddi2sdmx:inFile`, `ddi2sdmx:line` | un objet DDI | le fichier et la ligne où il se trouve |
| `ddi2sdmx:byteStart`, `ddi2sdmx:byteEnd` | un objet DDI | sa place exacte dans le fichier, en octets |
| `ddi2sdmx:sha256`, `ddi2sdmx:blake3` | un fichier d'entrée | les empreintes de son contenu |
| `prov:startedAtTime`, `ddi2sdmx:settings` | la conversion | quand, et avec quels paramètres |
| `prov:wasAssociatedWith` | la conversion | l'agence et le logiciel |

Les mêmes énoncés pour `SEX`, en image. Les entités sont en jaune, la
conversion en bleu et ses agents en orange, les couleurs qu'utilise la norme
PROV :

```mermaid
--8<-- "docs/figures/fr/lfs-provenance.mmd"
```

[Provenance](../guide/provenance.md) décrit chaque partie.

---

## 4. Lisez-le en Python

`rdflib`, que `ddi2sdmx` installe, lit le Turtle et le JSON-LD dans un
`Graph`. `graph.value(subject, property)` renvoie la valeur d'un énoncé.
Trouvez d'où vient `CL_EDUCATION_LEVEL` :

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
source = graph.value(ddi, DDI2SDMX.inFile)
print(ddi)
print(graph.value(ddi, DDI2SDMX.ddiId), "in", graph.value(source, PROV.value),
      "line", graph.value(ddi, DDI2SDMX.line))
```

Sortie attendue :

```text
urn:ddi:ie.cso:CL_EDLEVEL:1.0.0
CL_EDLEVEL in LFS.xml line 175
```

La plage d'octets découpe l'élément DDI dans le fichier. Elle compte des
octets, et non des caractères : ouvrez donc le fichier en mode binaire
(`"rb"`) :

```python
start = graph.value(ddi, DDI2SDMX.byteStart).toPython()
end = graph.value(ddi, DDI2SDMX.byteEnd).toPython()
with open("LFS.xml", "rb") as file:
    element = file.read()[start:end].decode("utf-8")
lines = element.splitlines()
print(lines[0])
print(lines[1].strip())
print(lines[-1].strip())
```

Sortie attendue :

```text
<l:CodeList>
<r:Agency>ie.cso</r:Agency><r:ID>CL_EDLEVEL</r:ID><r:Version>1.0.0</r:Version>
</l:CodeList>
```

Vérifiez que le `LFS.xml` de votre dossier est bien la copie que la conversion
a lue, en comparant son SHA-256 à celui qui est enregistré :

```python
import hashlib

with open("LFS.xml", "rb") as file:
    actual = hashlib.sha256(file.read()).hexdigest()
print(actual == str(graph.value(source, DDI2SDMX.sha256)))
```

Sortie attendue :

```text
True
```

L'heure, les paramètres et les agents de la conversion sont sur l'unique
`prov:Activity` :

```python
import json

from rdflib.namespace import RDF

activity = graph.value(predicate=RDF.type, object=PROV.Activity)
print(graph.value(activity, PROV.startedAtTime))
settings = json.loads(graph.value(activity, DDI2SDMX.settings))
print(settings["dimensions"], settings["questionnaire"])
for agent in sorted(graph.objects(activity, PROV.wasAssociatedWith)):
    print(agent)
```

Sortie attendue :

```text
2026-10-27T12:00:00+00:00
['SEX', 'REGION'] Ireland_LabourSurvey.xml
https://ddi2sdmx.example.org/prov#agent_IE_CSO
https://ddi2sdmx.example.org/prov#software_ddi2sdmx
```

Avec `convert()`, donnez `output_prov=` : le graphe est alors aussi dans
`result.prov_graph`, déjà chargé :

```python
from ddi2sdmx import convert

result = convert(
    "LFS.xml",
    questionnaire_path="Ireland_LabourSurvey.xml",
    agency_id="IE_CSO",
    dimensions=["SEX", "REGION"],
    output_sdmx="LFS_DSD.xml",
    output_prov="LFS_prov.ttl",
)
print(len(result.prov_graph) == len(graph))
```

Sortie attendue :

```text
True
```

La [référence de la provenance](../reference/api/provenance.md) documente les
fonctions qui construisent le graphe.

---

## 5. Plusieurs conversions : `prov load` et `prov trace`

Un fichier de provenance répond aux questions sur une seule conversion. Un
bureau en fait beaucoup : chaque enquête, chaque vague, chaque année.
`ddi2sdmx prov` garde leur provenance dans un seul magasin, une base de données
Oxigraph dans un dossier que vous nommez avec `--db`, pour que vous puissiez
les interroger toutes à la fois. Il faut l'extra `sparql`
([Module 2](module-02-install.md)).

`prov load` ajoute au magasin des fichiers de provenance, en Turtle ou en
JSON-LD. Le dossier est créé s'il n'existe pas :

<!-- docs-test: needs pyoxigraph -->

```console
$ ddi2sdmx prov load --db prov_db LFS_prov.ttl
file:///LFS_prov.ttl
```

Chaque fichier est gardé dans son propre *graphe nommé*, nommé d'après le
fichier : `file:///LFS_prov.ttl`. Si vous chargez de nouveau un fichier du même
nom, il remplace l'ancien graphe : donnez donc au fichier de provenance de
chaque conversion un nom bien à lui.

`prov trace` répond à la question de l'utilisateur : quel élément DDI est
devenu cet élément SDMX, dans quel fichier, à quelle ligne et à quels octets ?

```console
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_EDUCATION_LEVEL(1.0.0)"
CodeList CL_EDLEVEL  LFS.xml:175 bytes 13629-15274  in file:///LFS_prov.ttl
```

Chaque ligne donne le type et l'ID de l'élément DDI, son fichier et sa ligne,
sa plage d'octets, et le fichier de provenance (la conversion) qui l'affirme.
Voici maintenant le code `03` de `CL_REGION` :

```console
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Code=IE_CSO:CL_REGION(1.0.0).03"
Code CL_REGION/03  LFS.xml:166 bytes 11852-12134  in file:///LFS_prov.ttl
```

L'ID DDI d'un code est l'ID de sa liste de codes suivi de sa valeur, comme
SDMX le nomme. L'ID propre du code, `C_REGION_03`, est dans son URN DDI, et la
plage d'octets est son élément `<l:Code>`, à la ligne 166.

L'URN doit correspondre exactement, agence et version comprises. Avec un URN
qu'aucune conversion n'a produit, la commande se termine avec le code 1 :

<!-- docs-test: exit 1 -->

```console
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(2.0.0)"
No provenance for urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(2.0.0).
```

Le magasin devient utile avec plus d'une conversion. Convertissez les deux
vagues de `Survey_series.xml`, chacune avec son propre fichier de provenance,
et chargez les deux :

```bash
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2024 \
    --agency EXAMPLE --output-sdmx series_2024.xml \
    --output-prov series_2024_prov.ttl
ddi2sdmx convert --physical Survey_series.xml --physical-instance pi-2025 \
    --agency EXAMPLE --output-sdmx series_2025.xml \
    --output-prov series_2025_prov.ttl
```

```console
$ ddi2sdmx prov load --db prov_db series_2024_prov.ttl series_2025_prov.ttl
file:///series_2024_prov.ttl
file:///series_2025_prov.ttl
$ ddi2sdmx prov trace --db prov_db \
    "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_SEX(1.0.0)"
CodeList cl-sex  Survey_series.xml:34 bytes 3799-4528  in file:///series_2024_prov.ttl
CodeList cl-sex  Survey_series.xml:34 bytes 3799-4528  in file:///series_2025_prov.ttl
```

Les conversions des deux vagues ont écrit `CL_SEX`, à partir de la même liste
de codes DDI, aux mêmes octets : une ligne par conversion.

---

## 6. N'importe quelle question : `prov query`

`prov trace` va dans un seul sens, d'un élément SDMX vers sa source DDI. Pour
toute autre question, `prov query` exécute une requête SPARQL, le langage de
requête de RDF, sur chaque graphe du magasin. Les préfixes `prov:` et
`ddi2sdmx:` sont déjà définis. Une requête SELECT affiche une ligne par
réponse, avec ses valeurs séparées par des tabulations.

Quels fichiers d'entrée chaque conversion a-t-elle lus ? `GRAPH ?graph { ... }`
cherche dans chaque graphe, et dit dans lequel :

```console
$ ddi2sdmx prov query --db prov_db \
    "SELECT ?graph ?file WHERE { \
       GRAPH ?graph { ?source prov:value ?file ; ddi2sdmx:sha256 ?hash } \
     } ORDER BY ?graph ?file"
file:///LFS_prov.ttl            Ireland_LabourSurvey.xml
file:///LFS_prov.ttl            LFS.xml
file:///series_2024_prov.ttl    Survey_series.xml
file:///series_2025_prov.ttl    Survey_series.xml
```

Une requête peut aussi aller dans l'autre sens, de DDI vers SDMX. L'équipe
d'enquête prévoit de corriger la liste de codes `cl-sex` de
`Survey_series.xml` : quels éléments publiés, dans quelles conversions,
viennent d'elle ou de ses codes ?

```console
$ ddi2sdmx prov query --db prov_db \
    "SELECT ?graph ?sdmx WHERE { \
       GRAPH ?graph { ?sdmx prov:wasDerivedFrom/ddi2sdmx:ddiId ?id } \
       FILTER(STRSTARTS(?id, 'cl-sex')) \
     } ORDER BY ?graph ?sdmx"
file:///series_2024_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).1
file:///series_2024_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).2
file:///series_2024_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_SEX(1.0.0)
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).1
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_SEX(1.0.0).2
file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_SEX(1.0.0)
```

`prov:wasDerivedFrom/ddi2sdmx:ddiId` suit deux propriétés à la suite : de
l'élément SDMX vers sa source DDI, puis vers l'ID de cette source. La liste de
codes de `LFS.xml` s'appelle `CL_SEX`, en majuscules et avec un trait de
soulignement : elle ne correspond donc pas.

Une requête ASK répond par oui ou par non. Une conversion a-t-elle lu un
fichier nommé `Ireland_LabourSurvey.xml` ?

```console
$ ddi2sdmx prov query --db prov_db \
    "ASK { ?source prov:value 'Ireland_LabourSurvey.xml' ; ddi2sdmx:sha256 ?hash }"
yes
```

`--json` affiche plutôt la réponse en JSON, pour un script :

```console
$ ddi2sdmx prov query --db prov_db --json \
    "ASK { ?source prov:value 'Ireland_LabourSurvey.xml' ; ddi2sdmx:sha256 ?hash }"
true
```

Écrivez la requête entre guillemets doubles et les chaînes SPARQL entre
guillemets simples, comme ici : le shell joint alors les lignes qui se
terminent par `\`. Les requêtes restent sur votre ordinateur : une requête avec
`SERVICE`, qui irait chercher des données ailleurs, est refusée. La
[référence de la ligne de commande](../reference/cli.md#ddi2sdmx-prov) liste
les options.

---

## Exercices

!!! example "Scénario"
    L'Office central de statistique publie les structures de l'Enquête sur la
    population active, qui appartiennent à `IE_CSO`. Son unité de la qualité
    vérifie la diffusion : elle demande d'où vient chaque liste de codes et
    chaque dimension publiée, et si le `LFS.xml` des archives est bien la copie
    qui a été convertie. Plus tard, l'équipe qui mène la série d'enquêtes
    demande quels éléments publiés seront touchés par une correction de son
    fichier DDI.

**Exercice 1 (O1, O2).** Convertissez `LFS.xml` en `LFS_EMP.xml`, avec
`EMPLOYMENT_STATUS` et `SEX` comme dimensions, l'agence `IE_CSO` et les
questions, et écrivez sa provenance dans `LFS_EMP_prov.ttl`. Dans le fichier de
provenance, trouvez la variable DDI dont vient la dimension
`EMPLOYMENT_STATUS` : son URN, sa ligne et sa plage d'octets.

??? success "Réponse"
    ```console
    $ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
        --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
        --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.ttl --validate
    SDMX validation passed.

    --- Conversion summary ---
    Input          : DDI-L 3.3
    Variables      : 5
    Codelists      : 4
    Dimensions     : 2
    Attributes     : 3
    Questions linked: 3
    ```

    Dans `LFS_EMP_prov.ttl`, la dimension pointe vers sa variable DDI, et
    l'entité de la variable donne sa place dans `LFS.xml` :

    <!-- docs-test: excerpt LFS_EMP_prov.ttl -->

    ```turtle
    <urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=IE_CSO:LFS(1.0.0).EMPLOYMENT_STATUS> a prov:Entity ;
        prov:wasDerivedFrom <urn:ddi:ie.cso:V_EMPSTAT:1.0.0> ;
        prov:wasGeneratedBy ddi2sdmx:conversion_activity ;
        ddi2sdmx:sdmxType "Dimension" .

    <urn:ddi:ie.cso:V_EMPSTAT:1.0.0> a prov:Entity ;
        ddi2sdmx:byteEnd 3186 ;
        ddi2sdmx:byteStart 2525 ;
        ddi2sdmx:ddiId "V_EMPSTAT" ;
        ddi2sdmx:ddiType "Variable" ;
        ddi2sdmx:inFile ddi2sdmx:source_LFS ;
        ddi2sdmx:line 38 .
    ```

    La variable est `urn:ddi:ie.cso:V_EMPSTAT:1.0.0`, à la ligne 38 de
    `LFS.xml`, octets 2525 à 3186. La DSD s'appelle toujours `LFS` : son ID
    vient du nom du fichier d'entrée, et non de celui de la sortie.

**Exercice 2 (O1, O3).** Écrivez de nouveau la provenance de l'exercice 1,
cette fois en JSON-LD dans `LFS_EMP_prov.jsonld`. En Python, chargez les deux
fichiers et vérifiez qu'ils contiennent le même graphe
(`rdflib.compare.isomorphic`).

??? success "Réponse"
    ```console
    $ ddi2sdmx convert --physical LFS.xml --questionnaire Ireland_LabourSurvey.xml \
        --agency IE_CSO --dimension EMPLOYMENT_STATUS --dimension SEX \
        --output-sdmx LFS_EMP.xml --output-prov LFS_EMP_prov.jsonld
    ...
    ```

    ```python
    from rdflib import Graph
    from rdflib.compare import isomorphic

    turtle = Graph().parse("LFS_EMP_prov.ttl")
    jsonld = Graph().parse("LFS_EMP_prov.jsonld")
    print(len(turtle) == len(jsonld), isomorphic(turtle, jsonld))
    ```

    Sortie attendue :

    ```text
    True True
    ```

    Les deux fichiers sont deux écritures des mêmes énoncés : le nom en
    `.jsonld` est la seule différence.

**Exercice 3 (O2, O3).** L'unité de la qualité vous envoie le `LFS.xml` de ses
archives et pose deux questions sur `LFS_EMP_prov.ttl` : est-ce la copie qui a
été convertie, et à quelle ligne de ce fichier se trouve chaque code de
`CL_SEX` ? Répondez en Python.

??? success "Réponse"
    ```python
    import hashlib

    from rdflib import Graph, Literal, Namespace

    PROV = Namespace("http://www.w3.org/ns/prov#")
    DDI2SDMX = Namespace("https://ddi2sdmx.example.org/prov#")

    graph = Graph().parse("LFS_EMP_prov.ttl")
    source = graph.value(predicate=PROV.value, object=Literal("LFS.xml"))
    with open("LFS.xml", "rb") as file:
        archived = hashlib.sha256(file.read()).hexdigest()
    print(archived == str(graph.value(source, DDI2SDMX.sha256)))

    for code in sorted(graph.subjects(DDI2SDMX.sdmxType, Literal("Code"))):
        if "CL_SEX(1.0.0)." in code:
            ddi = graph.value(code, PROV.wasDerivedFrom)
            print(code.split(".")[-1], graph.value(ddi, DDI2SDMX.ddiId),
                  "line", graph.value(ddi, DDI2SDMX.line))
    ```

    Sortie attendue :

    ```text
    True
    1 CL_SEX/1 line 156
    2 CL_SEX/2 line 157
    ```

    Le SHA-256 correspond : c'est donc le même fichier, à l'octet près. Les
    codes `1` et `2` sont aux lignes 156 et 157.

**Exercice 4 (O4).** Chargez `LFS_EMP_prov.ttl` dans le magasin `prov_db`.
Retracez ensuite l'origine de la liste de codes `CL_SEX` d'`IE_CSO` et celle du
code `N` de la liste `CL_REGION` d'`EXAMPLE`. Pourquoi la première donne-t-elle
deux lignes, et la seconde une seule ?

??? success "Réponse"
    ```console
    $ ddi2sdmx prov load --db prov_db LFS_EMP_prov.ttl
    file:///LFS_EMP_prov.ttl
    $ ddi2sdmx prov trace --db prov_db \
        "urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)"
    CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_EMP_prov.ttl
    CodeList CL_SEX  LFS.xml:153 bytes 10309-11058  in file:///LFS_prov.ttl
    $ ddi2sdmx prov trace --db prov_db \
        "urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N"
    Code cl-region/N  Survey_series.xml:37 bytes 4755-5020  in file:///series_2025_prov.ttl
    ```

    Deux conversions de `LFS.xml` sont dans le magasin, et les deux ont écrit
    `CL_SEX`. Seule la vague 2025 de `Survey_series.xml` a une région : seule
    sa conversion a donc écrit `CL_REGION`. Les codes de `Survey_series.xml`
    ont un ID propre : ils ont donc une plage d'octets.

**Exercice 5 (O5).** L'équipe d'enquête va corriger la liste de codes
`cl-region` de `Survey_series.xml`. Écrivez une requête qui liste les éléments
publiés qui viennent d'elle ou de ses codes, avec leur conversion. La diffusion
de 2024 doit-elle changer ?

??? success "Réponse"
    ```console
    $ ddi2sdmx prov query --db prov_db \
        "SELECT ?graph ?sdmx WHERE { \
           GRAPH ?graph { ?sdmx prov:wasDerivedFrom/ddi2sdmx:ddiId ?id } \
           FILTER(STRSTARTS(?id, 'cl-region')) \
         } ORDER BY ?graph ?sdmx"
    file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).N
    file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Code=EXAMPLE:CL_REGION(1.0.0).S
    file:///series_2025_prov.ttl    urn:sdmx:org.sdmx.infomodel.codelist.Codelist=EXAMPLE:CL_REGION(1.0.0)
    ```

    Trois éléments, tous dans la conversion de 2025 : la liste de codes et ses
    deux codes. La diffusion de 2024 n'a pas de région et ne change pas.

---

## Quiz

???+ question "Question 1 (O1) : Un utilisateur demande de quelle liste de codes DDI vient la `CL_EDUCATION_LEVEL` publiée. Où se trouve la réponse ?"
    **A.** Dans la DSD : chaque liste de codes garde son ID DDI.

    **B.** Dans le fichier de provenance, écrit avec `--output-prov`.

    **C.** Dans le résumé de la conversion.

    **D.** Nulle part : l'ID DDI se perd pendant la conversion.

    ??? success "Réponse"
        **B.** La DSD n'a que des IDs SDMX. Le fichier de provenance relie
        `CL_EDUCATION_LEVEL` à la liste de codes DDI `CL_EDLEVEL`, avec sa
        ligne et ses octets dans `LFS.xml`.

???+ question "Question 2 (O1) : Vous lancez `convert` avec `--output-prov LFS_prov.jsonld`. Qu'est-ce qui est écrit ?"
    **A.** Du Turtle, quel que soit le nom.

    **B.** Du SDMX-JSON.

    **C.** Du JSON-LD : le nom en `.jsonld` le choisit.

    **D.** Rien : le JSON-LD demande `--format`.

    ??? success "Réponse"
        **C.** Un nom qui se termine par `.jsonld` donne du JSON-LD ; un nom
        qui se termine par `.ttl` donne du Turtle. `--format` choisit le format
        de la sortie SDMX, et non celui de la provenance.

???+ question "Question 3 (O2) : Dans le graphe de provenance, à quoi `prov:wasDerivedFrom` relie-t-il une dimension SDMX ?"
    **A.** À la variable DDI à partir de laquelle elle a été faite, nommée par
    son URN DDI.

    **B.** Au registre où elle sera publiée.

    **C.** À la liste de codes SDMX qu'elle utilise.

    **D.** À la version suivante de la DSD.

    ??? success "Réponse"
        **A.** Chaque artefact SDMX pointe vers l'objet DDI à partir duquel il
        a été fait. Une dimension ou un attribut pointe vers sa variable (ou
        vers chaque variable, quand plusieurs ont été fusionnées).

???+ question "Question 4 (O2) : Pourquoi la provenance enregistre-t-elle deux empreintes de chaque fichier d'entrée, mais pas son chemin ?"
    **A.** Le chemin est plutôt dans les paramètres.

    **B.** Les empreintes prouvent quelle copie du fichier a été lue, où
    qu'elle soit ; un chemin dirait seulement où le fichier se trouvait sur un
    ordinateur.

    **C.** Les chemins ne peuvent pas s'écrire en RDF.

    **D.** Les empreintes permettent à `ddi2sdmx` de télécharger le fichier de
    nouveau.

    ??? success "Réponse"
        **B.** Un octet modifié change les empreintes : elles identifient donc
        le contenu. La provenance n'enregistre que le nom du fichier, jamais
        son chemin.

???+ question "Question 5 (O3) : Vous découpez un élément DDI dans `Survey_series.xml` avec ses `byteStart` et `byteEnd`, mais le texte est décalé de quelques caractères. Qu'est-ce qui n'a pas marché ?"
    **A.** La plage compte des lignes, et non des octets.

    **B.** Vous avez ouvert le fichier en mode texte : la plage compte des
    octets, ouvrez-le donc avec `rb`.

    **C.** rdflib arrondit les nombres.

    **D.** La plage n'est juste que dans les fichiers JSON-LD.

    ??? success "Réponse"
        **B.** En mode texte, Python compte des caractères, et un caractère
        comme le `ê` d'`Enquête` prend deux octets en UTF-8. Lisez le fichier en mode
        binaire, découpez, puis décodez.

???+ question "Question 6 (O4) : `prov trace` affiche deux lignes pour le même URN SDMX. Pourquoi ?"
    **A.** L'URN est faux.

    **B.** L'élément vient de deux fichiers DDI à la fois.

    **C.** Deux fichiers de provenance du magasin, donc deux conversions, ont
    produit cet élément ; chaque ligne nomme son graphe.

    **D.** Le magasin contient deux fois le même fichier ; chargez-le de
    nouveau pour corriger le problème.

    ??? success "Réponse"
        **C.** Une ligne par graphe qui mentionne l'élément. Charger un fichier
        du même nom remplace son graphe : le magasin ne contient donc jamais
        deux fois le même fichier.

???+ question "Question 7 (O5) : Vous voulez que chaque réponse d'une requête `prov query` dise de quelle conversion elle vient. Qu'ajoutez-vous à la requête ?"
    **A.** `--json`

    **B.** `GRAPH ?graph { ... }` autour du motif, et `?graph` dans le
    SELECT.

    **C.** `SERVICE`

    **D.** Rien : chaque réponse nomme déjà son fichier.

    ??? success "Réponse"
        **B.** Chaque fichier de provenance est un graphe nommé ;
        `GRAPH ?graph` lie son nom. `SERVICE` est refusé : les requêtes
        restent locales.

---

## Faites le point

- [ ] Je peux écrire un fichier de provenance avec `convert --output-prov`, en
  Turtle ou en JSON-LD, et dire à quoi il répond quand la DSD ne le peut pas.
  (O1)
- [ ] Je peux trouver, dans un graphe de provenance, l'objet DDI dont vient un
  artefact SDMX, les empreintes du fichier d'entrée, ainsi que l'heure, les
  paramètres et les agents de la conversion. (O2)
- [ ] Je peux charger un fichier de provenance avec rdflib et répondre aux
  mêmes questions en Python. (O3)
- [ ] Je peux garder la provenance de nombreuses conversions avec `prov load`
  et retracer l'origine d'un élément SDMX avec `prov trace`. (O4)
- [ ] Je peux poser une question à toutes les conversions à la fois avec
  `prov query`. (O5)

---

!!! tip "Notes pour l'instructeur"
    - **Partez de la question.** Avant toute commande, demandez au groupe d'où
      vient la liste de codes publiée `CL_EDUCATION_LEVEL`, et laissez-le la
      chercher dans `LFS.xml`. Il ne la trouvera pas. Lancez ensuite la
      section 2 et retracez son origine.
    - **Montrez les octets.** Après la section 4, ouvrez `LFS.xml` dans un
      éditeur qui affiche la position du curseur en octets, ou lancez le
      découpage en Python, pour que les apprenants voient que la plage couvre
      tout l'élément `<l:CodeList>`.
    - **Erreur fréquente :** un URN tapé à la main, avec la mauvaise agence ou
      la mauvaise version, donne `No provenance for ...` et le code de
      sortie 1. Copiez les URN depuis le fichier de provenance ou la sortie
      SDMX.
    - **Erreur fréquente :** les apprenants écrivent une requête sur plusieurs
      lignes entre guillemets simples, avec `\` à la fin de chaque ligne. Entre
      guillemets simples, le shell garde les barres obliques inverses, et la
      commande s'arrête avec `Not a valid SPARQL query`. Mettez la requête
      entre guillemets doubles, et les chaînes SPARQL entre guillemets
      simples.
    - **Erreur fréquente :** deux conversions écrivent `prov.ttl` dans des
      dossiers différents, et le chargement de la seconde remplace la première
      dans le magasin : le graphe est nommé d'après le nom du fichier. Nommez
      chaque fichier de provenance d'après sa conversion.
    - **Erreur fréquente :** sans l'extra `sparql`, les commandes `prov`
      s'arrêtent avec `The SPARQL store needs pyoxigraph: pip install
      'ddi2sdmx[sparql]'.` Le fichier de provenance lui-même n'a besoin
      d'aucun extra.
    - **Discussion :** que demanderaient vos propres vérificateurs ?
      Recueillez leurs questions et classez-les : celles auxquelles
      `prov trace` répond, et celles qui demandent `prov query`.
    - **Activité d'approfondissement :** `LFS_prov.ttl` et `LFS_EMP_prov.ttl`
      décrivent tous deux une DSD nommée `IE_CSO:LFS(1.0.0)`, avec des
      dimensions différentes. Les plus rapides peuvent écrire une requête qui
      liste les dimensions de chaque conversion
      (`ddi2sdmx:sdmxType 'Dimension'`) et repérer le conflit : deux
      structures différentes sous un seul URN, qu'un registre ne peut pas
      garder côte à côte. Le [module 10](module-10-store.md) garde chaque
      diffusion dans un magasin, avec son historique.
