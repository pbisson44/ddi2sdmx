"""Concept theme keywords for DDI-L metadata search.

``CONCEPT_THEMES`` maps a topic name to a list of keywords. When
you call :meth:`~ddi2sdmx.search.index.MetadataIndex.concept_discovery`,
it checks which of these keywords appear in your variable labels and
question text.

You can add your own topics before searching:

.. code-block:: python

    from ddi2sdmx.search.themes import CONCEPT_THEMES
    CONCEPT_THEMES["housing"] = ["rent", "mortgage", "dwelling", "property"]

---

Mots-clés de thèmes conceptuels pour la recherche de métadonnées DDI-L.

``CONCEPT_THEMES`` associe un nom de thème à une liste de mots-clés.
Lorsque vous appelez
:meth:`~ddi2sdmx.search.index.MetadataIndex.concept_discovery`,
il vérifie lesquels de ces mots-clés apparaissent dans vos libellés de
variables et textes de questions.

Vous pouvez ajouter vos propres thèmes avant de chercher.
"""

__all__ = ["CONCEPT_THEMES"]

#: Maps topic names to keyword lists used for concept discovery.
#: / Associe les noms de thèmes à des listes de mots-clés pour la
#: découverte de concepts.
CONCEPT_THEMES: dict[str, list[str]] = {
    "employment": [
        "employment",
        "employed",
        "job",
        "work",
        "occupation",
        "worker",
        "workforce",
        "labour",
        "labor",
        "emploi",
        "travail",
        "employe",
    ],
    "unemployment": [
        "unemployment",
        "unemployed",
        "jobless",
        "out of work",
        "job seeker",
        "chomage",
        "chomeur",
        "chômage",
        "chômeur",
    ],
    "education": [
        "education",
        "school",
        "degree",
        "qualification",
        "student",
        "diploma",
        "studies",
        "éducation",
        "scolarité",
        "diplôme",
        "étudiant",
    ],
    "income": [
        "income",
        "wage",
        "salary",
        "earnings",
        "pay",
        "remuneration",
        "revenu",
        "salaire",
        "rémunération",
    ],
    "demographics": [
        "age",
        "sex",
        "gender",
        "nationality",
        "citizenship",
        "born",
        "birth",
        "population",
        "âge",
        "sexe",
        "nationalité",
        "naissance",
    ],
    "geography": [
        "region",
        "country",
        "location",
        "area",
        "district",
        "province",
        "state",
        "région",
        "pays",
        "localisation",
        "province",
    ],
    "health": [
        "health",
        "illness",
        "disability",
        "medical",
        "sick",
        "santé",
        "maladie",
        "handicap",
        "médical",
    ],
    "housing": [
        "housing",
        "dwelling",
        "rent",
        "mortgage",
        "household",
        "residence",
        "logement",
        "loyer",
        "hypothèque",
        "résidence",
        "ménage",
    ],
}
