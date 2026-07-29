"""Cas d'usage : lister les offres connues, avec filtres optionnels."""

from __future__ import annotations

from job_hunter.application.dto import JobSummary
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.domain.enums import ApplicationStatus, JobSource


class ListJobsUseCase:
    """Retourne les offres connues (avec leur dernier score et leur candidature), filtrées."""

    def __init__(self, job_repository: JobRepository) -> None:
        self._job_repository = job_repository

    def execute(
        self,
        status: ApplicationStatus | None = None,
        min_score: int | None = None,
        source: JobSource | None = None,
    ) -> list[JobSummary]:
        return self._job_repository.list_summaries(
            status=status, min_score=min_score, source=source
        )
