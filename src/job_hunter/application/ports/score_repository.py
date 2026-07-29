"""Port de persistance des scores d'analyse IA (historique conservé par offre)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from job_hunter.domain.entities.score import JobScore


class ScoreRepository(ABC):
    """Persiste des `JobScore`.

    Les implémentations concrètes vivent dans `infrastructure.persistence` :
    `PostgresScoreRepository` en production, `FakeScoreRepository` pour les tests.
    """

    @abstractmethod
    def save(self, score: JobScore) -> JobScore:
        """Insère un nouveau score et retourne l'instance persistée (avec son `id`)."""
        raise NotImplementedError

    @abstractmethod
    def get_latest(self, job_id: int) -> JobScore | None:
        """Retourne le score le plus récent pour `job_id`, ou `None` si aucun n'existe."""
        raise NotImplementedError
