"""Cas d'usage : recherche d'offres via Adzuna, avec sauvegarde et déduplication."""

from __future__ import annotations

from dataclasses import dataclass, field

from job_hunter.application.ports.application_repository import ApplicationRepository
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.application.ports.job_search import JobSearchPort
from job_hunter.domain.entities.job import Job


@dataclass(frozen=True, slots=True)
class SearchJobsResult:
    """Décompte d'une recherche : offres nouvellement ajoutées vs déjà connues (ignorées)."""

    new_jobs: list[Job] = field(default_factory=list)
    skipped_count: int = 0


class SearchJobsUseCase:
    """Interroge Adzuna et persiste les offres pas encore connues (dédupliquées par external_id)."""

    def __init__(
        self,
        job_search: JobSearchPort,
        job_repository: JobRepository,
        application_repository: ApplicationRepository,
    ) -> None:
        self._job_search = job_search
        self._job_repository = job_repository
        self._application_repository = application_repository

    def execute(
        self, keyword: str, location: str | None, country: str, max_results: int
    ) -> SearchJobsResult:
        candidates = self._job_search.search(keyword, location, country, max_results)

        new_jobs: list[Job] = []
        skipped_count = 0
        for candidate in candidates:
            assert candidate.external_id is not None
            existing = self._job_repository.find_by_source(candidate.source, candidate.external_id)
            if existing is not None:
                skipped_count += 1
                continue
            saved = self._job_repository.save(candidate)
            assert saved.id is not None
            self._application_repository.create_default(saved.id)
            new_jobs.append(saved)

        return SearchJobsResult(new_jobs=new_jobs, skipped_count=skipped_count)
