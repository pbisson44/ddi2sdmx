# Provenance

Enregistrez l'origine de chaque élément SDMX, interrogez plusieurs conversions en SPARQL et signez ce que vous publiez.

Quand `output_prov` est défini, `ddi2sdmx` écrit également un fichier **PROV-O** :
Turtle, ou JSON-LD quand le nom se termine par `.jsonld` ou `.json`. Il enregistre, jusqu'à
chaque élément :

- **Les entrées :** chaque fichier source comme `prov:Entity`, avec son nom
  (jamais son chemin) et ses sommes de contrôle SHA-256 et BLAKE3.
- **La conversion :** une `prov:Activity` avec son heure, l'organisme et la
  version de `ddi2sdmx` qui l'a exécutée, et tous les paramètres utilisés
  (`ddi2sdmx:settings`, JSON).
- **Chaque élément SDMX :** chaque liste de codes, code, concept, dimension,
  attribut, le schéma de concepts, la DSD et le Dataflow est une entité nommée
  par son URN SDMX (p. ex.
  `urn:sdmx:org.sdmx.infomodel.codelist.Code=IE:CL_SEX(1.0.0).1`), membre de la
  sortie (`prov:hadMember`).
- **L'origine de chacun :** `prov:wasDerivedFrom` l'élément DDI dont il vient,
  nommé par son URN DDI (`urn:ddi:organisme:id:version`) quand le fichier en
  donne un, avec `ddi2sdmx:inFile`, `ddi2sdmx:line` et la place exacte de
  l'élément dans le fichier, `ddi2sdmx:byteStart` et `ddi2sdmx:byteEnd` (du
  `<` de sa balise ouvrante à juste après sa balise fermante). Une
  composante fusionnée à partir de plusieurs variables dérive de chacune. Un
  concept dont la description est le texte d'une question dérive aussi de ce
  `QuestionItem`, dans le fichier d'où il a été lu (le questionnaire ou le
  fichier DDI).
- **La racine de lignée** (`ddi2sdmx:lineageRoot` sur l'activité) : la racine
  d'un graphe de Merkle sur les fichiers d'entrée, les paramètres, chaque
  artefact et les octets de sortie (voir plus bas).

Les plages d'octets viennent du lecteur Rust s'il est installé, sinon d'expat ;
les tests vérifient que les deux concordent : le fichier de provenance ne dépend
pas du lecteur. Avec la même entrée, les mêmes paramètres et
`SOURCE_DATE_EPOCH`, il est identique octet pour octet, comme la sortie SDMX.

Pour la dimension `SEX` de la conversion de l'enquête sur la population
active du cours, le fichier contient ce graphe. Comme dans les diagrammes
PROV-O du W3C, les entités sont en jaune, l'activité en bleu et les agents
en orange :

```mermaid
--8<-- "docs/figures/fr/lfs-provenance.mmd"
```

## Interroger plusieurs conversions

`ddi2sdmx prov load --db prov.db *.ttl`
garde des fichiers de provenance dans une base Oxigraph (extra
`ddi2sdmx[sparql]`), chacun dans son graphe nommé. `ddi2sdmx prov trace --db
prov.db URN` répond à « quel élément DDI, dans quel fichier, à quelle ligne et
quels octets, est devenu cet élément SDMX ? » ; `ddi2sdmx prov query --db
prov.db 'SELECT ...'` exécute toute requête SELECT ou ASK sur tous les graphes
(préfixes `prov:` et `ddi2sdmx:` prédéfinis). Les
requêtes restent locales : `SERVICE` est refusé.

## Lignée

Chaque nœud du graphe de lignée est nommé par l'empreinte BLAKE3 de son contenu et de
ses parents, comme dans Git : un nœud par fichier d'entrée, un pour les
réglages, un par artefact, un pour le message, un pour la sortie. Les fichiers
d'entrée sont le fichier DDI et, quand ils servent, le questionnaire, les règles
de correspondance, les fichiers `reuse_from` et le CSV `key_from`. Un octet
d'entrée ou un réglage modifié change la racine. La racine du fichier de
provenance et celle qu'affiche `ddi2sdmx store record` sont les mêmes, pour la
même conversion. `ddi2sdmx store record` garde le graphe avec la
version et affiche sa racine ; `ddi2sdmx store lineage --db s.db RACINE --check
entree.xml` l'affiche et dit si un fichier d'entrée correspond encore.

## Signature

`ddi2sdmx sign LFS_DSD.xml LFS_prov.ttl` (extra
`ddi2sdmx[sign]`) signe des fichiers avec Sigstore, sans clé : la signature est
liée à une identité OpenID Connect (`DDI2SDMX_SIGSTORE_TOKEN`, ou celle de la
CI, p. ex. GitHub Actions avec `id-token: write`) et journalisée publiquement ;
chaque fichier reçoit un paquet `FICHIER.sigstore.json`. `ddi2sdmx
verify-signature LFS_DSD.xml --identity QUI --issuer
https://token.actions.githubusercontent.com` en vérifie un. Signez la forme
canonique (`--canonical`), pour que la signature porte sur le contenu. Le
paquet publié porte lui-même des attestations PyPI.

`sign` vérifie que chaque fichier existe avant d'en signer un seul. Les deux
commandes ont besoin du réseau : la signature passe par l'autorité de
certification et le journal public de Sigstore, et la vérification télécharge la
racine de confiance de Sigstore, gardée ensuite en cache dans votre dossier
personnel. Chaque échec dit ce qui ne va pas : aucune identité pour signer, une
racine de confiance impossible à télécharger, un fichier qui n'est pas un paquet
Sigstore, ou une signature qui ne tient pas.

Le fichier de provenance ne remplace pas les métadonnées DDI-L.
Il enregistre comment les artefacts SDMX ont été générés à partir d'une source
DDI.
