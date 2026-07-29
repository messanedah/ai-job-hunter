"""Port de persistance des lettres de motivation générées (historique conservé par offre)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from job_hunter.domain.entities.cover_letter import CoverLetter


class CoverLetterRepository(ABC):
    """Persiste des `CoverLetter`.

    Les implémentations concrètes vivent dans `infrastructure.persistence` :
    `PostgresCoverLetterRepository` en production, `FakeCoverLetterRepository` pour les tests.
    """

    @abstractmethod
    def save(self, cover_letter: CoverLetter) -> CoverLetter:
        """Insère une nouvelle lettre et retourne l'instance persistée (avec son `id`)."""
        raise NotImplementedError

    @abstractmethod
    def get_latest(self, job_id: int) -> CoverLetter | None:
        """Retourne la lettre la plus récente pour `job_id`, ou `None` si aucune n'existe."""
        raise NotImplementedError
