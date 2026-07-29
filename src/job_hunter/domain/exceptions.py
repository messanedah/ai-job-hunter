"""Exceptions du domaine métier.

Ces exceptions ne dépendent d'aucune bibliothèque externe : elles représentent des erreurs propres
au domaine métier, indépendantes de toute infrastructure (HTTP, base de données, IA, etc.).
"""

from __future__ import annotations


class DomainError(Exception):
    """Erreur de base pour toutes les erreurs du domaine métier."""


class InvalidJobDataError(DomainError):
    """Levée lorsque les données d'une offre d'emploi (`Job`) sont invalides."""

    def __init__(self, field: str, reason: str) -> None:
        self.field = field
        self.reason = reason
        super().__init__(f"Champ '{field}' invalide : {reason}")


class InvalidScoreDataError(DomainError):
    """Levée lorsque le résultat d'analyse IA (`JobScore`) est invalide."""

    def __init__(self, field: str, reason: str) -> None:
        self.field = field
        self.reason = reason
        super().__init__(f"Champ '{field}' invalide : {reason}")


class JobNotFoundError(DomainError):
    """Levée lorsqu'une offre référencée par son identifiant n'existe pas."""

    def __init__(self, job_id: int) -> None:
        self.job_id = job_id
        super().__init__(f"Aucune offre trouvée avec l'identifiant {job_id}")
