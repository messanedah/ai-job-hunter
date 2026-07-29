"""Cas d'usage : mise à jour du statut de candidature d'une offre."""

from __future__ import annotations

from datetime import date

from job_hunter.application.ports.application_repository import ApplicationRepository
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.domain.entities.application import Application
from job_hunter.domain.enums import ApplicationStatus
from job_hunter.domain.exceptions import JobNotFoundError


class UpdateApplicationStatusUseCase:
    """Met à jour le statut (et les notes) de la candidature associée à une offre."""

    def __init__(
        self, job_repository: JobRepository, application_repository: ApplicationRepository
    ) -> None:
        self._job_repository = job_repository
        self._application_repository = application_repository

    def execute(
        self,
        job_id: int,
        status: ApplicationStatus,
        notes: str | None = None,
        applied_at: date | None = None,
    ) -> Application:
        job = self._job_repository.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)

        application = self._application_repository.get(job_id)
        # Chaque offre reçoit une candidature par défaut à sa création (voir AddManualJobUseCase
        # et SearchJobsUseCase) : son absence ici serait un bug d'intégrité, pas un cas normal.
        assert application is not None

        updated = application.with_status(status, notes=notes, applied_at=applied_at)
        return self._application_repository.update(updated)
