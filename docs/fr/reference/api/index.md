# API Python

Chaque module public du paquet `ddi2sdmx`, généré à partir de ses docstrings. La plupart des programmes n'ont besoin que de [`convert`](convert.md).

<!-- docs-test: given survey.xml tests/data/ddi33_instance.xml -->

```python
from ddi2sdmx import convert

result = convert("survey.xml", lang=["en", "fr"], validate=True)
print(result.stats)
```

Sortie attendue :

```text
Input          : DDI-L 3.3
Variables      : 3
Codelists      : 2
Dimensions     : 2
Attributes     : 1
Questions linked: 1
```

| Page | Modules |
| --- | --- |
| [convert](convert.md) | `ddi2sdmx` (`convert`, `ConversionResult`), `ddi2sdmx.exceptions` |
| [Lire le DDI](reading.md) | `ddi2sdmx.frontends`, `ddi2sdmx.parser.document`, `ddi2sdmx.model`, `ddi2sdmx.inspection`, `ddi2sdmx.config`, `ddi2sdmx.input_validation` |
| [Formats de sortie](backends.md) | `ddi2sdmx.backends` et ses modules d'écriture, la relecture aller-retour |
| [Sortie canonique et identifiants de contenu](canonical.md) | `ddi2sdmx.canonical`, `ddi2sdmx.reproducible` |
| [Provenance](provenance.md) | `ddi2sdmx.provenance.*` |
| [Magasin et lignée](store.md) | `ddi2sdmx.store`, `ddi2sdmx.lineage`, `ddi2sdmx.coedit` |
| [Règles de correspondance et preuves](mapping.md) | `ddi2sdmx.mapping`, `ddi2sdmx.proofs`, `ddi2sdmx.rules`, `ddi2sdmx.reuse`, `ddi2sdmx.ai` |
| [Métadonnées de référence](metadata.md) | `ddi2sdmx.metadata` |
| [Registre](registry.md) | `ddi2sdmx.registry` |
| [Recherche](search.md) | `ddi2sdmx.search`, `ddi2sdmx.search.index`, `ddi2sdmx.search.engine`, `ddi2sdmx.search.themes` |
| [Lots, limites, bac à sable, signature](operations.md) | `ddi2sdmx.batch`, `ddi2sdmx.limits`, `ddi2sdmx.sandbox`, `ddi2sdmx.signing` |
