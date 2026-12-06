---
description: >-
  Comment la documentation d'étude et les structures SDMX qu'écrit ddi2sdmx
  correspondent à une fiche de catalogue DCAT, avec une courte recette Python
  qui en construit une.
---

# DCAT et catalogues de données

**DCAT**, le Data Catalog Vocabulary, est le vocabulaire du W3C qu'emploient
les catalogues de données pour décrire des jeux de données : leur titre, leurs
mots-clés et leur couverture, qui les publie et sous quelle licence, et les
fichiers ou services qui y donnent accès. La version 3 est devenue une
recommandation du W3C en août 2024.

**DCAT-AP**, le profil d'application pour les portails de données en Europe,
dit quelles propriétés DCAT une fiche doit ou devrait porter ; sa version
3.0.0 est parue en juin 2024. **StatDCAT-AP** étend DCAT-AP aux jeux de
données statistiques.

## ddi2sdmx écrit-il du DCAT ?

Non. ddi2sdmx lit du DDI et écrit du SDMX : il ne lit ni n'écrit de DCAT, et
le [rapport de la CEE-ONU](unece-report.md) qu'il suit ne traite pas de DCAT.

Mais deux de ses sorties contiennent l'essentiel de ce qu'il faut à une fiche
de catalogue sur un jeu de données statistiques :

- les **métadonnées de référence** ([guide](../guide/reference-metadata.md)) :
  le titre de l'étude, son résumé, ses mots-clés, sa couverture, son
  producteur et ses conditions d'accès ;
- les **structures SDMX** : la définition de structure de données (DSD) que
  suivent les données, et le flux de données qui nomme le jeu de données.

Cette page montre comment elles correspondent à DCAT, pour qu'une fiche de
catalogue puisse être construite à partir du même fichier DDI au lieu d'être
saisie de nouveau.

## La table de correspondance

