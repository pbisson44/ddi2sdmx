# Rechercher dans vos métadonnées

Trouvez variables, codes, concepts et questions dans plusieurs fichiers DDI, en français et en anglais.

<!-- docs-test: given Health.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx search "sexe" --file LFS.xml --file Health.xml --db catalog.db
ddi2sdmx search "employmnet" --db catalog.db --kind variable   # les fautes de frappe passent
ddi2sdmx search --db catalog.db --related "LFS.xml:variable:V_SEX" --dot
```

Le catalogue (`ddi2sdmx.search.Catalog`) indexe les variables, codes,
concepts et questions de plusieurs fichiers. Il trouve l'anglais et le
français, avec ou sans accents et malgré les fautes de frappe, apprend de vos
libellés bilingues quels mots se traduisent, peut classer avec des vecteurs
(`--vectors`), relie chaque variable à sa liste de codes, son concept, sa
question et ses vagues, et apprend des résultats que vous choisissez
(`--chose CLÉ`, puis `--train` ; chaque entraînement repart des poids par
défaut et reste près d'eux, si bien qu'entraîner de nouveau sur les mêmes
choix ne change rien). Une recherche sans rien où chercher (ni `--file`, ni
index à `--db`) et une clé absente de l'index s'arrêtent sur une erreur.
`--related` affiche `-> codelist CLÉ` pour ce que l'élément a, et
`<- codelist of CLÉ` pour ce dont il est la liste de codes. En Python :

```python
from ddi2sdmx.search import Catalog

with Catalog("catalog.db") as cat:
    cat.add_file("LFS.xml")
    hits = cat.search("sexe", limit=3)
    links = cat.neighbours(hits[0].key)   # (sens, type, autre clé)
```

L'ancien index en mémoire reste disponible :

```python
from ddi2sdmx import MetadataIndex

idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
idx.search("employment status")          # recherche en texte libre
idx.concept_discovery("unemployment")    # recherche par thème
idx.quarter_diff("Q1 2020", "Q4 2020")   # ce qui a changé entre deux trimestres
idx.codelist_reuse_ranking()             # listes de codes les plus utilisées d'abord
```
