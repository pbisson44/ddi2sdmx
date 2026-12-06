# Bundled schemas

`ddi2sdmx` checks its output against the official schemas below when you pass
`validate=True` (Python) or `--validate` (command line). They are copied
unchanged, so validation needs no network access.

| Folder | Standard | Source |
| --- | --- | --- |
| `sdmx_ml30/` | SDMX-ML 3.0.0 XML Schema | <https://github.com/sdmx-twg/sdmx-ml>, tag `v3.0.0` (commit `29f1a3d856c4259429f5ec0eae811653adc5cdb5`), folder `schemas/` |
| `sdmx_ml21/` | SDMX-ML 2.1 XML Schema | <https://github.com/sdmx-twg/sdmx-ml>, tag `v2.1` (commit `bc28a2255966a3b8d33ec8f61e19f42e6e193284`), folder `schemas/` |
| `sdmx_json20/` | SDMX-JSON 2.0.0 structure message JSON Schema | <https://github.com/sdmx-twg/sdmx-json>, tag `v2.0.0` (commit `71fe5eaa9fcd29e3c15f2f0216a19b9b650b1dbd`), file `structure-message/tools/schemas/2.0.0/sdmx-json-structure-schema.json` |
| `sdmx_json20/sdmx-json-metadata-schema.json` | SDMX-JSON 2.0.0 metadata message JSON Schema | same repository and commit, file `metadata-message/tools/schemas/2.0.0/sdmx-json-metadata-schema.json` |
| `ddi_l_3_1/` | DDI-Lifecycle 3.1 XML Schema | <https://github.com/ddialliance/ddi-l_3>, tag `DDI_3.1` (commit `ee0033b8410287a8032dfdcd75d0e43ad84ce200`), repository root |
| `ddi_l_3_2/` | DDI-Lifecycle 3.2 XML Schema | same repository, tag `DDI_3.2` (commit `b43926439b25e50f4baadcfd8b42020927713bd4`), repository root |
| `ddi_l_3_3/` | DDI-Lifecycle 3.3 XML Schema | same repository, tag `DDI_3.3` (commit `bbeef2c0b9521b0e6d0497c26db3c466666a3ddf`), folder `XMLSchema/` |
| `ddi_c_2_5/` | DDI-Codebook 2.5.1 XML Schema | <https://github.com/ddialliance/ddi-c_2>, commit `f1c94b65614b077ba5588ff01f00d71b89961271` ("Committing version 2.5.1"), folder `schemas/` |
| `sdmx_cog/common-structure.xml` | SDMX Content-Oriented Guidelines common set, 2010: `CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`, `CL_OBS_STATUS`, `CL_UNIT_MULT` and `CROSS_DOMAIN_CONCEPTS`, all version 1.0, as the SDMX Global Registry served them | Recorded response kept by the `sdmx1` project: <https://github.com/khaeru/sdmx-test-data>, commit `cd7899341b46e179e9f19b638478d70197e12c74`, file `SGR/common-structure.xml` (the official sites were not reachable when it was added) |
| `DDI-LICENSE.txt` | Licence of the DDI schemas | `license.txt` of both repositories (identical) |
| `config.schema.json` | ddi2sdmx config files | Generated from `ddi2sdmx.config.ConvertConfig`; see `config_json_schema()` |

The DDI schemas are © DDI Alliance, licensed under Creative Commons Attribution
4.0 International (CC BY 4.0); the full licence is in `DDI-LICENSE.txt`. They are
copied unchanged (only the editor file `.project` was left out). `ddi2sdmx` uses
them to check input files (`--validate-input`).

Copyright of the SDMX files: SDMX initiative (`Copyright SDMX 2010` and
`Copyright SDMX 2021 - http://www.sdmx.org`, as stated in the XSD files). The
SDMX standards are published by the SDMX sponsors (BIS, ECB, Eurostat, IMF,
OECD, UN, World Bank) as open standards for implementers.

To refresh one, copy the files from a newer upstream tag into its folder and
update the tag and commit above.

---

`ddi2sdmx` vérifie sa sortie avec les schémas officiels ci-dessus lorsque vous
passez `validate=True` (Python) ou `--validate` (ligne de commande), et son
entrée avec les schémas DDI (© DDI Alliance, CC BY 4.0, `DDI-LICENSE.txt`) avec
`--validate-input`. Ils sont
copiés sans modification : la validation n'a pas besoin d'accès réseau. Sources
et droits d'auteur : voir ci-dessus.
