# SDMX : Échange de données et métadonnées statistiques

## Qu'est-ce que SDMX ?

SDMX est une norme pour partager des données statistiques entre organisations.
L'acronyme signifie **Statistical Data and Metadata eXchange** (Échange de données et métadonnées statistiques).
Eurostat, la Banque mondiale, le FMI et les offices statistiques nationaux l'utilisent tous.

SDMX définit à la fois un **format de données** (comment emballer les chiffres) et un **format de métadonnées** (comment décrire ce que ces chiffres signifient).
`ddi2sdmx` produit la partie métadonnées — plus précisément une **Définition de structure de données (DSD)**.

---

## Qu'est-ce qu'une DSD ?

Une Définition de structure de données décrit la forme d'un jeu de données :

- Quelles **dimensions** identifient une ligne (ex. : pays, année, groupe d'âge).
- Quels **attributs** ajoutent du contexte à une ligne ou une valeur (ex. : unité, statut).
- Quelle **mesure** contient le chiffre réel.
- Quelles **listes de codes** définissent les valeurs permises pour chaque dimension.

Une DSD, c'est comme la ligne d'en-tête et la légende d'un tableau statistique.
Sans elle, une colonne de chiffres n'a pas de sens.

Voici la DSD qu'écrit `ddi2sdmx` pour l'enquête sur la population active
du cours, avec le sexe et la région comme dimensions, et chaque code de ses
listes de codes :

```mermaid
--8<-- "docs/figures/fr/lfs-dsd.mmd"
```

---

## Versions SDMX

| Version | Notes |
|---|---|
| SDMX 2.1 | Très répandue ; utilise `<str:PrimaryMeasure>` |
| SDMX 3.0 | Actuelle ; utilise `<str:Measure>` ; références URN plus claires |

`ddi2sdmx` produit du XML **SDMX 3.0**.

---

## Artefacts clés produits par ddi2sdmx

Les exemples ci-dessous sont des extraits de `LFS_DSD.xml`, la DSD qu'écrit
`ddi2sdmx demo` pour l'enquête sur la population active du cours (`...` tient
la place des lignes omises).

### SchémaConceptuel (ConceptScheme)

Une liste de concepts — les idées abstraites derrière les dimensions et attributs.
Exemple : le concept `AGE` est l'idée de l'âge d'une personne, indépendamment de la façon dont il est codé.

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:ConceptScheme id="CS_DSD_LFS_DEMO" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Concepts for DSD_LFS_DEMO</com:Name>
  ...
  <str:Concept id="AGE">
    <com:Name xml:lang="en">Age</com:Name>
    <com:Description xml:lang="en">How old are you? Please give your age in completed years.</com:Description>
  </str:Concept>
  ...
</str:ConceptScheme>
```

`<com:Description>` est renseigné lorsque la variable a un texte de question (depuis le même
fichier ou un fichier questionnaire) ou une description issue d'un fragment DDI-L `Concept` lié.
Il est omis si aucun des deux n'est disponible.

### Liste de codes (Codelist)

Une liste fixe de valeurs permises pour une dimension codée.

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:Codelist id="CL_SEX" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Sex</com:Name>
  <str:Code id="1">
    <com:Name xml:lang="en">Male</com:Name>
  </str:Code>
  <str:Code id="2">
    <com:Name xml:lang="en">Female</com:Name>
  </str:Code>
</str:Codelist>
```

### Structure de données (DataStructure)

La DSD elle-même — relie les concepts, les listes de codes et la mesure.

<!-- docs-test: excerpt LFS_DSD.xml -->

```xml
<str:DataStructure id="DSD_LFS_DEMO" agencyID="IE_CSO" version="1.0.0">
  <com:Name xml:lang="en">Ireland Labour Force Survey 2020</com:Name>
  <str:DataStructureComponents>
    <str:DimensionList id="DimensionDescriptor">
      ...
      <str:Dimension id="SEX" position="2">
        <str:ConceptIdentity>urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_DSD_LFS_DEMO(1.0.0).SEX</str:ConceptIdentity>
        <str:LocalRepresentation>
          <str:Enumeration>urn:sdmx:org.sdmx.infomodel.codelist.Codelist=IE_CSO:CL_SEX(1.0.0)</str:Enumeration>
        </str:LocalRepresentation>
      </str:Dimension>
      ...
    </str:DimensionList>
    <str:AttributeList id="AttributeDescriptor">
      ...
    </str:AttributeList>
    <str:MeasureList id="MeasureDescriptor">
      <str:Measure id="OBS_VALUE">
        <str:ConceptIdentity>urn:sdmx:org.sdmx.infomodel.conceptscheme.Concept=IE_CSO:CS_DSD_LFS_DEMO(1.0.0).OBS_VALUE</str:ConceptIdentity>
      </str:Measure>
    </str:MeasureList>
  </str:DataStructureComponents>
</str:DataStructure>
```

---

## Espaces de noms utilisés par la sortie de ddi2sdmx

| Préfixe | URI | Rôle |
|---|---|---|
| `str` | `http://www.sdmx.org/resources/sdmxml/schemas/v3_0/structure` | Artefacts structurels |
| `com` | `http://www.sdmx.org/resources/sdmxml/schemas/v3_0/common` | Éléments partagés (Nom, Description) |
| `mes` | `http://www.sdmx.org/resources/sdmxml/schemas/v3_0/message` | Enveloppe du message |

---

## Validation

`--validate` (ou `validate=True`) vérifie la sortie de trois façons :

1. Avec le schéma XML officiel SDMX-ML 3.0.0, fourni avec `ddi2sdmx`.
2. Pour les IDs en double et les références de concepts et de listes de codes qui ne
   pointent nulle part.
3. Si le paquet optionnel `sdmx1` est installé (`pip install 'ddi2sdmx[validate]'`),
   en la chargeant avec `sdmx.read_sdmx()`.

Tout problème lève `Ddi2SdmxError` avec les premières erreurs trouvées.

```bash
ddi2sdmx convert --physical LFS.xml --validate
```

---

## Pour en savoir plus

- Norme SDMX : <https://sdmx.org>
- Spécification SDMX 3.0 : <https://sdmx.org/?page_id=5008>
