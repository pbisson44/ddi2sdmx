# Réutiliser listes de codes et concepts

Faites référence à des listes de codes et des concepts qui existent déjà, comme l'ensemble commun SDMX, au lieu d'en écrire votre propre copie.

## Trouver quoi réutiliser

Une DSD qui
référence `SDMX:CL_FREQ(1.0)` au lieu de sa propre copie des mêmes codes se
combine mieux avec d'autres données. `ddi2sdmx suggest` compare la conversion
que décrit une configuration au jeu commun des lignes directrices SDMX
(intégré : `CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`, `CL_OBS_STATUS`,
`CL_UNIT_MULT` et `CROSS_DOMAIN_CONCEPTS`) et à tout fichier SDMX-ML ajouté
avec `--reuse-from` (un export de votre registre, par exemple). Ici, le
`LFS.xml` du cours est comparé à `LFS_series_DSD.xml`, la DSD de toute la
série de l'enquête irlandaise sur la population active, telle qu'un registre
la garderait :

```toml title="lfs.toml"
physical = "LFS.xml"
agency = "IE_CSO"
```

<!-- docs-test: given LFS_series_DSD.xml demo/LFS_series_DSD.xml -->

```console
$ ddi2sdmx suggest --config lfs.toml --reuse-from LFS_series_DSD.xml
1.00  codelist  CL_SEX -> IE_CSO:CL_BIOLOGICAL_SEX_OF_PERSON(1.0.0)  (all 2 codes are in it, exactly; 2 of 2 names agree)
1.00  concept   AGE -> IE_CSO:CS_LFS_SERIES_DSD(1.0.0).AGE  (same ID)
1.00  concept   OBS_VALUE -> SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE  (same ID)
1.00  concept   SEX -> IE_CSO:CS_LFS_SERIES_DSD(1.0.0).SEX  (same ID)
0.83  codelist  CL_EMPLOYMENT_STATUS -> IE_CSO:CL_ILO_EMPLOYMENT_STATUS(1.0.0)  (all 3 codes are in it, exactly; 2 of 3 names agree)
0.80  concept   EMPLOYMENT_STATUS -> IE_CSO:CS_LFS_SERIES_DSD(1.0.0).MAINSTAT  (same name)
0.50  codelist  CL_EDUCATION_LEVEL -> IE_CSO:CL_JOBSKILL1(1.0.0)  (all 5 codes are in it, exactly; 0 of 5 names agree)

# Paste into the config, keeping the ones you agree with:
reuse_codelists = { CL_SEX = "IE_CSO:CL_BIOLOGICAL_SEX_OF_PERSON(1.0.0)", CL_EMPLOYMENT_STATUS = "IE_CSO:CL_ILO_EMPLOYMENT_STATUS(1.0.0)", CL_EDUCATION_LEVEL = "IE_CSO:CL_JOBSKILL1(1.0.0)" }
reuse_concepts = { AGE = "IE_CSO:CS_LFS_SERIES_DSD(1.0.0).AGE", OBS_VALUE = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).OBS_VALUE", SEX = "IE_CSO:CS_LFS_SERIES_DSD(1.0.0).SEX", EMPLOYMENT_STATUS = "IE_CSO:CS_LFS_SERIES_DSD(1.0.0).MAINSTAT" }
```

Il affiche chaque proposition avec son score et sa justification, la
meilleure d'abord, puis les lignes à coller dans la configuration. Lisez-les
avant de les coller : `CL_EDUCATION_LEVEL` a les cinq mêmes codes que
`CL_JOBSKILL1`, mais aucun de ses noms ; son score est donc de 0,50, et c'est
très probablement une autre liste de codes.

## Propositions de Claude

`ddi2sdmx suggest --config lfs.toml --ai` demande aussi à Claude
(`claude-opus-5-5`) quelles variables doivent être des dimensions et quelles
listes de codes et quels concepts équivalent aux références, même quand les noms
diffèrent. La réponse est limitée aux vrais candidats (chaque ID de son schéma
JSON est une énumération), puis revérifiée ici : une liste de codes doit
contenir chaque code qu'utilise la variable, une dimension doit être codée. Ce
qui échoue est écarté et listé, ce qui passe est affiché en lignes de
configuration avec les raisons de Claude, à relire. Seules des métadonnées
sont envoyées (noms, libellés, codes), jamais de données, et seulement avec
`--ai`. Il faut `pip install 'ddi2sdmx[ai]'` et `ANTHROPIC_API_KEY` (ou un
profil `ant auth login`).

Rien n'est remplacé tant que ces lignes ne sont pas dans la configuration. Les
artefacts réutilisés sont alors omis du message et les composantes y font
référence. Une liste réutilisée doit contenir chaque code qu'utilise la
variable, sinon la conversion s'arrête.
