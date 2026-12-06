<!-- pyml disable-num-lines 2 md041,md022 -->
## What and why / Quoi et pourquoi

## How it was tested / Comment c'est testé

## Checklist

See the QA procedure: <https://pbisson44.github.io/ddi2sdmx/about/quality/>
(FR: <https://pbisson44.github.io/ddi2sdmx/fr/about/quality/>).

- [ ] `bash scripts/check.sh` passes (audit, lint, types, Markdown, docs, Rust, tests, 98% coverage)
- [ ] New behaviour has a unit test, and a Gherkin scenario if users see it / Nouveau comportement : test unitaire, et scénario Gherkin s'il est visible
- [ ] A bug fix comes with the test that fails without it / Une correction arrive avec le test qui échoue sans elle
- [ ] No test skipped or weakened; every `noqa`, `type: ignore`, `pragma: no cover` has a reason / Aucun test ignoré ou affaibli ; chaque exception a sa raison
- [ ] Naming rules followed: `__all__`, no private name used from another module / Règles de nommage respectées
- [ ] Docs and CHANGELOG updated in English and French / Documentation et CHANGELOG à jour en anglais et en français
