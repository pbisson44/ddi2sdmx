# Règles de correspondance et preuves

Dites une fois, dans un fichier de règles, ce que devient chaque genre de variable, et prouvez que les IDs écrits respectent le schéma SDMX.

## Des règles plutôt que des listes : `--mapping`

Un fichier de règles dit une fois ce que deviennent les sortes de variables :

```toml title="rules.toml"
[[rule]]
when = { name = "FREQ" }               # motifs du shell, sans casse
role = "dimension"
concept = "SDMX:CROSS_DOMAIN_CONCEPTS(1.0).FREQ"   # réutilisation facultative

[[rule]]
when = { label = "province*", coded = true }
role = "dimension"

[[rule]]
when = { representation = "Numeric" }  # Code, Numeric, Text, DateTime, sans casse
role = "attribute"
```

Chaque variable prend la première règle dont elle remplit toutes les conditions
(`name`, `label` : motifs, sans casse ; `coded` ; `representation`, sans
casse aussi). Une règle peut réutiliser un `concept` et, pour une variable
codée, une `codelist`. Dès qu'une règle de dimension correspond à une
variable, les variables qu'aucune règle ne vise deviennent des attributs.
Quand aucune règle de dimension ne correspond, ou qu'il n'y en a pas, le
comportement par défaut s'applique (chaque variable codée est une dimension),
et `mapping` comme `convert` le disent. Le fichier est vérifié avant toute
exécution ; les erreurs nomment la règle. `ddi2sdmx mapping` montre ce que le
fichier fait de chaque variable et quelles règles ne correspondent à rien :

<!-- docs-test: given survey.xml tests/data/ddi33_instance.xml -->

```console
$ ddi2sdmx mapping rules.toml --physical survey.xml
PROV                 dimension  rule 2
GENHLTH              attribute  no rule
AGE                  attribute  rule 3
Rules that match no variable: 1
```

Ici, `PROV`, libellée « Province of residence », remplit la règle 2 : la
variable codée `GENHLTH`, qu'aucune règle ne vise, devient donc un attribut,
et la règle 1 (`FREQ`) ne correspond à rien. `ddi2sdmx convert --mapping
rules.toml ...` (clé `mapping`) applique le fichier. `--dimension`, `--reuse`
et `--reuse-concept` donnés en plus l'emportent sur lui.

## Preuves : `ddi2sdmx prove`

`ddi2sdmx prove` (extra `ddi2sdmx[proofs]`) prouve avec le solveur Z3, pour
toutes les chaînes possibles, que les IDs écrits et les IDs et versions
acceptés par les vérifications respectent les motifs du schéma SDMX-ML 3.0
officiel. La première exécution a trouvé un écart : la vérification des
versions acceptait `1.2.3.4`, que le schéma refuse ; elle accepte maintenant
exactement les versions du schéma.