Les valeurs viennent du rapport de métadonnées. En Python,
`ConversionResult.metadata.values` associe à chaque chemin DDI-Codebook ses
valeurs, un dictionnaire `{langue: texte}` par occurrence. Une étude DDI-L
passe par [sa table de correspondance](../guide/reference-metadata.md#la-table-de-correspondance)
vers les mêmes chemins.

### Du texte qui est une valeur DCAT tel quel

| Attribut de métadonnées | Élément DDI-Codebook | Propriété DCAT | Remarque |
|---|---|---|---|
| `CITATION.TITL` | `titl` | `dct:title` | Un littéral par langue |
| `STDY_INFO.ABSTRACT` | `abstract` | `dct:description` | Un littéral par langue |
| `STDY_INFO.KEYWORD` | `keyword` | `dcat:keyword` | Un littéral par mot-clé et par langue |
| `CITATION.IDNO` | `IDNo` | `dct:identifier` | Un littéral sans langue |
| `CITATION.VERSION` | `verStmt/version` | `dcat:version` | Nouveau dans DCAT 3 |

### Du texte qu'un catalogue veut comme ressource

DCAT attend ici des ressources : un IRI tiré d'un des vocabulaires du
catalogue, ou un nœud qui a ses propres propriétés. DDI contient du texte
libre : il faut donc faire correspondre le texte aux ressources du catalogue,
avec une table de conversion par exemple.

| Attribut de métadonnées | Élément DDI-Codebook | Propriété DCAT | Ce qu'attend DCAT |
|---|---|---|---|
| `STDY_INFO.TOPC_CLAS` | `topcClas` | `dcat:theme` | Un `skos:Concept` du schéma de thèmes du catalogue |
| `STDY_INFO.TIME_PRD` | `timePrd` | `dct:temporal` | Un `dct:PeriodOfTime` avec `dcat:startDate` et `dcat:endDate`. Le rapport contient deux valeurs, comme `start: 2025-01-01` et `end: 2025-12-31` |
| `STDY_INFO.NATION`, `STDY_INFO.GEOG_COVER` | `nation`, `geogCover` | `dct:spatial` | Un `dct:Location`, tiré d'une liste de pays ou de régions par exemple |
| `CITATION.DISTRBTR`, `CITATION.PRODUCER` | `distrbtr`, `producer` | `dct:publisher` | Un agent (`foaf:Agent`) |
| `CITATION.AUTH_ENTY` | `AuthEnty` | `dct:creator` | Un agent |
| `CITATION.CONTACT` | `contact` | `dcat:contactPoint` | Une vCard (`vcard:Kind`) |
| `DATA_ACCS.RESTRCTN`, `DATA_ACCS.CONDITIONS` | `restrctn`, `conditions` | `dct:accessRights`, et `dct:license` quand une licence est nommée | Un `dct:RightsStatement` ; un `dct:LicenseDocument` |
| `CITATION.DIST_DATE`, `CITATION.PROD_DATE` | `distDate`, `prodDate` | `dct:issued` | Une date. Le rapport contient le texte de l'élément, qui n'est pas toujours une date ISO |
| `STDY_INFO.DATA_KIND` | `dataKind` | `dct:type` | Un concept tiré d'un vocabulaire de types de jeux de données |

### Le côté SDMX

| SDMX | DCAT |
|---|---|
| Le flux de données (`--dataflow`) | Le `dcat:Dataset` que décrit la fiche : une fiche par flux de données |
| Les données qui suivent la DSD, en SDMX-ML ou en SDMX-CSV | Une `dcat:Distribution` dont le `dct:conformsTo` est l'URN de la DSD |
| Le service REST SDMX qui les sert : un [registre](../guide/registries.md) comme FMR, ou le service web d'une .Stat Suite | Un `dcat:DataService` avec `dcat:endpointURL` et `dcat:servesDataset` ; la distribution y renvoie par `dcat:accessService` |
| Les dimensions et attributs de la DSD | Les propriétés de StatDCAT-AP pour les dimensions et attributs d'un jeu de données statistiques |

StatDCAT-AP a aussi des propriétés pour le nombre de séries et l'unité de
mesure. Vérifiez leur espace de noms et leur portée dans la version que suit
votre catalogue : ils ont changé entre la version 1.0.1 et le projet 3.0.0.

### Sans place dans DCAT

L'univers, l'unité d'analyse et les méthodes (`STDY_INFO.UNIVERSE`,
`STDY_INFO.ANLY_UNIT` et les attributs `METHOD.*` : échantillonnage, mode de
collecte, pondération, taux de réponse) n'ont pas de propriété DCAT. Ils
restent dans le rapport de métadonnées SDMX, et la fiche de catalogue peut
renvoyer à l'endroit où le rapport est publié, avec `foaf:page` par exemple.

## Une recette

