"""Port d'extraction du texte du CV, utilisé comme contexte pour le scoring et les lettres."""

from __future__ import annotations

from abc import ABC, abstractmethod


class CvTextPort(ABC):
    """Fournit le texte brut du CV de référence.

    Implémentation concrète : `infrastructure.cv.DocxCvTextExtractor`, qui met le résultat en
    cache localement (le fichier `.docx` source vit hors du dépôt et n'est jamais versionné).
    """

    @abstractmethod
    def get_text(self) -> str:
        """Retourne le texte du CV, depuis le cache si disponible et à jour."""
        raise NotImplementedError

    @abstractmethod
    def refresh(self) -> str:
        """Force le ré-extraction du texte du CV et retourne le nouveau contenu."""
        raise NotImplementedError
