"""Exceptions for the ddi2sdmx package.

This module defines the one error class used by ddi2sdmx.
All problems found while converting a file are raised as
``Ddi2SdmxError``. The message is always in plain English so
you know exactly what went wrong.

---

Exceptions du paquet ddi2sdmx.

Ce module définit la seule classe d'erreur utilisée par ddi2sdmx.
Tous les problèmes rencontrés lors de la conversion d'un fichier
sont levés sous forme de ``Ddi2SdmxError``. Le message est toujours
en langage clair pour que vous sachiez exactement ce qui s'est passé.
"""

__all__ = ["Ddi2SdmxError"]


class Ddi2SdmxError(Exception):
    """An error raised by ddi2sdmx when something goes wrong.

    This error covers problems like a missing file, bad XML, an
    unknown DDI-L version, or a missing optional dependency.
    The ``message`` attribute always contains a plain-language
    description of the problem.

    Args:
        message: A short sentence that describes the problem.

    Examples:
        >>> raise Ddi2SdmxError("File not found: survey.xml")
        Traceback (most recent call last):
            ...
        ddi2sdmx.exceptions.Ddi2SdmxError: File not found: survey.xml

    ---

    Erreur levée par ddi2sdmx en cas de problème.

    Cette erreur couvre les problèmes comme un fichier manquant,
    du XML invalide, une version DDI-L inconnue ou une dépendance
    optionnelle manquante. L'attribut ``message`` contient toujours
    une description claire du problème.

    Args:
        message: Une courte phrase décrivant le problème.
    """

    def __init__(self, message: str) -> None:
        """Keep ``message``, the text shown to users."""
        super().__init__(message)
        self.message = message
