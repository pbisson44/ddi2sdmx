---
description: >-
  Les paquets frères de ddi2sdmx : ddi-l écrit et vérifie le fichier DDI,
  ddigraph le charge dans un graphe. Quel paquet fait quoi, et comment un
  composant SDMX mène, par le graphe de ddigraph, à la question d'où il vient.
---

# Utiliser ddi2sdmx avec ddi-l et ddigraph

Écrivez le fichier DDI avec ddi-l, transformez-le en SDMX avec ddi2sdmx, et trouvez la question derrière chaque composant SDMX dans le graphe de ddigraph.

ddi2sdmx a deux paquets frères, du même auteur. Chacun travaille à une étape
différente :

- **[ddi-l](https://pbisson44.github.io/ddi-l/latest/fr/) travaille sur le
  fichier DDI.** Il écrit du DDI Lifecycle 3.3 et le modifie. Il vérifie le
  fichier selon les schémas DDI, et son analyse (lint) trouve les problèmes
  que les schémas ne voient pas.
- **[ddigraph](https://pbisson44.github.io/ddigraph/fr/) travaille sur le
  graphe.** Il charge des fichiers DDI Codebook, DDI-L et DDI-CDI dans Neo4j,
  en RDF, dans des tables SQL, avec NetworkX ou pandas, où vous interrogez
  plusieurs fichiers et plusieurs études à la fois.
- **ddi2sdmx transforme le fichier DDI en SDMX :** les listes de codes, les
  concepts, la structure de données et le flux de données qu'un registre
  charge, avec la trace de l'origine de chacun.

Aucun des trois n'a besoin des autres. Ils se rejoignent au fichier DDI, et
à l'URN qui nomme chaque élément DDI, `urn:ddi:agence:id:version`. La
[provenance](provenance.md) de ddi2sdmx nomme chaque élément source par cette
URN, et ddigraph nomme chaque nœud par elle.

## Quel paquet fait quoi

| Vous voulez | Utilisez |
| --- | --- |
| Écrire une nouvelle étude DDI-L, en Python ou depuis des tableurs | ddi-l |
| Corriger ou modifier un fichier DDI-L | ddi-l |
| Vérifier un fichier selon les schémas DDI | l'un des trois : `ddi validate`, `ddigraph validate` ou `ddi2sdmx convert --validate-input` |
| Trouver ce que les schémas ne voient pas | ddi-l : `ddi lint` |
| Transformer une étude en structures SDMX | ddi2sdmx |
| Les publier dans un registre | ddi2sdmx : [`plan` et `apply`](registries.md) |
| Interroger plusieurs fichiers et études à la fois | ddigraph |
| Trouver la question DDI derrière un composant SDMX | la provenance de ddi2sdmx, avec le RDF de ddigraph |

```mermaid
flowchart LR
    A["ddi-l<br>écrire et vérifier"] --> B[("Fichier DDI-L")]
    B --> C["ddi2sdmx<br>convertir"]
    C --> D["Structures SDMX<br>et provenance"]
    D --> E[("Registre SDMX")]
    B --> F["ddigraph<br>charger ou exporter"]
    F --> G[("Neo4j, RDF, SQL,<br>NetworkX, pandas")]
    D -.-|"mêmes URN DDI"| G
```

## De ddi-l à SDMX

ddi2sdmx convertit les variables d'un fichier de données : le fichier DDI-L
doit donc en décrire un, dans une `PhysicalInstance`. Sans elle, ddi2sdmx
s'arrête avec `No PhysicalInstance elements found`. ddi-l en ajoute une avec
`add_item()`.

Ce script construit une petite enquête avec ddi-l : une variable codée, une
variable numérique et le fichier de données. Il enregistre l'étude dans les
deux formes qu'écrit ddi-l, une `DDIInstance` et une `FragmentInstance` :

<!-- docs-test: given pets.xml tests/data/sister/pets.xml -->
<!-- docs-test: given pets.ttl tests/data/sister/pets.ttl -->
<!-- docs-test: given trace.rq tests/data/sister/trace.rq -->

<!-- docs-test: skip needs ddi-l, which ddi2sdmx does not install; tests/data/sister/pets.xml is the pets.xml it saves -->

```python
import ddi_l as ddi
from ddi_l.models.logicalproduct import Category
from ddi_l.models.physical import PhysicalInstance

survey = ddi.new_study(title="Pet survey", agency="example.org")
regions = survey.add_code_list(name="Region codes", label="Region codes")
for value, name in [("1", "North"), ("2", "South")]:
    regions.add_code(value, survey.add_item(Category, name=name, label=name))

q_region = survey.add_question(text="Where do you live?", label="Region question")
q_pets = survey.add_question(
    text="How many pets live in your home?", label="Pet count question"
)
region = survey.add_variable(name="REGION", question=q_region, label="Region")
region.set_coded(regions)
pets = survey.add_variable(name="PET_COUNT", question=q_pets, label="Number of pets")
pets.set_numeric("Integer", low=0, high=50)

# ddi2sdmx convertit les variables d'un fichier de données : décrivez-le.
data_file = survey.add_item(PhysicalInstance, name="Pet survey 2026")
data_file.set_data_file("https://example.org/pets-2026.csv")

print(survey.validate(), survey.lint())  # [] [] : aucun problème
survey.save("pets.xml")
survey.to_fragment().save("pets-fragment.xml")
```

Puis convertissez l'étude :

```bash
ddi2sdmx convert --physical pets.xml --agency EXAMPLE \
    --output-sdmx pets_DSD.xml --output-prov pets_prov.ttl
```

<!-- docs-test: output -->

```text
--- Conversion summary ---
Input          : DDI-L 3.3
Variables      : 2
Codelists      : 1
Dimensions     : 1
Attributes     : 1
Questions linked: 2
```

La variable codée `REGION` devient une dimension avec la liste de codes
`CL_REGION_CODES`, et la variable numérique `PET_COUNT` devient un attribut :
voir [la correspondance](../concepts/mapping.md). ddi2sdmx lit les deux
formes : `pets-fragment.xml` donne donc les mêmes structures. Leurs
identifiants viennent du nom du fichier, sauf si vous passez `--dsd-id`.

## Trouver la question derrière chaque composant SDMX

Le fichier de provenance dit de quel élément DDI vient chaque composant SDMX,
par son URN DDI. Le RDF qu'exporte ddigraph nomme chaque nœud par la même
URN, et le relie au reste de l'étude : une variable à sa question, à sa liste
de codes et à son concept. Chargez les deux fichiers dans un même magasin, et
une requête passe de l'un à l'autre.

ddigraph ne charge le DDI-L qu'en `FragmentInstance` : exportez donc le
fichier en fragments. ddi-l a gardé l'agence, l'identifiant et la version de
chaque élément en l'écrivant : ses URN sont celles de `pets.xml`.

<!-- docs-test: skip needs ddigraph, which ddi2sdmx does not install; tests/data/sister/pets.ttl is the pets.ttl it writes -->

```bash
ddigraph export pets-fragment.xml -o pets.ttl --format turtle
```

Chargez ensuite la provenance et le RDF de ddigraph dans un même magasin.
`ddi2sdmx prov` demande l'extra `sparql` ; voir
[Interroger plusieurs conversions](provenance.md#interroger-plusieurs-conversions).

<!-- docs-test: needs pyoxigraph -->

```bash
ddi2sdmx prov load --db provdb pets_prov.ttl pets.ttl
```

Cette requête, enregistrée dans `trace.rq`, va de chaque dimension et de
chaque attribut à la variable DDI d'où il vient, puis à la question de cette
variable dans le graphe de ddigraph :

<!-- docs-test: excerpt trace.rq -->

```sparql
PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX disco: <http://rdf-vocabulary.ddialliance.org/discovery#>
PREFIX ddigraph: <https://pbisson44.github.io/ddigraph/ns/1.0/>
PREFIX ddi2sdmx: <https://ddi2sdmx.example.org/prov#>
SELECT ?type ?component ?question WHERE {
  ?component prov:wasDerivedFrom ?variable ;
             ddi2sdmx:sdmxType ?type .
  ?variable ddigraph:referencesQuestion/disco:questionText ?question .
  FILTER (?type IN ("Dimension", "DataAttribute"))
}
ORDER BY ?type
```

<!-- docs-test: shell -->

```bash
ddi2sdmx prov query --db provdb "$(cat trace.rq)"
```

<!-- docs-test: output -->

```text
DataAttribute  urn:sdmx:org.sdmx.infomodel.datastructure.DataAttribute=EXAMPLE:PETS(1.0.0).PET_COUNT  How many pets live in your home?
Dimension  urn:sdmx:org.sdmx.infomodel.datastructure.Dimension=EXAMPLE:PETS(1.0.0).REGION  Where do you live?
```

Tout magasin RDF qui lit le Turtle fait de même, rdflib par exemple.

Dans Neo4j, `ddigraph load` garde la même URN dans la propriété `urn` de
chaque nœud DDI-L. La provenance peut donc relier les nœuds SDMX que vous
chargez à leurs variables DDI par URN plutôt que par nom. La page de
ddigraph
[Relier par URN avec ddi2sdmx](https://pbisson44.github.io/ddigraph/fr/advanced/interoperability/#relier-par-urn-avec-ddi2sdmx)
montre comment.

## Garder des identités stables

Les deux ne se rejoignent que tant que les URN restent les mêmes.

- **Construisez une fois, puis modifiez.** `ddi.new_study()` donne de
  nouveaux identifiants à chaque exécution. Un script qui reconstruit l'étude
  donne une nouvelle URN à chaque élément, et la provenance d'une conversion
  plus ancienne ne rejoint plus le graphe. Enregistrez l'étude une fois. Puis
  ouvrez-la avec `ddi.read_ddi()` pour la modifier.
- **Changez la version, pas l'identifiant.** Une nouvelle version d'un
  élément a une nouvelle URN, et la provenance nomme la version que ddi2sdmx
  a lue. Chargez aussi la nouvelle version dans ddigraph, à côté de
  l'ancienne.

## Autres fichiers

- **Les exports Colectica** sont des fichiers `FragmentInstance` : les trois
  paquets les lisent tels quels. ddi-l peut les analyser avant.
- **Les fichiers DDI-L 3.1 et 3.2** vont aussi dans ddi2sdmx et ddigraph.
  ddi-l les vérifie et les analyse, mais n'écrit et ne convertit que du DDI
  3.3.
- **Les fichiers DDI-Codebook 2.5** vont directement dans ddi2sdmx et
  ddigraph ; ddi2sdmx lit aussi la version 2.6. ddi-l ne lit pas le
  DDI-Codebook, mais
  [le module 20 de son cours](https://pbisson44.github.io/ddi-l/latest/fr/curriculum/module-20-codebook-to-lifecycle/)
  réécrit un fichier DDI-Codebook en DDI-L.

## Installer les trois

<!-- docs-test: skip installs packages -->

```bash
pip install "ddi2sdmx[sparql]" ddigraph "ddi-l>=0.2.2"
```

Utilisez Python 3.12 ou plus récent, que demande ddigraph. ddi-l et ddi2sdmx
fonctionnent à partir de 3.11. Chaque paquet apporte sa propre copie des
schémas DDI : ils s'installent côte à côte. Les exemples de cette page ont été
vérifiés avec ddi-l 0.2.2, ddigraph 0.6.0 et ddi2sdmx 0.0.1.
