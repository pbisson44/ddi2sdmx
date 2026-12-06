---
description: >-
  Écrire la documentation d'étude d'un fichier DDI-Codebook ou DDI-L en
  métadonnées de référence SDMX : une structure de métadonnées et un rapport
  de métadonnées, en SDMX-ML 3.0.
---

# Écrire des métadonnées de référence

Un fichier DDI documente son étude autant que ses variables : le titre et les
auteurs, ce que couvre l'étude, comment les données ont été recueillies et qui
peut les utiliser. En SDMX, cette documentation est faite de **métadonnées de
référence**. `--output-msd` et `--output-metadata` les écrivent à côté de la
DSD, comme le décrit la section 4.3 du
[rapport de la CEE-ONU](../concepts/unece-report.md). Ils lisent DDI-Codebook
et, par une table de correspondance vers la même structure, DDI-L
([Les études DDI-Lifecycle](#les-études-ddi-lifecycle)).

## Les écrire

<!-- docs-test: given travel.xml tests/data/ddi_codebook25_study.xml -->

```bash
ddi2sdmx convert --physical travel.xml --lang en --lang fr --dataflow \
    --output-sdmx travel_dsd.xml \
    --output-msd travel_msd.xml \
    --output-metadata travel_metadata.xml --validate
```

<!-- docs-test: output -->

```text
Warning: The metadata structure has no attribute for 2 kinds of study text, left out of the metadata report: stdyDscr/citation/prodStmt/software, stdyDscr/method/notes.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-Codebook 2.5
...
Metadata values: 51
```

<!-- docs-test: warns The metadata structure has no attribute for 2 kinds of study text -->

```python
from ddi2sdmx import convert

result = convert(
    "travel.xml", lang=["en", "fr"], dataflow=True,
    output_sdmx="travel_dsd.xml",
    output_msd="travel_msd.xml",
    output_metadata="travel_metadata.xml",
    validate=True,
)
print(result.metadata.n_values, result.metadata.unmapped)
```

Sortie attendue :

```text
51 ('stdyDscr/citation/prodStmt/software', 'stdyDscr/method/notes')
```

Chaque option écrit un fichier, et chacune peut être demandée seule. Dans un
[fichier de configuration](config.md), ce sont `output_msd` et
`output_metadata`. En Python, `metadata=True` construit `result.metadata`
sans écrire aucun des deux fichiers.

| Fichier | Ce qu'il contient |
| --- | --- |
| `--output-msd` | Un message de structure : le schéma de concepts `CS_DDI_C_MSD`, la structure de métadonnées `DDI_C_MSD` et un flux de métadonnées `MDF_<ID>`, qui relie la structure à sa cible. |
| `--output-metadata` | Un message `GenericMetadata` : un ensemble de métadonnées, `MDS_<ID>`, nommé d'après l'étude, avec la documentation de l'étude. |

`<ID>` est l'ID du Dataflow, ou celui de la DSD s'il n'y a pas de Dataflow.
La cible des métadonnées est la même : le Dataflow, sinon la DSD. L'agence et
l'heure de l'en-tête sont celles de la DSD. Le flux de métadonnées et le jeu
de métadonnées prennent la version de la DSD ; la structure de métadonnées et
son schéma de concepts gardent la leur, `1.0.0` (`MSD_VERSION`), qui ne change
que si la structure change : chaque conversion renvoie ainsi à la même
structure.

Les deux fichiers sont en SDMX-ML 3.0, quel que soit `--format` : les messages
de métadonnées de SDMX-ML 2.1 et de SDMX-JSON ne sont pas écrits. Pour les
publier, `plan --metadata` et `apply --metadata` les envoient à FMR ou à la
suite .Stat sous la forme que chacun prend : voir
[Publier dans un registre](registries.md#publier-aussi-les-métadonnées-de-référence).

## La structure de métadonnées

La structure est propre à ddi2sdmx, écrite d'après le schéma DDI-Codebook 2.5 :

- **Deux niveaux.** Cinq groupes contiennent les attributs : `DOC_CITATION`,
  la citation de la documentation (`docDscr`), et quatre pour l'étude
  (`stdyDscr`) : `CITATION`, `STDY_INFO` (portée), `METHOD` et `DATA_ACCS`
  (accès). La .Stat Suite montre un seul niveau sous un groupe : la structure
  ne s'imbrique donc pas plus profond ; le chemin DDI de chaque attribut est
  dans son concept.
- **Les groupes ne font que regrouper.** Ils sont de présentation : ils
  contiennent des attributs et jamais de valeur.
- **Les IDs sont les noms des éléments DDI**, en majuscules, avec un trait de
  soulignement entre les mots : `AuthEnty` donne `AUTH_ENTY`. Ceux de la
  documentation commencent par `DOC_`.
- **Chaque attribut est facultatif** (`minOccurs="0"`), et se répète
  (`maxOccurs="unbounded"`) quand DDI permet à son élément de se répéter :
  tous sauf les deux titres.
- **Les valeurs sont du texte, en toute langue** (`isMultiLingual`).
- **Chaque attribut a un concept** dans `CS_DDI_C_MSD`, nommé en anglais et en
  français, dont la description donne l'élément DDI qu'il reprend. Les noms
  de la structure et de ses concepts sont dans les deux langues quel que
  soit `--lang` : ils font partie de la version 1.0.0.

??? info "Les 64 attributs"

    L'élément DDI est son chemin depuis `codeBook`. Les groupes sont en gras.

    <div class="id-table" markdown>

    | Attribut | Élément DDI | Nom | Se répète |
    | --- | --- | --- | --- |
    | **`DOC_CITATION`** | `docDscr/citation` | Citation de la documentation | — |
    | &nbsp;&nbsp;`DOC_TITL` | `docDscr/citation/titlStmt/titl` | Titre de la documentation | non (une fois) |
    | &nbsp;&nbsp;`DOC_IDNO` | `docDscr/citation/titlStmt/IDNo` | Identifiant de la documentation | oui |
    | &nbsp;&nbsp;`DOC_AUTH_ENTY` | `docDscr/citation/rspStmt/AuthEnty` | Auteur de la documentation | oui |
    | &nbsp;&nbsp;`DOC_PRODUCER` | `docDscr/citation/prodStmt/producer` | Producteur de la documentation | oui |
    | &nbsp;&nbsp;`DOC_PROD_DATE` | `docDscr/citation/prodStmt/prodDate` | Date de production de la documentation | oui |
    | &nbsp;&nbsp;`DOC_VERSION` | `docDscr/citation/verStmt/version` | Version de la documentation | oui |
    | **`CITATION`** | `stdyDscr/citation` | Citation de l'étude | — |
    | &nbsp;&nbsp;`TITL` | `stdyDscr/citation/titlStmt/titl` | Titre | non (une fois) |
    | &nbsp;&nbsp;`SUB_TITL` | `stdyDscr/citation/titlStmt/subTitl` | Sous-titre | oui |
    | &nbsp;&nbsp;`ALT_TITL` | `stdyDscr/citation/titlStmt/altTitl` | Autre titre | oui |
    | &nbsp;&nbsp;`PAR_TITL` | `stdyDscr/citation/titlStmt/parTitl` | Titre parallèle | oui |
    | &nbsp;&nbsp;`IDNO` | `stdyDscr/citation/titlStmt/IDNo` | Identifiant | oui |
    | &nbsp;&nbsp;`AUTH_ENTY` | `stdyDscr/citation/rspStmt/AuthEnty` | Auteur | oui |
    | &nbsp;&nbsp;`OTH_ID` | `stdyDscr/citation/rspStmt/othId` | Autre contributeur | oui |
    | &nbsp;&nbsp;`PRODUCER` | `stdyDscr/citation/prodStmt/producer` | Producteur | oui |
    | &nbsp;&nbsp;`COPYRIGHT` | `stdyDscr/citation/prodStmt/copyright` | Droit d'auteur | oui |
    | &nbsp;&nbsp;`PROD_DATE` | `stdyDscr/citation/prodStmt/prodDate` | Date de production | oui |
    | &nbsp;&nbsp;`PROD_PLAC` | `stdyDscr/citation/prodStmt/prodPlac` | Lieu de production | oui |
    | &nbsp;&nbsp;`FUND_AG` | `stdyDscr/citation/prodStmt/fundAg` | Organisme de financement | oui |
    | &nbsp;&nbsp;`GRANT_NO` | `stdyDscr/citation/prodStmt/grantNo` | Numéro de subvention | oui |
    | &nbsp;&nbsp;`DISTRBTR` | `stdyDscr/citation/distStmt/distrbtr` | Distributeur | oui |
    | &nbsp;&nbsp;`CONTACT` | `stdyDscr/citation/distStmt/contact` | Personne-ressource | oui |
    | &nbsp;&nbsp;`DIST_DATE` | `stdyDscr/citation/distStmt/distDate` | Date de diffusion | oui |
    | &nbsp;&nbsp;`SER_NAME` | `stdyDscr/citation/serStmt/serName` | Série | oui |
    | &nbsp;&nbsp;`SER_INFO` | `stdyDscr/citation/serStmt/serInfo` | Description de la série | oui |
    | &nbsp;&nbsp;`VERSION` | `stdyDscr/citation/verStmt/version` | Version | oui |
    | &nbsp;&nbsp;`BIBL_CIT` | `stdyDscr/citation/biblCit` | Citation bibliographique | oui |
    | **`STDY_INFO`** | `stdyDscr/stdyInfo` | Portée de l'étude | — |
    | &nbsp;&nbsp;`KEYWORD` | `stdyDscr/stdyInfo/subject/keyword` | Mot-clé | oui |
    | &nbsp;&nbsp;`TOPC_CLAS` | `stdyDscr/stdyInfo/subject/topcClas` | Sujet | oui |
    | &nbsp;&nbsp;`ABSTRACT` | `stdyDscr/stdyInfo/abstract` | Résumé | oui |
    | &nbsp;&nbsp;`TIME_PRD` | `stdyDscr/stdyInfo/sumDscr/timePrd` | Période couverte | oui |
    | &nbsp;&nbsp;`COLL_DATE` | `stdyDscr/stdyInfo/sumDscr/collDate` | Dates de collecte | oui |
    | &nbsp;&nbsp;`NATION` | `stdyDscr/stdyInfo/sumDscr/nation` | Pays | oui |
    | &nbsp;&nbsp;`GEOG_COVER` | `stdyDscr/stdyInfo/sumDscr/geogCover` | Couverture géographique | oui |
    | &nbsp;&nbsp;`GEOG_UNIT` | `stdyDscr/stdyInfo/sumDscr/geogUnit` | Unité géographique | oui |
    | &nbsp;&nbsp;`ANLY_UNIT` | `stdyDscr/stdyInfo/sumDscr/anlyUnit` | Unité d'analyse | oui |
    | &nbsp;&nbsp;`UNIVERSE` | `stdyDscr/stdyInfo/sumDscr/universe` | Univers | oui |
    | &nbsp;&nbsp;`DATA_KIND` | `stdyDscr/stdyInfo/sumDscr/dataKind` | Type de données | oui |
    | **`METHOD`** | `stdyDscr/method` | Méthodologie | — |
    | &nbsp;&nbsp;`TIME_METH` | `stdyDscr/method/dataColl/timeMeth` | Dimension temporelle du plan | oui |
    | &nbsp;&nbsp;`DATA_COLLECTOR` | `stdyDscr/method/dataColl/dataCollector` | Collecteur des données | oui |
    | &nbsp;&nbsp;`FREQUENC` | `stdyDscr/method/dataColl/frequenc` | Fréquence de collecte | oui |
    | &nbsp;&nbsp;`SAMP_PROC` | `stdyDscr/method/dataColl/sampProc` | Méthode d'échantillonnage | oui |
    | &nbsp;&nbsp;`DEVIAT` | `stdyDscr/method/dataColl/deviat` | Écarts au plan d'échantillonnage | oui |
    | &nbsp;&nbsp;`COLL_MODE` | `stdyDscr/method/dataColl/collMode` | Mode de collecte | oui |
    | &nbsp;&nbsp;`RES_INSTRU` | `stdyDscr/method/dataColl/resInstru` | Instrument de recherche | oui |
    | &nbsp;&nbsp;`COLL_SITU` | `stdyDscr/method/dataColl/collSitu` | Conditions de la collecte | oui |
    | &nbsp;&nbsp;`ACT_MIN` | `stdyDscr/method/dataColl/actMin` | Mesures contre les pertes | oui |
    | &nbsp;&nbsp;`WEIGHT` | `stdyDscr/method/dataColl/weight` | Pondération | oui |
    | &nbsp;&nbsp;`CLEAN_OPS` | `stdyDscr/method/dataColl/cleanOps` | Opérations de nettoyage | oui |
    | &nbsp;&nbsp;`RESP_RATE` | `stdyDscr/method/anlyInfo/respRate` | Taux de réponse | oui |
    | &nbsp;&nbsp;`EST_SMP_ERR` | `stdyDscr/method/anlyInfo/EstSmpErr` | Estimation de l'erreur d'échantillonnage | oui |
    | &nbsp;&nbsp;`DATA_APPR` | `stdyDscr/method/anlyInfo/dataAppr` | Autre évaluation des données | oui |
    | **`DATA_ACCS`** | `stdyDscr/dataAccs` | Accès aux données | — |
    | &nbsp;&nbsp;`ACCS_PLAC` | `stdyDscr/dataAccs/setAvail/accsPlac` | Lieu de conservation des données | oui |
    | &nbsp;&nbsp;`AVL_STATUS` | `stdyDscr/dataAccs/setAvail/avlStatus` | Disponibilité | oui |
    | &nbsp;&nbsp;`CONF_DEC` | `stdyDscr/dataAccs/useStmt/confDec` | Confidentialité | oui |
    | &nbsp;&nbsp;`SPEC_PERM` | `stdyDscr/dataAccs/useStmt/specPerm` | Autorisations spéciales | oui |
    | &nbsp;&nbsp;`RESTRCTN` | `stdyDscr/dataAccs/useStmt/restrctn` | Restrictions | oui |
    | &nbsp;&nbsp;`CIT_REQ` | `stdyDscr/dataAccs/useStmt/citReq` | Comment citer les données | oui |
    | &nbsp;&nbsp;`CONDITIONS` | `stdyDscr/dataAccs/useStmt/conditions` | Conditions d'utilisation | oui |
    | &nbsp;&nbsp;`DISCLAIMER` | `stdyDscr/dataAccs/useStmt/disclaimer` | Avis de non-responsabilité | oui |

    </div>

## Comment le rapport est rempli

- **Une occurrence par élément DDI.** Deux éléments `AuthEnty` donnent deux
  occurrences de `AUTH_ENTY`.
- **Les traductions forment une seule occurrence.** Un élément dans une autre
  langue, juste après un élément de même nom, en est la traduction :

    <!-- docs-test: excerpt travel.xml -->

    ```xml
    <keyword>travel</keyword>
    <keyword xml:lang="fr">voyage</keyword>
    ```

    donne un seul `KEYWORD`, avec un texte anglais et un texte français.
- **Les dates comptent comme du texte.** Un élément de date sans texte donne
  son `@date`, précédé de son `@event` s'il en a un : `<timePrd event="start"
  date="2025-01-01"/>` donne `start: 2025-01-01`.
- **Le vide est omis.** Un élément vide n'écrit rien, et un groupe sans rien
  dessous n'est pas écrit.
- **Les langues suivent `--lang`**, comme pour la DSD. Un texte sans traduction
  dans une langue demandée est écrit dans sa propre langue, et jamais
  étiqueté avec une autre.

## Ce qui est laissé de côté

Les textes DDI pour lesquels la structure n'a pas d'attribut ne sont pas
perdus en silence. L'avertissement nomme leurs chemins DDI, et
`result.metadata.unmapped` les liste, dans l'ordre du fichier. Parmi eux :

- les éléments que la structure ne couvre pas, comme `prodStmt/software`,
  `method/notes` ou `othrStdyMat` ;
- un second `titl`, que DDI n'autorise pas : il est listé comme
  `stdyDscr/citation/titlStmt/titl (after the first)`.

Les variables (`dataDscr`) et les fichiers (`fileDscr`) ne sont pas dans le
rapport : c'est ce que décrit la DSD.

## Les études DDI-Lifecycle

Un fichier DDI-L documente son étude dans un `StudyUnit`, ou un `Group` de
`StudyUnit`, et dans les objets qu'ils utilisent : une `DataCollection` avec
sa `Methodology` et ses `ProcessingEvent`, et une `Archive`. ddi2sdmx fait
correspondre leurs textes à la même structure, `DDI_C_MSD` : une seule
structure dans un registre sert aux fichiers des deux sortes. Les options
sont les mêmes :

<!-- docs-test: given travel33.xml tests/data/study33_instance.xml -->

```bash
ddi2sdmx convert --physical travel33.xml --lang en --lang fr --dataflow \
    --output-sdmx travel_dsd.xml \
    --output-msd travel_msd.xml \
    --output-metadata travel_metadata.xml --validate
```

<!-- docs-test: output -->

```text
Warning: The metadata structure has no attribute for 5 kinds of study text, left out of the metadata report: StudyUnit/Citation/InternationalIdentifier/ManagingAgency, StudyUnit/Purpose, DataCollection/Label, DataCollection/CollectionEvent/DataCollectionFrequency, Methodology/TimeMethod/TypeOfTimeMethod.
SDMX validation passed.

--- Conversion summary ---
Input          : DDI-L 3.3
...
Metadata values: 55
```

DDI-L 3.1, 3.2 et 3.3 sont lus, dans une `DDIInstance` ou une
`FragmentInstance`.

### Quelle étude

Un fichier DDI-L peut documenter plusieurs études : une série a un
`StudyUnit` par vague, souvent réunis par un `Group`. Le rapport en documente
une, choisie dans cet ordre :

1. **L'étude de la vague.** Quand une vague est connue, parce que vous l'avez
   choisie avec `--physical-instance` ou que le fichier n'a qu'une
   `PhysicalInstance` : le `StudyUnit` qui contient cette `PhysicalInstance`
   ou qui y renvoie (`PhysicalInstanceReference`). Si plusieurs le font, le
   premier, avec un avertissement.
2. **Sinon, le seul `Group` du fichier.** C'est le cas quand les vagues
   d'une série sont converties ensemble, sans `--physical-instance`.
3. **Sinon, la cible de `TopLevelReference`**, dans une
   `FragmentInstance`.
4. **Sinon, le seul `StudyUnit` du fichier.**
5. **Sinon, aucune.** Le rapport est vide, et un avertissement nomme les
   études et demande une vague avec `--physical-instance`.

`result.metadata.source` nomme l'étude, par exemple
`StudyUnit ca.example:su-travel`.

D'autres objets complètent ce qui manque à l'étude :

- **Le Group et ses études.** Pour un `StudyUnit`, les `Group` qui le
  contiennent ou y renvoient ; pour un `Group`, ses `StudyUnit`. Ils donnent
  les attributs pour lesquels l'étude n'a pas de texte : le `StudyUnit` d'une
  vague a souvent son propre titre et ses dates, et laisse le résumé et
  l'univers au `Group`.
- **Les objets qu'utilise l'étude.** Sa `DataCollection` et son `Archive`, la
  `Methodology` de la `DataCollection`, et ses `ProcessingEvent`, directement
  ou par un `ProcessingEventScheme`. Chacun est trouvé dans l'étude ou par
  référence. `TypeOfObject` n'est pas vérifié, car certains outils en
  écrivent un faux ; un renvoi vers une autre étude ou vers une
  `PhysicalInstance` n'est jamais suivi.
- **La citation de la `DDIInstance`** donne les attributs `DOC_`.

Un texte déjà présent dans le rapport, le même dans chaque langue, n'est pas
répété.

### La table de correspondance

Les chemins partent de l'objet. Là où DDI-L 3.2 et 3.3 enveloppent un texte
(`Creator/CreatorName`, `InternationalIdentifier/IdentifierContent`,
`SamplingProcedure/Description`), c'est le texte enveloppé qui est pris. Un
code de type, comme `TypeOfTimeMethod`, n'est pas mis en correspondance :
seule la description l'est.

| Objet | Texte DDI-L | Attribut |
| --- | --- | --- |
| StudyUnit ou Group | `Citation/Title` | `TITL` |
| | `Citation/SubTitle` | `SUB_TITL` |
| | `Citation/AlternateTitle` | `ALT_TITL` |
| | `Citation/InternationalIdentifier` | `IDNO` |
| | `Citation/Creator` | `AUTH_ENTY` |
| | `Citation/Contributor` | `OTH_ID` |
| | `Citation/Publisher` | `PRODUCER` |
| | `Citation/Copyright` | `COPYRIGHT` |
| | `Citation/PublicationDate` | `PROD_DATE` |
| | `FundingInformation/AgencyOrganizationReference` | `FUND_AG` |
| | `FundingInformation/GrantNumber` | `GRANT_NO` |
| | `SeriesStatement/SeriesName` | `SER_NAME` |
| | `SeriesStatement/SeriesDescription` | `SER_INFO` |
| | `Coverage/TopicalCoverage/Keyword` | `KEYWORD` |
| | `Coverage/TopicalCoverage/Subject` | `TOPC_CLAS` |
| | `Abstract` | `ABSTRACT` |
| | `Coverage/TemporalCoverage/ReferenceDate` | `TIME_PRD` |
| | `Coverage/SpatialCoverage/CountryCode` (3.2 : `Country_2`, `Country_3`...) | `NATION` |
| | `Coverage/SpatialCoverage/Description` | `GEOG_COVER` |
| | `AnalysisUnit`, `AnalysisUnitsCovered` | `ANLY_UNIT` |
| | `UniverseReference` | `UNIVERSE` |
| | `KindOfData` | `DATA_KIND` |
| DDIInstance | `Citation/Title` | `DOC_TITL` |
| | `Citation/InternationalIdentifier` | `DOC_IDNO` |
| | `Citation/Creator` | `DOC_AUTH_ENTY` |
| | `Citation/Publisher` | `DOC_PRODUCER` |
| | `Citation/PublicationDate` | `DOC_PROD_DATE` |
| DataCollection | `CollectionEvent/DataCollectionDate` | `COLL_DATE` |
| | `CollectionEvent/DataCollectorOrganizationReference` | `DATA_COLLECTOR` |
| | `CollectionEvent/DataCollectionFrequency/IntendedFrequency` | `FREQUENC` |
| | `CollectionEvent/ModeOfCollection` | `COLL_MODE` |
| | `CollectionEvent/CollectionSituation` | `COLL_SITU` |
| | `CollectionEvent/ActionToMinimizeLosses` | `ACT_MIN` |
| Methodology | `TimeMethod` | `TIME_METH` |
| | `SamplingProcedure` | `SAMP_PROC` |
| | `DeviationFromSampleDesign` | `DEVIAT` |
| | `WeightingMethodology` (3.3) | `WEIGHT` |
| ProcessingEvent | `Weighting` | `WEIGHT` |
| | `CleaningOperation` | `CLEAN_OPS` |
| | `DataAppraisalInformation/ResponseRate` | `RESP_RATE` |
| | `DataAppraisalInformation/SamplingError` | `EST_SMP_ERR` |
| | `DataAppraisalInformation/OtherAppraisalProcess` | `DATA_APPR` |
| Archive | `LocationInArchive` | `ACCS_PLAC` |
| | `AvailabilityStatus` | `AVL_STATUS` |
| | `ConfidentialityStatement` | `CONF_DEC` |
| | `AccessPermission` | `SPEC_PERM` |
| | `Restrictions` | `RESTRCTN` |
| | `CitationRequirement` | `CIT_REQ` |
| | `AccessConditions` | `CONDITIONS` |
| | `Disclaimer` | `DISCLAIMER` |
| | `ContactOrganizationReference` | `CONTACT` |
| | `ArchiveSpecific/ArchiveOrganizationReference` | `DISTRBTR` |

Les textes de l'`Archive` sont cherchés dans son `ArchiveSpecific` :
directement, dans son `DefaultAccess`, ou dans un `Item` ou une `Collection`
et son `Access`.

Une référence donne le nom de ce qu'elle désigne : l'`OrganizationName` d'une
`Organization` ; la description d'un `Universe`, sinon son libellé, sinon son
nom. Une référence vers un objet absent du fichier, ou sans nom, est listée
comme non mise en correspondance, avec `(unresolved)` après son chemin.

### Ce qui est laissé de côté d'une étude DDI-L

Un texte sans ligne dans la table garde un chemin à lui, la sorte de l'objet
et le chemin sous lui : `StudyUnit/Purpose`,
`Methodology/TimeMethod/TypeOfTimeMethod`. L'avertissement et
`result.metadata.unmapped` les listent, pour l'étude choisie et les objets
qu'elle utilise ; les textes qu'ajouteraient le Group ou ses études ne sont
pas listés.

- `OtherMaterial`, `Note`, `QualityStatement` et `Embargo` sont listés une
  fois chacun, par leur nom, et non texte par texte.
- Les autres références, vers un concept ou une question par exemple, ne
  sont pas listées.
- Les variables, les codes et la `PhysicalInstance` sont ce que décrit la
  DSD.

### Ce que ça coûte

Lire l'étude est une seconde lecture du fichier, faite seulement quand des
métadonnées de référence sont demandées : `--output-msd`,
`--output-metadata`, ou `metadata=True` en Python. Elle lit le fichier en
flux et ne garde que les objets de l'étude : sur la série de démonstration
de 66 Mo, elle ajoute environ 1,7 seconde et environ 1 Mo de mémoire. Avec
`--sandbox`, elle se fait elle aussi dans un processus séparé, sous les mêmes
limites que la première lecture. Le cache des
[conversions multiples](batch.md) (`cache_dir`) garde ce qu'a lu la première
lecture, pas l'étude : un fichier en cache est relu pour son étude.

## Vérifications

Avant d'écrire, ddi2sdmx vérifie le rapport avec sa structure, selon les
règles de la section 4.3.5 du rapport de la CEE-ONU :

1. chaque attribut du rapport existe dans la structure ;
2. il est sous le même parent que dans la structure ;
3. il ne revient pas plus souvent que son `maxOccurs` ;
4. aucun attribut de présentation ne porte de valeur.

Il vérifie aussi que les IDs d'attributs sont uniques dans la structure. Avec
`--validate`, les deux messages sont aussi vérifiés avec le schéma officiel
SDMX-ML 3.0. La même vérification s'écrit
`ddi2sdmx.metadata.conformance_errors(structure, report)` en Python
([API](../reference/api/metadata.md)).

## Limites

- **Une seule étude DDI-L par rapport.** Un fichier qui a plusieurs études
  et aucun `Group` donne un rapport vide tant que vous ne choisissez pas de
  vague.
- **Les personnes ne sont pas nommées.** Une référence DDI-L vers un
  `Individual`, comme auteur par exemple, est listée comme non résolue.
- **La bibliothèque `sdmx1` ne lit pas encore le flux de métadonnées.** Sa
  version 2.28 ne connaît pas `MetadataStructure`, le nom de classe que SDMX 3.0
  emploie dans les URN et qu'exige le schéma officiel. `--validate` utilise le
  schéma officiel.
- **Les dates de début et de fin ne sont pas appariées.**
  `<timePrd event="start">` et `<timePrd event="end">` donnent deux
  occurrences de `TIME_PRD`. La section 4.3.7 du rapport de la CEE-ONU
  recommande de rendre ces paires explicites.
- **Ce n'est pas la structure de la Banque mondiale.** L'outil que décrit le
  rapport de la CEE-ONU, ddi-c-2-sdmx-msd, correspond à `WB:IND_MSD(1.0)` et à
  ses 317 attributs. Cette structure est plus petite et couvre les éléments
  listés plus haut ; voyez
  [la page sur le rapport de la CEE-ONU](../concepts/unece-report.md#métadonnées-de-référence).
- **Pas de fiche de catalogue.** ddi2sdmx écrit du SDMX, pas du DCAT.
  [DCAT et catalogues de données](../concepts/dcat.md) fait correspondre le
  rapport aux propriétés DCAT et en construit une fiche de catalogue en
  quelques lignes de Python.
