# Fichiers de configuration

Gardez les paramètres d'une conversion dans un fichier TOML, pour qu'elle se déroule toujours de la même façon. Chaque clé est décrite dans la [référence de la configuration](../reference/configuration.md).

<!-- docs-test: given health_survey.xml tests/data/ddi33_instance.xml -->

```bash
ddi2sdmx inspect health_survey.xml --write-config health.toml
# modifiez health.toml : dimensions, langues, vague...
ddi2sdmx convert --config health.toml
```

```python
from ddi2sdmx import convert
from ddi2sdmx.config import load_config

convert(**load_config("health.toml"))
```

Les chemins sont relatifs au fichier de configuration. Les clés inconnues et
les mauvais types sont des erreurs. Une option donnée en ligne de commande
l'emporte sur la configuration.

## Reproductible

La même entrée avec les mêmes paramètres donne la même
sortie, octet pour octet. L'ID du message est une empreinte des structures, et
l'heure de l'en-tête vient de `prepared` (ou `--prepared`), sinon de la variable
d'environnement `SOURCE_DATE_EPOCH`, sinon de l'horloge. Fixez-en une quand la
sortie est versionnée ou comparée. La clé `prepared` prend une date-heure TOML,
p. ex. `prepared = 2026-10-27T12:00:00Z`.

## Vérifié pendant la saisie

Le paquet fournit
`ddi2sdmx/schemas/config.schema.json`, un schéma JSON de ce fichier. Une
configuration écrite par `inspect --write-config` commence par une ligne
`#:schema` qui pointe vers lui : les éditeurs qui le comprennent (VS Code avec
*Even Better TOML*, ou tout outil basé sur Taplo) signalent les clés inconnues
et les mauvais types avant toute exécution.

## Les dimensions à partir des données

Donnez les données que décrit le
fichier DDI, en CSV dont les colonnes portent le nom des variables (sans tenir
compte de la casse, des accents ni des espaces, comme `--dimension`) : le plus petit
ensemble de variables codées qui identifie chaque ligne devient les dimensions,
avec `--key-from donnees.csv` (clé `key_from`). La recherche est exacte : elle
trouve toutes les clés minimales d'au plus quatre colonnes, niveau par niveau, et
le résumé affiche celle retenue (`Key from data  : SEX, REGION`). Les dimensions que vous donnez vous-même
l'emportent (`--dimension`, `dimensions` ou une règle), et un avertissement
dit alors que `--key-from` n'est pas utilisé.
