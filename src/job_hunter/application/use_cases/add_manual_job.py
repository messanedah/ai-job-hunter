"""Cas d'usage : ajout manuel d'une offre trouvée hors Adzuna (ex : LinkedIn)."""

from __future__ import annotations

from datetime import datetime

from job_hunter.application.ports.application_repository import ApplicationRepository
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource


class AddManualJobUseCase:
    """Enregistre une offre saisie manuellement et crée sa candidature par défaut."""

    def __init__(
        self, job_repository: JobRepository, application_repository: ApplicationRepository
    ) -> None:
        self._job_repository = job_repository
        self._application_repository = application_repository

    def execute(
        self,
        title: str,
        description: str,
        company: str | None = None,
        location: str | None = None,
        url: str | None = None,
    ) -> Job:
        job = Job(
            id=None,
            source=JobSource.MANUAL,
            external_id=None,
            title=title,
            company=company,
            location=location,
            url=url,
            description=description,
            posted_date=None,
            fetched_at=datetime.now(),
        )
        saved = self._job_repository.save(job)
        assert saved.id is not None
        self._application_repository.create_default(saved.id)
        return saved
