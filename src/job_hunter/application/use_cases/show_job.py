"""Cas d'usage : afficher le détail complet d'une offre."""

from __future__ import annotations

from job_hunter.application.dto import JobSummary
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.domain.exceptions import JobNotFoundError


class ShowJobUseCase:
    """Retourne la vue consolidée d'une offre (score, candidature, lettre)."""

    def __init__(self, job_repository: JobRepository) -> None:
        self._job_repository = job_repository

    def execute(self, job_id: int) -> JobSummary:
        summary = self._job_repository.get_summary(job_id)
        if summary is None:
            raise JobNotFoundError(job_id)
        return summary
