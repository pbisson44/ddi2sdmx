# Garder chaque version

Sortie canonique, identifiants de contenu et un magasin qui garde chaque structure publiée, avec son historique.

## Sortie canonique et identifiants de contenu

`--canonical` (clé `canonical`) écrit la sortie sous une forme fixe : des
fichiers au même contenu sont identiques à l'octet, quel que soit l'outil qui
les a produits. XML canonique 2.0 (sans déclaration XML ni blancs entre les
éléments) pour SDMX-ML, JSON compact à clés triées pour SDMX-JSON. À utiliser
avant de calculer une empreinte, de signer ou de comparer des sorties.

En Python, `result.content_ids()` nomme le message et chacun de ses artefacts
(listes de codes, schéma de concepts, structure de données, Dataflow) par
l'empreinte BLAKE3 de leur contenu, les mêmes que celles sous lesquelles
`ddi2sdmx store` les range. L'en-tête n'en fait pas partie : les mêmes
structures ont les mêmes identifiants dans tous les formats et à tout moment.

Deux autres rédacteurs servent aux vérifications et aux gros messages :
`ddi2sdmx.backends.sdmx_ml30.render_stream(message, fichier)` écrit le SDMX-ML
3.0 un artefact à la fois ; `ddi2sdmx.backends.generated.cross_check(message)`
(extra `ddi2sdmx[crosscheck]`) réécrit le message à partir du XSD officiel avec
`xmlschema` et liste toute différence avec le rédacteur principal.

## Garder chaque version : `ddi2sdmx store`

`store record` convertit avec une configuration et garde la version dans un
fichier, le magasin. Ici, une première version de la structure de l'enquête
sur la population active, valide à partir de 2024, puis une correction de
celle-ci, enregistrée un an plus tard, qui ajoute le texte des questions :

```toml title="lfs_2024.toml"
physical = "LFS.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
```

```toml title="lfs_2024_fix.toml"
physical = "LFS.xml"
questionnaire = "Ireland_LabourSurvey.xml"
agency = "IE_CSO"
dimensions = ["SEX", "REGION"]
artefact_version = "1.0.1"
```

```console
$ ddi2sdmx store record --db releases.db --config lfs_2024.toml \
    --subject IE_CSO:LFS --valid-from 2024-01-01 --recorded-at 2024-02-01
lineage e0fccb31c7861a663f227abc3263bb482c0f877c11c5a286535d13cc6f06c80d
fe6d75c3ff4a0d8fd9b6b659963b61cb5e8cc4a98707e86988946d8c5a5c1697
$ ddi2sdmx store record --db releases.db --config lfs_2024_fix.toml \
    --subject IE_CSO:LFS --valid-from 2024-01-01 --recorded-at 2025-03-01
lineage 1c2fd190828b44fa23546c654d5e73ab8584b2e7115267b574b6132dce11580e
f6d409c9e02c584ae2ae8cebd103194ab756f9ddc059f9031631945877e385bf
```

Chaque `record` affiche la racine de lignée (voir
[Provenance](provenance.md#lignée)), puis la racine de la version. Les autres
commandes lisent le magasin :

```console
$ ddi2sdmx store as-of --db releases.db --subject IE_CSO:LFS \
    --valid-at 2024-06-30 --known-at 2025-01-15 --output-sdmx then.xml
fe6d75c3ff4a0d8fd9b6b659963b61cb5e8cc4a98707e86988946d8c5a5c1697
$ ddi2sdmx store history --db releases.db --subject IE_CSO:LFS
fe6d75c3ff4a0d8f  valid 2024-01-01T00:00:00+00:00 .. ...  recorded 2024-02-01T00:00:00+00:00  superseded 2025-03-01T00:00:00+00:00
f6d409c9e02c584a  valid 2024-01-01T00:00:00+00:00 .. ...  recorded 2025-03-01T00:00:00+00:00
$ ddi2sdmx store diff --db releases.db fe6d75c3ff4a0d8f f6d409c9e02c584a
changed  conceptscheme
changed  context
$ ddi2sdmx store verify --db releases.db
All objects match their hashes.
```

- **Adressé par le contenu.** Chaque liste de codes, le schéma de concepts, la
  DSD et le Dataflow sont gardés une seule fois, sous l'empreinte BLAKE3 de
  leur contenu. Une version est l'arbre de ces empreintes, nommée par sa propre
  empreinte (sa *racine*) : des versions qui partagent une liste de codes la
  partagent sur le disque, `diff` compare des empreintes, et `verify`
  recalcule tout pour repérer toute modification sur le disque. Ici, seuls le
  schéma de concepts, qui a maintenant le texte des questions, et le
  `context`, qui contient la version, ont changé.
- **Bitemporel.** Chaque fait dit quelle version est *valide* de quand à quand
  (les périodes que décrivent les vagues) et *quand* il a été enregistré. Une
  correction du passé s'ajoute sans effacer : `as-of --known-at` répond à « que
  publiions-nous comme valide pour juin 2024, tel que connu en janvier 2025 ? »,
  ici la première version, puisque la correction est venue en mars 2025. Sans
  `--known-at`, `as-of` répond tel que connu maintenant : la correction.
  `history` montre le premier fait comme remplacé (*superseded*) au moment où
  la correction a été enregistrée. `record` enregistre à l'heure actuelle ;
  `--recorded-at` en donne une autre, pour rejouer un historique, comme ici.
  Pour un sujet, les heures d'enregistrement doivent avancer.
- **Racines courtes.** `diff` accepte le début d'une racine, comme les 16
  caractères qu'affiche `history`, et `lineage` le début d'une racine de
  lignée, si aucun autre objet ne commence de la même façon.
- **Lire, jamais créer.** Seul `record` crée le fichier du magasin ; les autres
  commandes s'arrêtent s'il n'existe pas. `as-of --output-sdmx` écrit dans
  l'en-tête l'heure donnée avec `--prepared`, sinon `SOURCE_DATE_EPOCH`, sinon
  maintenant.

## Modifier les paramètres à plusieurs

`ddi2sdmx.coedit.SharedSettings` (extra `ddi2sdmx[coedit]`) garde les
paramètres d'une conversion dans un document CRDT : plusieurs personnes
modifient chacune leur copie, même hors ligne, échangent leurs mises à jour
dans n'importe quel ordre, et toutes les copies finissent avec les mêmes
paramètres. `to_toml()` les écrit en fichier de configuration ; `save()` garde
l'état dans le magasin.
