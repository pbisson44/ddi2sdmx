# Python API

Every public module of the `ddi2sdmx` package, generated from its docstrings. Most programs need only [`convert`](convert.md).

<!-- docs-test: given survey.xml tests/data/ddi33_instance.xml -->

```python
from ddi2sdmx import convert

result = convert("survey.xml", lang=["en", "fr"], validate=True)
print(result.stats)
```

Expected output:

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
| [Reading DDI](reading.md) | `ddi2sdmx.frontends`, `ddi2sdmx.parser.document`, `ddi2sdmx.model`, `ddi2sdmx.inspection`, `ddi2sdmx.config`, `ddi2sdmx.input_validation` |
| [Output formats](backends.md) | `ddi2sdmx.backends` and its writers, the round-trip reader |
| [Canonical output and content IDs](canonical.md) | `ddi2sdmx.canonical`, `ddi2sdmx.reproducible` |
| [Provenance](provenance.md) | `ddi2sdmx.provenance.*` |
| [Store and lineage](store.md) | `ddi2sdmx.store`, `ddi2sdmx.lineage`, `ddi2sdmx.coedit` |
| [Mapping rules and proofs](mapping.md) | `ddi2sdmx.mapping`, `ddi2sdmx.proofs`, `ddi2sdmx.rules`, `ddi2sdmx.reuse`, `ddi2sdmx.ai` |
| [Reference metadata](metadata.md) | `ddi2sdmx.metadata` |
| [Registry](registry.md) | `ddi2sdmx.registry` |
| [Search](search.md) | `ddi2sdmx.search`, `ddi2sdmx.search.index`, `ddi2sdmx.search.engine`, `ddi2sdmx.search.themes` |
| [Batch, limits, sandbox, signing](operations.md) | `ddi2sdmx.batch`, `ddi2sdmx.limits`, `ddi2sdmx.sandbox`, `ddi2sdmx.signing` |
