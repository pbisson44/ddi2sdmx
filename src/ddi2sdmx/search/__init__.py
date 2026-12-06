"""Search DDI metadata, and discover what files have in common.

- :class:`Catalog` (in :mod:`ddi2sdmx.search.engine`) is the search engine
  behind ``ddi2sdmx search``: full text in English and French, typos,
  optional vectors, a ranking that learns from choices, and the links
  between variables, codelists, concepts, questions and waves.
- :class:`MetadataIndex` (in :mod:`ddi2sdmx.search.index`) finds
  variables by keyword or theme, compares the variables of two periods, and
  ranks the codelists most used across files.

---

Chercher dans les métadonnées DDI, et voir ce que des fichiers ont en
commun.

- :class:`Catalog` (dans :mod:`ddi2sdmx.search.engine`) est le moteur de
  ``ddi2sdmx search`` : plein texte en anglais et en français, fautes de
  frappe, vecteurs facultatifs, classement qui apprend des choix, et liens
  entre variables, listes de codes, concepts, questions et vagues.
- :class:`MetadataIndex` (dans :mod:`ddi2sdmx.search.index`) trouve des
  variables par mot-clé ou par thème, compare les variables de deux
  périodes et classe les listes de codes les plus employées.
"""

from ddi2sdmx.search.engine import Catalog
from ddi2sdmx.search.index import MetadataIndex

__all__ = ["Catalog", "MetadataIndex"]
