"""Port de persistance des candidatures (suivi de statut par offre)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from job_hunter.domain.entities.application import Application


class ApplicationRepository(ABC):
    """Persiste des `Application`, une par offre.

    Les implémentations concrètes vivent dans `infrastructure.persistence` :
    `PostgresApplicationRepository` en production, `FakeApplicationRepository` pour les tests.
    """

    @abstractmethod
    def create_default(self, job_id: int) -> Application:
        """Crée la candidature par défaut (`to_apply`) associée à une offre nouvellement ajoutée."""
        raise NotImplementedError

    @abstractmethod
    def get(self, job_id: int) -> Application | None:
        """Retourne la candidature associée à `job_id`, ou `None` si elle n'existe pas."""
        raise NotImplementedError

    @abstractmethod
    def update(self, application: Application) -> Application:
        """Persiste une `Application` mise à jour (statut, notes) et la retourne."""
        raise NotImplementedError
