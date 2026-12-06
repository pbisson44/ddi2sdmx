"""MetadataIndex — search and explore DDI-L metadata.

:class:`MetadataIndex` reads one or two DDI-L files and builds an
in-memory index you can query. Use it to find variables, compare
datasets across time periods, and rank the most-reused codelists.

---

MetadataIndex — recherche et exploration des métadonnées DDI-L.

:class:`MetadataIndex` lit un ou deux fichiers DDI-L et construit un
index en mémoire que vous pouvez interroger. Utilisez-le pour trouver
des variables, comparer des ensembles de données entre des périodes et
classer les listes de codes les plus réutilisées.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from ddi2sdmx.model import CodeList, QuestionItem, Variable
from ddi2sdmx.parser.detect import build_ns, detect_ddi_version
from ddi2sdmx.parser.question import parse_questionnaire
from ddi2sdmx.parser.variable import parse_codelists, parse_variables
from ddi2sdmx.search.themes import CONCEPT_THEMES

__all__ = ["MetadataIndex"]


class MetadataIndex:
    """A search engine for DDI-L metadata.

    Reads one or two DDI-L files, parses all variables, codelists,
    and questions, then provides methods for searching and analysis.

    Args:
        physical_path: Path to the DDI-L PhysicalInstance file.
        questionnaire_path: Optional path to a second DDI-L file
            that contains QuestionItem elements.

    Examples:
        >>> from ddi2sdmx import MetadataIndex
        >>> idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
        >>> hits = idx.search("employment status")
        >>> for score, variable in hits[:3]:
        ...     print(score, variable.label)
        2.0 Employment Status

    ---

    Un moteur de recherche pour les métadonnées DDI-L.

    Lit un ou deux fichiers DDI-L, analyse toutes les variables, listes
    de codes et questions, puis fournit des méthodes de recherche et
    d'analyse.

    Args:
        physical_path: Chemin vers le fichier DDI-L PhysicalInstance.
        questionnaire_path: Chemin optionnel vers un second fichier
            DDI-L contenant des éléments QuestionItem.
    """

    def __init__(
        self,
        physical_path: Path | str,
        questionnaire_path: Path | str | None = None,
    ) -> None:
        """Index the DDI-L file ``physical_path`` and, if given, its questionnaire."""
        self._physical_path = Path(physical_path)
        self._questionnaire_path = (
            Path(questionnaire_path) if questionnaire_path else None
        )

        version = detect_ddi_version(self._physical_path)
        ns = build_ns(version)

        self._variables: list[Variable] = parse_variables(self._physical_path, ns)
        self._codelists: list[CodeList] = parse_codelists(self._physical_path, ns)
        self._questions: dict[str, QuestionItem] = {}

        if self._questionnaire_path is not None:
            q_version = detect_ddi_version(self._questionnaire_path)
            q_ns = build_ns(q_version)
            needed = {v.question_ref for v in self._variables if v.question_ref}
            self._questions = parse_questionnaire(
                self._questionnaire_path, q_ns, needed
            )

        # Build a map from variable ID to question text for fast lookup
        self._var_q_text: dict[str, str] = {}
        for var in self._variables:
            if var.question_ref and var.question_ref in self._questions:
                self._var_q_text[var.id] = self._questions[var.question_ref].text

    def search(self, query: str) -> list[tuple[float, Variable]]:
        """Search variables by free text.

        Scores each variable by how many query words appear in its
        label and question text. Returns a list sorted by score,
        highest first.

        Args:
            query: One or more words to search for.

        Returns:
            A list of ``(score, variable)`` tuples, highest score
            first. Score is the number of matching words.

        Examples:
            >>> from ddi2sdmx import MetadataIndex
            >>> idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
            >>> hits = idx.search("employment status")
            >>> best_score, best_var = hits[0]
            >>> print(best_var.label)
            Employment Status

        ---

        Recherche des variables par texte libre.

        Attribue un score à chaque variable selon le nombre de mots
        de la requête qui apparaissent dans son libellé et son texte
        de question.

        Args:
            query: Un ou plusieurs mots à rechercher.

        Returns:
            Une liste de tuples ``(score, variable)``, score le plus
            élevé en premier.
        """
        words = query.lower().split()
        results: list[tuple[float, Variable]] = []

        for var in self._variables:
            haystack = (var.label + " " + self._var_q_text.get(var.id, "")).lower()
            score = sum(1.0 for w in words if w in haystack)
            if score > 0:
                results.append((score, var))

        results.sort(key=lambda x: x[0], reverse=True)
        return results

    def concept_discovery(self, keyword: str) -> dict[str, list[Variable]]:
        """Find variables grouped by matching concept themes.

        Checks the ``keyword`` against
        :data:`~ddi2sdmx.search.themes.CONCEPT_THEMES`. For each
        theme whose keyword list contains the search word, returns
        the variables whose labels match any keyword in that theme.

        Args:
            keyword: A word to look for in the theme keyword lists.

        Returns:
            A dict of theme name → list of matching variables.

        Examples:
            >>> from ddi2sdmx import MetadataIndex
            >>> idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
            >>> themes = idx.concept_discovery("unemployment")
            >>> for theme, found in themes.items():
            ...     print(theme, [v.label for v in found])
            unemployment ['Employment Status']

        ---

        Trouve des variables regroupées par thèmes conceptuels correspondants.

        Vérifie le ``keyword`` dans
        :data:`~ddi2sdmx.search.themes.CONCEPT_THEMES`. Pour chaque
        thème dont la liste de mots-clés contient le mot cherché,
        retourne les variables dont les libellés correspondent.

        Args:
            keyword: Un mot à chercher dans les listes de mots-clés
                des thèmes.

        Returns:
            Un dict nom_thème → liste de variables correspondantes.
        """
        kw_lower = keyword.lower()
        matched_themes: dict[str, list[Variable]] = {}

        for theme_name, theme_keywords in CONCEPT_THEMES.items():
            if kw_lower not in [k.lower() for k in theme_keywords]:
                continue
            matching_vars: list[Variable] = []
            for var in self._variables:
                label_lower = var.label.lower()
                q_text_lower = self._var_q_text.get(var.id, "").lower()
                for tk in theme_keywords:
                    if tk.lower() in label_lower or tk.lower() in q_text_lower:
                        matching_vars.append(var)
                        break
            if matching_vars:
                matched_themes[theme_name] = matching_vars

        return matched_themes

    def quarter_diff(self, q1: str, q2: str) -> dict[str, list[str]]:
        """Compare which variables were present in two time periods.

        Searches variable labels for the quarter strings ``q1`` and
        ``q2``. Returns a dict with three keys:

        - ``"only_in_q1"``: variable IDs found only in quarter 1.
        - ``"only_in_q2"``: variable IDs found only in quarter 2.
        - ``"in_both"``: variable IDs found in both quarters.

        Note: This method works on label text. It is most useful for
        datasets where quarter names appear in variable labels
        (e.g. ``"Q1 2020"``).

        Args:
            q1: Label text that identifies quarter 1, e.g.
                ``"Q1 2020"``.
            q2: Label text that identifies quarter 2, e.g.
                ``"Q4 2020"``.

        Returns:
            A dict with keys ``"only_in_q1"``, ``"only_in_q2"``,
            and ``"in_both"``.

        Examples:
            >>> from ddi2sdmx import MetadataIndex
            >>> idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
            >>> diff = idx.quarter_diff("Q1 2020", "Q4 2020")
            >>> print(diff["only_in_q1"])  # LFS.xml has no quarters in its labels
            []

        ---

        Compare les variables présentes dans deux périodes de temps.

        Recherche les chaînes de trimestre ``q1`` et ``q2`` dans les
        libellés des variables. Retourne un dict avec trois clés.

        Args:
            q1: Texte identifiant le trimestre 1.
            q2: Texte identifiant le trimestre 2.

        Returns:
            Dict avec les clés ``"only_in_q1"``, ``"only_in_q2"``
            et ``"in_both"``.
        """
        q1_lower = q1.lower()
        q2_lower = q2.lower()

        in_q1: set[str] = set()
        in_q2: set[str] = set()

        for var in self._variables:
            label_lower = var.label.lower()
            q_text_lower = self._var_q_text.get(var.id, "").lower()
            text = label_lower + " " + q_text_lower

            if q1_lower in text:
                in_q1.add(var.id)
            if q2_lower in text:
                in_q2.add(var.id)

        return {
            "only_in_q1": sorted(in_q1 - in_q2),
            "only_in_q2": sorted(in_q2 - in_q1),
            "in_both": sorted(in_q1 & in_q2),
        }

    def codelist_reuse_ranking(self) -> list[tuple[int, CodeList]]:
        """Rank codelists by how many variables reference them.

        Counts how many variables link to each codelist. Returns a
        list of ``(count, codelist)`` tuples sorted by count,
        highest first.

        Returns:
            A list of ``(count, codelist)`` tuples.

        Examples:
            >>> from ddi2sdmx import MetadataIndex
            >>> idx = MetadataIndex("LFS.xml", "Ireland_LabourSurvey.xml")
            >>> ranking = idx.codelist_reuse_ranking()
            >>> count, most_used = ranking[0]
            >>> print(count, most_used.label)
            1 Employment Status

        ---

        Classe les listes de codes selon le nombre de variables qui
        les référencent.

        Compte combien de variables renvoient à chaque liste de codes.
        Retourne une liste de tuples ``(nombre, liste_de_codes)``
        triée par nombre décroissant.

        Returns:
            Une liste de tuples ``(nombre, liste_de_codes)``.
        """
        cl_by_id: dict[str, CodeList] = {cl.id: cl for cl in self._codelists}
        counter: Counter[str] = Counter()

        for var in self._variables:
            if var.codelist_ref and var.codelist_ref in cl_by_id:
                counter[var.codelist_ref] += 1

        ranking: list[tuple[int, CodeList]] = [
            (count, cl_by_id[cl_id_str]) for cl_id_str, count in counter.most_common()
        ]
        return ranking