[rdflib](https://rdflib.readthedocs.io/), dont ddi2sdmx dépend déjà,
construit la fiche. Cette recette lit `travel.xml`, l'étude DDI-Codebook du
[guide des métadonnées de référence](../guide/reference-metadata.md), et
écrit les valeurs qui n'ont pas besoin de table de conversion :

<!-- docs-test: given travel.xml tests/data/ddi_codebook25_study.xml -->
<!-- docs-test: warns has no attribute for 2 kinds of study text -->

```python
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCAT, DCTERMS, RDF

from ddi2sdmx import convert

result = convert(
    "travel.xml", lang=["en", "fr"], dataflow=True, agency_id="IE_CSO", metadata=True
)
values = result.metadata.values  # chemin DDI-Codebook -> [{langue: texte}]

# Les textes d'étude qui sont des valeurs DCAT tels quels.
TEXTS = {
    "stdyDscr/citation/titlStmt/titl": DCTERMS.title,
    "stdyDscr/stdyInfo/abstract": DCTERMS.description,
    "stdyDscr/stdyInfo/subject/keyword": DCAT.keyword,
}
# Les codes : les mêmes dans toutes les langues.
CODES = {"stdyDscr/citation/titlStmt/IDNo": DCTERMS.identifier}

graph = Graph()
graph.bind("dcat", DCAT)
graph.bind("dct", DCTERMS)
dataset = URIRef("https://example.org/dataset/travel")
graph.add((dataset, RDF.type, DCAT.Dataset))
for path, prop in TEXTS.items():
    for texts in values.get(path, []):
        for lang, text in texts.items():
            graph.add((dataset, prop, Literal(text, lang=lang)))
for path, prop in CODES.items():
    for texts in values.get(path, []):
        for text in texts.values():
            graph.add((dataset, prop, Literal(text)))

# Les données SDMX suivent la DSD qu'a écrite ddi2sdmx.
sdmx = URIRef("https://example.org/dataset/travel/sdmx")
graph.add((dataset, DCAT.distribution, sdmx))
graph.add((sdmx, RDF.type, DCAT.Distribution))
graph.add((sdmx, DCTERMS.conformsTo, URIRef(result.structure.dsd_urn())))

print(graph.serialize(format="turtle"))
```

Elle affiche :

<!-- docs-test: output -->

```turtle
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dct: <http://purl.org/dc/terms/> .

<https://example.org/dataset/travel> a dcat:Dataset ;
    dct:description "The survey counts the trips that residents take, and what they spend."@en,
        "L'enquête compte les voyages des résidents et leurs dépenses."@fr ;
    dct:identifier "TSR-2025" ;
    dct:title "Travel Survey of Residents"@en ;
    dcat:distribution <https://example.org/dataset/travel/sdmx> ;
    dcat:keyword "tourism"@en,
        "travel"@en,
        "tourisme"@fr,
        "voyage"@fr .

<https://example.org/dataset/travel/sdmx> a dcat:Distribution ;
    dct:conformsTo <urn:sdmx:org.sdmx.infomodel.datastructure.DataStructure=IE_CSO:TRAVEL(1.0.0)> .
```

- Les IRI sous `https://example.org/` tiennent la place de ceux que crée le
  catalogue.
- Chaque littéral porte la langue de son texte. Un élément sans `xml:lang`
  prend celle du fichier (`xml:lang="en"` sur `codeBook` ici).
- `metadata=True` construit le rapport sans écrire de fichier. Python affiche
  aussi l'avertissement sur les textes d'étude qui n'ont pas d'attribut,
  comme dans le guide.

## Ce qui manque encore à la fiche

DDI ne contient pas tout ce que demande un catalogue. DCAT-AP, par exemple,
exige qu'un jeu de données ait `dct:title` et `dct:description`, et qu'une
distribution ait `dcat:accessURL`. Il recommande un éditeur, un point de
contact, des thèmes et une licence, sous forme de ressources. L'URL d'accès,
la licence, les thèmes et l'IRI de l'éditeur sont des choix du catalogue :
ajoutez-les là où la fiche est construite. Vérifiez le profil que suit votre
catalogue : DCAT-AP, un profil national, ou StatDCAT-AP.

## Pourquoi ddi2sdmx vous laisse cette étape

- L'essentiel d'une fiche de catalogue relève des choix du catalogue : ses
  IRI, ses thèmes, son éditeur et sa licence. DDI n'en contient aucun.
- Chaque catalogue suit un profil, et les profils diffèrent sur ce qui est
  exigé.
- Les catalogues moissonnent souvent leurs fiches depuis un portail ou un
  registre SDMX plutôt que de recevoir des fichiers.

ddi2sdmx donne donc les valeurs et cette page la correspondance ; la fiche se
construit là où ces choix se font.

## Sources

- [Data Catalog Vocabulary (DCAT), version 3](https://www.w3.org/TR/vocab-dcat-3/),
  recommandation du W3C, 22 août 2024.
- [DCAT-AP 3.0.0](https://semiceu.github.io/DCAT-AP/releases/3.0.0/),
  juin 2024.
- [StatDCAT-AP 1.0.1](https://interoperable-europe.ec.europa.eu/sites/default/files/distribution/access_url/2019-05/0812e528-c428-4832-b674-d5b9c68d1b42/StatDCAT-AP_1.0.1.pdf)
  (PDF, mai 2019) et le
  [projet StatDCAT-AP 3.0.0](https://semiceu.github.io/StatDCAT-AP/drafts/3.0.0).
