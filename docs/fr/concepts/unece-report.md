---
description: >-
  Le rapport de la CEE-ONU Towards practical interoperability of SDMx and DDI
  for data integration (novembre 2026), d'une équipe du HLG-MOS : qui l'a
  rédigé, ce qu'il recommande, ce que suit ddi2sdmx, et comment ddi2sdmx et
  l'outil que décrit le rapport écrivent les métadonnées de référence.
---

# Le rapport de la CEE-ONU sur SDMX et DDI

En novembre 2026, une équipe du Groupe de haut niveau sur la modernisation de
la statistique officielle (HLG-MOS) a publié un rapport sur l'interopérabilité
de SDMX et de DDI. `ddi2sdmx` le suit : cette page dit qui l'a rédigé, ce que
le rapport recommande, quelle partie `ddi2sdmx` couvre, et où trouver le
reste.

!!! abstract "Le rapport"
    **Towards practical interoperability of SDMx and DDI for data
    integration.** Commission économique des Nations Unies pour l'Europe
    (CEE-ONU, en anglais UNECE), au nom de la communauté statistique
    internationale. Novembre 2026, 46 pages, en anglais.

    [:lucide-file-down: Télécharger le rapport (PDF, 1,2 Mo)](../assets/unece/unece-sdmx-ddi-interoperability-2026.pdf){ .md-button }

    Le rapport est publié sous la
    [licence Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr).
    Ce site en héberge une copie inchangée et en reproduit deux figures,
    inchangées. Les travaux de la CEE-ONU sur les normes statistiques sont
    présentés sur sa [page des normes](https://unece.org/statistics/ContextualizeStandards).

---

## Le HLG-MOS et son équipe de travail

Le rapport est l'œuvre du **Groupe de haut niveau sur la modernisation de la
statistique officielle (HLG-MOS)** : une équipe de son groupe des normes
(Supporting Standards Group) l'a rédigé, et la CEE-ONU l'a publié au nom de
la communauté statistique internationale. L'équipe travaille depuis
plusieurs années à l'usage conjoint de DDI et de SDMX :

1. **2024.** Un premier rapport sur l'application des deux normes dans les
   sous-processus du Modèle générique du processus de production statistique
   (GSBPM), publié sur la
   [page des normes](https://unece.org/statistics/ContextualizeStandards) de
   la CEE-ONU.
2. **Ensuite.** L'atelier mondial ModernStats de 2024, et les réunions de
   Dagstuhl et de COSMOS, ont demandé des cas d'usage plus précis et des
   conseils que praticiens et développeurs puissent mettre en œuvre.
3. **Novembre 2026.** Ce rapport : un exemple détaillé ; trois cas d'usage à
   sens unique, un de SDMX vers DDI-CDI et deux de DDI-Codebook vers SDMX ;
   une démarche générale qui intègre des jeux de données décrits en
   DDI-CDI ; comment SSSOM, RML, SKOS et XKOS expriment les
   correspondances ; et des recommandations pratiques.

L'équipe réunissait des personnes de l'OCDE, d'Eurostat, du Fonds monétaire
international, de la Banque des règlements internationaux, de la Division de
statistique des Nations Unies, de la Communauté du Pacifique, de CODATA et de
la DDI Alliance, et de Making Sense, des experts du Canada, de France, du
Mexique, des Pays-Bas et du Royaume-Uni, et des experts indépendants. La
CEE-ONU en assurait le secrétariat. Les remerciements du rapport nomment
chaque membre, et chaque cas d'usage remercie ses propres contributeurs.

Les prochaines étapes que nomme l'équipe sont de publier les
correspondances sous une forme exploitable par les machines, de rendre les
outils de conversion réutilisables, d'étendre le travail à d'autres normes,
et d'élaborer des profils pour la statistique officielle dans un cadre
d'interopérabilité comme CDIF. `ddi2sdmx` est un outil libre et réutilisable
pour le sens DDI vers SDMX de deux de ces cas d'usage, à partir de
DDI-Codebook et de DDI-Lifecycle : [ce qu'il suit](#ce-que-suit-ddi2sdmx) et
[les métadonnées de référence qu'il écrit](#métadonnées-de-référence) sont
plus bas. Il ne fait pas partie du rapport, et ni le HLG-MOS ni la CEE-ONU
ne l'approuvent.

---

## Ce que le rapport recommande

- **Établir les correspondances un cas d'usage à la fois.** Le but n'est
  pas de faire correspondre tout un modèle à l'autre. Le rapport établit ce
  dont une tâche donnée a besoin, et classe chaque correspondance comme
  exacte, partielle, conditionnelle ou transformationnelle.
- **Noter ce qui ne correspond pas.** Un écart nommé vaut mieux qu'une
  correspondance qui perd du sens sans le dire.
- **Plusieurs sortes de correspondances.** Intégrer des données demande des
  correspondances de structure, d'unité, de valeur et d'agrégation. Aucune
  norme ne les couvre toutes ; RML, SSSOM, XKOS et DDI-CDI ensemble, oui.
- **Certaines décisions restent humaines.** Une grande partie du travail
  peut être automatisée, mais les changements de version d'une
  classification et les choix d'agrégation demandent le jugement d'experts
  du domaine.
- **Des changements aux normes.** Le rapport demande des concepts et des
  variables SDMX définis à part des dimensions, plus de rôles de composants
  dans DDI-CDI, des conventions communes pour les valeurs spéciales, et
  l'enregistrement dans les registres SDMX des artefacts tirés de DDI.

---

## Trois cas d'usage, trois directions

| Section | Direction | Ce qui est converti | Outil |
| --- | --- | --- | --- |
| 4.1 | SDMX vers DDI-CDI | Une DSD et ses données, en une description DDI-CDI et un fichier CSV | Décrit dans le rapport |
| 4.2 | DDI vers SDMX, **métadonnées structurelles** | Variables, codes et concepts, en listes de codes, schéma de concepts et DSD | **ddi2sdmx** |
| 4.3 | DDI vers SDMX, **métadonnées de référence** | La documentation d'une étude (titre, couverture, méthodes...), en une structure de métadonnées et un rapport de métadonnées | ddi-c-2-sdmx-msd ; **ddi2sdmx**, avec une structure qui lui est propre |

Les deux cas d'usage de DDI vers SDMX lisent la même étude et écrivent des
choses différentes. Les métadonnées structurelles décrivent la forme du
tableau publié ; les métadonnées de référence décrivent comment l'étude a été
menée :

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 320}}}%%
flowchart TB
  study["Une étude DDI<br>DDI-Codebook ou DDI-L"]
  study -->|"variables, codes, concepts"| d2s["ddi2sdmx<br>section 4.2"]
  study -->|"documentation de l'étude<br>DDI-Codebook ou DDI-L"| d2sref["ddi2sdmx<br>section 4.3<br>--output-msd, --output-metadata"]
  study -->|"documentation de l'étude<br>DDI-Codebook seulement"| msd["ddi-c-2-sdmx-msd<br>section 4.3"]
  d2s --> structure["Métadonnées structurelles<br>listes de codes, schéma de concepts, DSD<br>SDMX-ML 3.0 ou 2.1, SDMX-JSON 2.0"]
  d2sref --> own["Métadonnées de référence<br>structure de métadonnées DDI_C_MSD<br>et rapport de métadonnées, SDMX-ML 3.0"]
  msd --> reference["Métadonnées de référence<br>structure de métadonnées WB:IND_MSD(1.0)<br>et rapport de métadonnées, SDMX-ML 3.0"]
  own -.->|"cible"| structure
  classDef tool fill:#ccfbf1,stroke:#0f766e,color:#0f172a
  classDef other fill:#e0e7ff,stroke:#4f46e5,color:#0f172a
  class d2s,d2sref tool
  class msd other
```

---

## Ce que suit ddi2sdmx

`ddi2sdmx` est un convertisseur à sens unique pour le cas d'usage de la
section 4.2, depuis DDI-Codebook 2.5 et 2.6 et DDI-L 3.1 à 3.3. De l'un comme
de l'autre, il écrit aussi les métadonnées de référence de la section 4.3 :
voyez [Métadonnées de référence](#métadonnées-de-référence) plus bas. Comme dans
cette section, un tableau agrégé (`nCube`) donne une DSD : ses dimensions par
rang, et sa mesure comme `OBS_VALUE` (`--ncube`, voir
[Un tableau agrégé](../guide/convert.md#un-tableau-agrégé-ncube)). Chacune de ses
règles est classée selon les quatre classes de correspondance du rapport,
que ddi2sdmx attribue lui-même (le tableau 5 ne le fait pas) : la valeur d'un code
devient l'ID du code (exacte), une variable codée devient une dimension ou un
attribut codé (conditionnelle), une variable temporelle devient
`TIME_PERIOD` (transformationnelle), et ainsi de suite. Le tableau complet, et
la liste de ce qui n'est pas converti et pourquoi, se trouvent dans
[Concordance avec le rapport de la CEE-ONU](mapping.md#concordance-avec-le-rapport-de-la-cee-onu).

Ce que `ddi2sdmx` ne fait pas encore, au regard du rapport :

- **Les observations d'un tableau (`locMap`, tableau 5).** `ddi2sdmx` écrit
  la structure d'un nCube, pas l'emplacement de ses cellules ni leurs
  valeurs.
- **Un schéma DDI-Codebook 2.6.** Aucun n'est encore fourni : les fichiers
  2.6 sont lus, mais `--validate-input` ne peut pas les vérifier.
- **Des métadonnées de référence sur un vrai registre (section 4.3).**
  `plan --metadata` et `apply --metadata` les publient vers FMR et la suite
  .Stat, mais ni l'un ni l'autre n'a encore été essayé sur un vrai registre ;
  voir
  [Publier dans un registre](../guide/registries.md#publier-aussi-les-métadonnées-de-référence).
- **L'autre direction (section 4.1)**, et une sortie SKOS ou XKOS
  (section 6.2).

---

## Métadonnées de référence

La section 4.3 convertit la documentation d'une étude, le `docDscr` et le
`stdyDscr` d'un fichier DDI-Codebook, en métadonnées de référence SDMX : une
structure de métadonnées, et un rapport de métadonnées qui la suit. Deux
outils le font, avec des structures différentes.

### Ce qu'écrit ddi2sdmx

`--output-msd` et `--output-metadata` écrivent les deux messages dans la même
exécution que la DSD ([Écrire des métadonnées de référence](../guide/reference-metadata.md)).
La structure de métadonnées, `DDI_C_MSD`, est propre à ddi2sdmx. Elle a été
écrite d'après le rapport et le schéma DDI-Codebook 2.5, et ne reprend ni
`WB:IND_MSD` ni la correspondance de ddi-c-2-sdmx-msd. Une étude DDI-L suit
la même structure : une seule structure dans le registre sert aux deux
([Les études DDI-Lifecycle](../guide/reference-metadata.md#les-études-ddi-lifecycle)).

Elle reprend les leçons des sections 4.3.5 et 4.3.7 :

- **Le rapport est vérifié avec la structure** selon les règles de la
  section 4.3.5, et les deux messages avec le schéma SDMX-ML 3.0.
- **Le contenu non converti est listé**, pas perdu : `prodStmt/software`,
  l'exemple du rapport lui-même, est nommé dans un avertissement.
- **Les groupes ont des noms.** Chaque groupe de présentation a un concept
  nommé en anglais et en français, et une description qui donne son élément
  DDI.
- **Les traductions sont regroupées.** Un élément suivi de sa traduction donne
  une seule occurrence, dans les deux langues.
- **La cible est réelle.** Les métadonnées sont rattachées au Dataflow, ou à
  la DSD, écrit à partir du même fichier dans la même exécution. Les
  prochaines étapes du rapport demandent ce lien entre les sections 4.2 et
  4.3.

| | ddi2sdmx | ddi-c-2-sdmx-msd |
| --- | --- | --- |
| Entrée | DDI-Codebook 2.5 et 2.6, et le StudyUnit ou le Group d'un fichier DDI-L 3.1 à 3.3 | DDI-Codebook 2.5 ou 1.2.2, tel qu'exporté par NADA |
| Structure de métadonnées | `DDI_C_MSD`, la sienne : 64 attributs, dont 5 groupes | `WB:IND_MSD(1.0)`, de la Banque mondiale : 317 attributs, dont 66 groupes |
| Ce qu'elle couvre | La documentation et l'étude : citation, portée, méthodes, accès | La même chose, et chaque fichier de données et chaque variable |
| Cible | Le Dataflow ou la DSD de la même exécution | Une URN de Dataflow provisoire par étude |
| Langues | Chaque langue du fichier que demande `--lang` | Non décrites dans le rapport |
| Autres sorties | La DSD, la provenance | Un explorateur HTML et un rapport d'exécution |

Les variables et les fichiers sont laissés de côté exprès : c'est ce que
décrit la DSD. Le rapport juge ouverte la question de la part de la
documentation des variables qui a sa place dans les métadonnées de référence
(section 4.3.8).

### ddi-c-2-sdmx-msd

La section 4.3 et l'annexe A du rapport décrivent **ddi-c-2-sdmx-msd**, un
outil d'Edgardo Greising. Il lit une étude DDI-Codebook 2.5 ou 1.2.2, telle
qu'exportée d'un catalogue NADA, et écrit :

- la structure de métadonnées, `<ID>_MSD.xml` : un message de structure
  SDMX-ML 3.0 fondé sur `WB:IND_MSD(1.0)` de la Banque mondiale et ses
  317 attributs de métadonnées ;
- le rapport de métadonnées, `<ID>_metadata_report.xml` : un message de
  métadonnées génériques SDMX-ML 3.0 avec la documentation de l'étude ;
- un explorateur HTML, et un rapport d'exécution.

Il valide les deux messages avec les schémas SDMX-ML 3.0.0, et le rapport
avec la structure de métadonnées, avant de les écrire.

<figure markdown="span">
  [![Le traitement de ddi-c-2-sdmx-msd. Une étude DDI-C, exportée de NADA en DDI 2.5 ou 1.2.2, passe par cinq étapes : 1 analyser (normaliser les espaces de noms), 2 résoudre (arbre des attributs et chemins DDI), 3 extraire (une occurrence par nœud DDI), 4 sérialiser (deux messages SDMX-ML distincts) et 5 valider (XSD et conformité à la MSD). Des références fournies avec l'outil alimentent les étapes 2 et 5 : une référence de correspondance, une MSD hiérarchique et les schémas SDMX-ML 3.0.0. Les sorties sont ID_MSD.xml, ID_metadata_report.xml, et un explorateur HTML avec un rapport d'exécution.](../assets/unece/figure-4-ddi-c-to-msd.jpg){ loading=lazy width="720" }](../assets/unece/figure-4-ddi-c-to-msd.jpg)
  <figcaption>Figure 4 du rapport : le traitement qui convertit
  DDI-Codebook en métadonnées de référence SDMX. © CEE-ONU, CC BY 4.0.</figcaption>
</figure>

Le rapport précise que la spécification complète et le code source de l'outil
sont **disponibles auprès de l'auteur sur demande**. `ddi2sdmx` ne l'inclut
pas, et ce site ne le redistribue pas.

**Lequel utiliser.** Les deux lisent les mêmes parties d'un fichier
DDI-Codebook. Utilisez ddi-c-2-sdmx-msd quand votre registre utilise
`WB:IND_MSD`, ou quand les métadonnées de référence doivent décrire chaque
variable. Utilisez ddi2sdmx quand les métadonnées doivent accompagner la DSD
qu'elles documentent, en une seule exécution.

---

## L'autre direction : de SDMX vers DDI-CDI

La section 4.1 suit une équipe de recherche qui obtient des données d'un
service web SDMX et travaille avec DDI-CDI. La structure est obtenue d'abord et changée en
une description DDI-CDI ; les données suivent, en SDMX-CSV, et la description
est mise à jour pour le fichier. `ddi2sdmx` ne va pas dans ce sens.

<figure markdown="span">
  [![Le flux de conversion d'un service web SDMX vers DDI-CDI. La définition de structure de données SDMX-ML est transformée en une structure de données dimensionnelle DDI-CDI en JSON-LD. Un générateur de requêtes s'en sert pour demander les données, qui reviennent en SDMX-ML et sont transformées en un format texte, SDMX-CSV. Un traducteur de métadonnées produit ensuite la description DDI-CDI des données dimensionnelles, mise à jour pour le fichier texte, en JSON-LD. Le fichier CSV et sa description DDI-CDI sont les deux sorties.](../assets/unece/figure-2-sdmx-to-ddi-cdi.jpg){ loading=lazy width="720" }](../assets/unece/figure-2-sdmx-to-ddi-cdi.jpg)
  <figcaption>Figure 2 du rapport : d'un service web SDMX vers DDI-CDI. Les
  deux sorties sont surlignées en jaune. © CEE-ONU, CC BY 4.0.</figcaption>
</figure>

---

## Crédits

Le rapport, et les figures 2 et 4 reproduites sur cette page, sont l'œuvre de
la Commission économique des Nations Unies pour l'Europe (CEE-ONU), au nom de
la communauté statistique internationale, sous la
[licence CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr). Les
résumés et diagrammes ailleurs sur cette page sont ceux de `ddi2sdmx` et ne
sont pas approuvés par la CEE-ONU.
