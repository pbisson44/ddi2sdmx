# Reuse codelists and concepts

Refer to codelists and concepts that already exist, such as the SDMX common set, instead of writing your own copy.

## Find what to reuse

A DSD that refers to
`SDMX:CL_FREQ(1.0)` instead of its own copy of the same codes is easier to
combine with other data. `ddi2sdmx suggest` compares the conversion a config
describes with the SDMX Content-Oriented Guidelines common set (built in:
`CL_DECIMALS`, `CL_FREQ`, `CL_CONF_STATUS`, `CL_OBS_STATUS`, `CL_UNIT_MULT` and
`CROSS_DOMAIN_CONCEPTS`) and any SDMX-ML file you add with `--reuse-from` (an
export from your registry, say). Here the course's `LFS.xml` is compared with
`LFS_series_DSD.xml`, the DSD of the whole Irish LFS series, as a registry
would hold it:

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

It prints each proposal with its score and evidence, best first, then the
lines to paste. Read them before you paste them: `CL_EDUCATION_LEVEL` has the
same five codes as `CL_JOBSKILL1` but none of its names, so it scores 0.50 and
is most likely another codelist.

## Proposals from Claude

`ddi2sdmx suggest --config lfs.toml --ai` also
asks Claude (`claude-opus-5-5`) which variables should be dimensions and which
codelists and concepts mean the same as references, including where names
differ. The answer is constrained to the real candidates (every ID in its JSON
Schema is an enum), then checked again here: a codelist must hold every code
the variable uses, a dimension must be coded. What fails is dropped and listed,
and what passes is printed as config lines with Claude's reasons, to review.
Only metadata is sent (names, labels, codes), never data, and only with `--ai`.
It needs `pip install 'ddi2sdmx[ai]'` and `ANTHROPIC_API_KEY` (or an
`ant auth login` profile).

Nothing is swapped until you put those lines in the config. Then the reused
artefacts are left out of the message, and the components refer to them. A
reused codelist must have every code the variable uses, or the conversion stops.
