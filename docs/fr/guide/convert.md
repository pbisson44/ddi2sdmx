# Convertir une étude

Choisissez les dimensions, les langues, et la vague d'un fichier de série ou le tableau agrégé d'un fichier DDI-Codebook. Chaque commande fonctionne aussi en Python ; l'appel équivalent suit chaque exemple.

## Une seule étude

<!-- docs-test: given health_survey.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx inspect health_survey.xml
ddi2sdmx convert --physical health_survey.xml \
    --dimension PROV --dimension GENHLTH \
    --agency CA_STATCAN --output-sdmx health_DSD.xml --validate
```

```python
from ddi2sdmx import convert

convert("health_survey.xml", agency_id="CA_STATCAN",
        dimensions=["PROV", "GENHLTH"],
        output_sdmx="health_DSD.xml", validate=True)
```

`--dimension` accepte le nom de variable DDI-L ou l'ID SDMX affiché par
`inspect`, sans tenir compte de la casse. Toute variable non nommée devient un
attribut ; les attributs codés gardent leur liste de codes.

Sans dimensions nommées, chaque variable codée devient une dimension, et
`ddi2sdmx` affiche un avertissement au-delà de 15.

---

## Une DSD bilingue

```bash
ddi2sdmx convert --physical health_survey.xml --lang en --lang fr \
    --dimension PROV --dimension GENHLTH \
    --agency CA_STATCAN --output-sdmx health_DSD.xml --validate
```

```python
convert("health_survey.xml", agency_id="CA_STATCAN", lang=["en", "fr"],
        dimensions=["PROV", "GENHLTH"],
        output_sdmx="health_DSD.xml", validate=True)
```

- Chaque nom et description est écrit une fois par langue présente dans le
  fichier DDI-L, dans l'ordre donné.
- `fr` correspond à `fr-CA`, `fr-FR`, etc.
- Un élément sans texte français n'a pas de nom français. Son nom anglais reste
  marqué `en` ; il n'est jamais présenté comme du français.
- Les IDs ne dépendent pas de la langue : un même fichier donne toujours les
  mêmes IDs.

Les libellés sont lus dans `r:Label`, `r:Description`, `r:Title` et le texte
des questions (`QuestionText` avec `xml:lang` ou `audienceLanguage`).

---

## Une vague d'un fichier de série

Un fichier de série (Group) peut contenir un PhysicalInstance par vague ou par
trimestre.

<!-- docs-test: given lfs_series.xml demo/Ireland_LFS_Series.xml -->

```bash
ddi2sdmx inspect lfs_series.xml            # liste chaque vague et son ID
ddi2sdmx convert --physical lfs_series.xml \
    --physical-instance "Q3 2022 LFS" --dimension Sex --dimension D_ILOSTAT \
    --dataflow --validate --output-sdmx lfs_2022q3.xml
```

```python
convert("lfs_series.xml", physical_instance="Q3 2022 LFS",
        dimensions=["Sex", "D_ILOSTAT"], dataflow=True)
```

- La vague peut être donnée par son ID DDI-L, qui doit correspondre
  exactement, ou par son titre dans n'importe quelle langue, sans tenir compte
  de la casse.
- Seules les variables listées par les DataRelationships de cette vague sont
  utilisées.
- La DSD prend le titre de la vague comme nom et, sauf `--dsd-id`, comme ID
  (`Q3_2022_LFS`). L'ID vient du premier titre de la vague dans le fichier, quel que soit
  `--lang` : il est le même dans toutes les langues.

Pour le fichier `Survey_series.xml` du [cours](../curriculum/index.md), à
deux vagues :

```mermaid
--8<-- "docs/figures/fr/series-waves.mmd"
```

Sans `--physical-instance`, toutes les vagues vont dans une seule DSD et un
avertissement le signale. Cette DSD n'a pas de vague unique dont prendre le
nom : son nom est son ID (`SURVEY SERIES`).
Pour convertir chaque vague, lisez le fichier une seule fois avec
`ddi2sdmx.parser.document.parse_document` et parcourez
`doc.physical_instances`. C'est exactement ce que fait
`demo/demo_lfs_quarterly.py`.

---

## Un tableau agrégé (nCube)

Un fichier DDI-Codebook peut décrire des tableaux agrégés dans
`dataDscr/nCube` : les variables qui croisent le tableau (`dmns`) et la
variable que contiennent ses cellules (`measure`). C'est le cas du tableau 5
du [rapport de la CEE-ONU](../concepts/unece-report.md). `--ncube` construit
la DSD d'un tableau :

<!-- docs-test: given population.xml tests/data/ddi_codebook25_ncube.xml -->

```bash
ddi2sdmx inspect population.xml            # liste les tableaux sous « Aggregate tables »
ddi2sdmx convert --physical population.xml --ncube NC_POP \
    --lang en --lang fr --output-sdmx pop_DSD.xml --validate
```

```python
convert("population.xml", ncube="NC_POP", lang=["en", "fr"], validate=True)
```

- Le tableau peut être donné par son `@ID`, qui doit correspondre
  exactement, ou par son `@name` ou son titre (`labl`) dans n'importe quelle
  langue, sans tenir compte de la casse.
- Ses `dmns` deviennent les dimensions, dans l'ordre de `@rank` ; un `dmns`
  sans rang vient après ceux qui en ont un. Une variable temporelle
  (`@temporal="Y"`) devient `TIME_PERIOD`.
- `OBS_VALUE` prend son nom et sa description de la variable de `measure`.
- L'unité de la mesure (`@measUnit`) devient l'attribut `UNIT_MEASURE`, sa
  méthode d'agrégation (`@aggrMeth`) l'attribut `AGGR_METH` et son échelle
  (`@scale`) l'attribut `UNIT_MULT`. Chacun contient la seule valeur que
  donne le tableau. `UNIT_MEASURE` et `UNIT_MULT` réutilisent les concepts
  inter-domaines SDMX, et `UNIT_MULT` prend les codes de `CL_UNIT_MULT` de
  SDMX : l'échelle doit donc être une puissance de dix (`1000`,
  `thousands`) ; toute autre échelle est laissée de côté, avec un
  avertissement.
- La DSD prend le `@name` du tableau comme ID, sauf `--dsd-id`, et son titre
  comme nom.

Un tableau donne ses propres dimensions : `--ncube` ne se combine donc pas
avec `--dimension`, `--key-from` ou `--physical-instance`. Un
[fichier de règles](mapping-rules.md) choisit toujours quoi réutiliser ; ses
règles de dimension sont laissées de côté, avec un avertissement. Seule la
première `measure` d'un tableau est utilisée ; un avertissement nomme les
autres.

Sans `--ncube`, un fichier qui contient des tableaux est converti variable
par variable, comme avant, et un avertissement nomme les tableaux.
`inspect --ncube NC_POP` montre les composantes que donne le tableau, et
`inspect --write-config` liste les tableaux en lignes `ncube` commentées.

Les fichiers DDI-Codebook 2.6 sont lus comme les 2.5. Aucun schéma 2.6 n'est
encore fourni : `--validate-input` refuse donc un fichier 2.6 au lieu de le
vérifier avec le schéma 2.5.
