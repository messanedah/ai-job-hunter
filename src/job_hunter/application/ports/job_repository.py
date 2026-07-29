"""Port de persistance des offres d'emploi et de leur vue consolidée (score + candidature)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from job_hunter.application.dto import JobSummary
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import ApplicationStatus, JobSource


class JobRepository(ABC):
    """Persiste des `Job` et fournit une vue consolidée pour la consultation.

    Les implémentations concrètes vivent dans `infrastructure.persistence` :
    `PostgresJobRepository` en production, `FakeJobRepository` pour les tests.
    """

    @abstractmethod
    def save(self, job: Job) -> Job:
        """Insère une offre et retourne l'instance persistée (avec son `id`)."""
        raise NotImplementedError

    @abstractmethod
    def get(self, job_id: int) -> Job | None:
        """Retourne l'offre correspondant à `job_id`, ou `None` si elle n'existe pas."""
        raise NotImplementedError

    @abstractmethod
    def find_by_source(self, source: JobSource, external_id: str) -> Job | None:
        """Retourne l'offre déjà connue pour `(source, external_id)`, utilisé pour dédupliquer."""
        raise NotImplementedError

    @abstractmethod
    def get_summary(self, job_id: int) -> JobSummary | None:
        """Retourne l'offre `job_id` avec son dernier score, sa candidature et sa lettre."""
        raise NotImplementedError

    @abstractmethod
    def list_summaries(
        self,
        status: ApplicationStatus | None = None,
        min_score: int | None = None,
        source: JobSource | None = None,
    ) -> list[JobSummary]:
        """Liste les offres (avec dernier score et candidature), filtrées si demandé."""
        raise NotImplementedError
