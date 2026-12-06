---
description: Transformez les métadonnées d'enquête DDI en structures SDMX validées et bilingues.
hide:
  - navigation
  - toc
---

<!-- pyml disable-next-line md041-->
<div class="hero" markdown>

<img class="hero__logo" src="assets/logo.svg" alt="">

# ddi2sdmx

<p class="hero__tagline">Transformez les métadonnées d'enquête DDI en structures
SDMX qu'un registre peut charger : validées, bilingues, reproductibles et
traçables jusqu'à la source.</p>

<div class="hero__actions" markdown>

[Commencer le cours :lucide-arrow-right:](curriculum/index.md){ .md-button .md-button--primary }
[:fontawesome-brands-github: Voir sur GitHub](https://github.com/pbisson44/ddi2sdmx){ .md-button }

</div>

<div class="hero__badges" markdown>

[![Version PyPI](https://img.shields.io/pypi/v/ddi2sdmx?color=0f766e)](https://pypi.org/project/ddi2sdmx/)
[![Versions de Python](https://img.shields.io/pypi/pyversions/ddi2sdmx?color=4f46e5)](https://pypi.org/project/ddi2sdmx/)
[![CI](https://img.shields.io/github/actions/workflow/status/pbisson44/ddi2sdmx/ci.yml?branch=main&label=CI)](https://github.com/pbisson44/ddi2sdmx/actions/workflows/ci.yml)
[![Licence : MIT](https://img.shields.io/github/license/pbisson44/ddi2sdmx?color=64748b)](https://github.com/pbisson44/ddi2sdmx/blob/main/LICENSE)

</div>

</div>

<div class="terminal" aria-label="Terminal : installer ddi2sdmx et lancer la démonstration">
<div class="terminal__bar" aria-hidden="true"><span></span><span></span><span></span></div>
<div class="terminal__body">
<span data-ty="input">pip install ddi2sdmx</span>
<span data-ty="input">ddi2sdmx demo</span>
<span data-ty="ok" data-ty-delay="700">Demo complete!</span>
<span data-ty="output">  SDMX DSD  : LFS_DSD.xml</span>
<span data-ty="output">  Provenance: LFS_provenance.ttl</span>
<span data-ty="output"> </span>
<span data-ty="output">Input          : DDI-L 3.3</span>
<span data-ty="output">Variables      : 5</span>
<span data-ty="output">Codelists      : 4</span>
<span data-ty="output">Dimensions     : 4</span>
<span data-ty="output">Attributes     : 1</span>
<span data-ty="output">Questions linked: 3</span>
</div>
</div>

## Pourquoi ddi2sdmx { .section-title }

<p class="section-lead">Les métadonnées d'enquête s'écrivent une fois, en DDI.
ddi2sdmx en tire les structures qu'attendent les registres et les systèmes de
diffusion SDMX, sans rien saisir deux fois.</p>

<div class="grid cards" markdown>

- :lucide-file-input:{ .lg } **Lit le DDI**

    ---

    DDI-Lifecycle 3.1, 3.2 et 3.3, les fichiers `FragmentInstance` de Colectica
    et `DDIInstance` imbriqués, et DDI-Codebook 2.5 et 2.6, tableaux agrégés
    compris.

- :lucide-file-output:{ .lg } **Écrit le SDMX**

    ---

    Listes de codes, schéma de concepts, définition de structure de données et
    Dataflow, en SDMX-ML 3.0, SDMX-ML 2.1 ou SDMX-JSON 2.0. La documentation
    de l'étude en métadonnées de référence aussi, d'après DDI-Codebook ou
    DDI-L.

- :lucide-languages:{ .lg } **Bilingue**

    ---

    Libellés en français, en anglais ou les deux, tirés du fichier DDI. Une
    traduction manquante n'est jamais inventée.

- :lucide-shield-check:{ .lg } **Validé**

    ---

    `--validate` vérifie le schéma officiel de chaque format, les IDs en double
    et chaque référence. Les schémas sont fournis avec le paquet.

- :lucide-fingerprint:{ .lg } **Reproductible**

    ---

    La même entrée avec les mêmes paramètres donne les mêmes octets, avec des
    identifiants de contenu et une sortie canonique pour hacher, signer et
    comparer.

- :lucide-git-branch:{ .lg } **Traçable**

    ---

    Un fichier PROV-O facultatif relie chaque code, concept et composante à
    l'élément DDI, au fichier, à la ligne et à l'octet d'origine.

- :lucide-cloud-upload:{ .lg } **Prêt pour les registres**

    ---

    `plan` montre ce qui changerait dans un Fusion Metadata Registry ou une
    .Stat Suite et propose la version suivante ; `apply` la publie.

- :lucide-zap:{ .lg } **Rapide et sûr**

    ---

    Un lecteur Rust facultatif, un cache qui saute les fichiers inchangés, et
    une analyse renforcée, avec limites et bac à sable pour les fichiers non
    fiables.

</div>

## Comment ça marche { .section-title }

<p class="section-lead">Un seul passage dans le fichier DDI, un plan que vous
pouvez examiner, et une sortie vérifiée par le schéma officiel.</p>

```mermaid
flowchart LR
  A[Fichier DDI-L ou<br>DDI-Codebook] --> B(Lire<br>variables, codes,<br>concepts, vagues)
  B --> C(Planifier<br>dimensions,<br>attributs, IDs)
  C --> D(Écrire<br>SDMX-ML 3.0 / 2.1<br>ou SDMX-JSON 2.0)
  D --> E{Valider}
  E --> F[Structure SDMX]
  E --> G[Provenance PROV-O]
```

## Une vraie enquête { .section-title }

<p class="section-lead">L'exemple d'enquête sur la population active du
cours : un fichier DDI-L de cinq variables, et son questionnaire.</p>

![Une fenêtre de terminal. ddi2sdmx inspect LFS.xml liste une vague et cinq variables avec le rôle que chacune recevrait. ddi2sdmx convert, avec SEX et REGION comme dimensions, valide ensuite la sortie et affiche son résumé : 5 variables, 4 listes de codes, 2 dimensions, 3 attributs, 3 questions liées.](assets/figures/terminal-lfs.svg){ loading=lazy }

Ce que la conversion a fait de chaque variable : le sexe et la région
forment la clé, les trois autres décrivent chaque chiffre, et la mesure
qu'exige SDMX est ajoutée.

```mermaid
--8<-- "docs/figures/fr/lfs-mapping.mmd"
```

## En quelques lignes { .section-title }

<!-- docs-test: given mon_enquete.xml tests/data/household_survey.xml -->

=== "Ligne de commande"

    ```bash
    ddi2sdmx inspect mon_enquete.xml           # (1)!
    ddi2sdmx convert --physical mon_enquete.xml \
        --dimension SEX --dimension REGION \
        --lang fr --lang en --validate \
        --output-sdmx mon_enquete_DSD.xml      # (2)!
    ```

    1. Liste les vagues et chaque variable, avec le rôle qu'elle recevrait.
    2. Écrit les listes de codes, le schéma de concepts et la DSD, puis les
       vérifie.

=== "Python"

    ```python
    from ddi2sdmx import convert

    resultat = convert(
        "mon_enquete.xml",
        dimensions=["SEX", "REGION"],
        lang=["fr", "en"],
        validate=True,
        output_sdmx="mon_enquete_DSD.xml",
        output_prov="mon_enquete_prov.ttl",  # (1)!
    )
    print(resultat.stats)
    ```

    1. L'origine de chaque élément SDMX, en Turtle PROV-O.

=== "Fichier de configuration"

    ```toml title="mon_enquete.toml"
    physical = "mon_enquete.xml"
    agency = "CA_STATCAN"
    lang = ["fr", "en"]
    dimensions = ["SEX", "REGION"]
    dataflow = true
    validate = true
    output_sdmx = "mon_enquete_DSD.xml"
    ```

    Lancez-la avec `ddi2sdmx convert --config mon_enquete.toml`.

## Et ensuite { .section-title }

<div class="grid cards" markdown>

- :lucide-rocket:{ .lg } **[Commencer le cours](curriculum/index.md)**

    Installez, puis apprenez pas à pas, d'une première conversion à une diffusion.

- :lucide-compass:{ .lg } **[Guide](guide/convert.md)**

    Sortie bilingue, configuration, registres, lots et plus encore.

- :lucide-lightbulb:{ .lg } **[Concepts](concepts/ddi-l.md)**

    DDI-L et SDMX en bref, comment l'un correspond à l'autre, et la place
    des catalogues DCAT.

- :lucide-book-marked:{ .lg } **[Référence](reference/cli.md)**

    Chaque commande, option, clé de configuration et fonction Python.

</div>

**Vous écrivez du DDI, ou le chargez dans un graphe ?** ddi2sdmx a deux
paquets frères : [ddi-l](https://pbisson44.github.io/ddi-l/latest/fr/)
écrit et vérifie les fichiers DDI-L, et
[ddigraph](https://pbisson44.github.io/ddigraph/fr/) les charge dans un
graphe. Voir
[Utiliser ddi2sdmx avec ddi-l et ddigraph](guide/sister-packages.md).
