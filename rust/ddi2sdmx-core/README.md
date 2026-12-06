# ddi2sdmx-core

The fast DDI-Lifecycle reader for [ddi2sdmx](https://github.com/pbisson44/ddi2sdmx),
in Rust. Install it with `pip install 'ddi2sdmx[fast]'`; `ddi2sdmx` uses it when
it is there and falls back to its pure-Python reader otherwise. Both give the
same document, which the test suite checks on every fixture and on random files.

---

Le lecteur DDI-Lifecycle rapide de ddi2sdmx, en Rust. Installez-le avec
`pip install 'ddi2sdmx[fast]'` ; `ddi2sdmx` l'utilise s'il est présent et revient
sinon à son lecteur en Python pur. Les deux donnent le même document.
