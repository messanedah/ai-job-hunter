from __future__ import annotations

from datetime import datetime

from job_hunter.application.use_cases.search_jobs import SearchJobsUseCase
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from tests.unit.application.fakes import (
    FakeApplicationRepository,
    FakeJobRepository,
    FakeJobSearchPort,
)


def make_adzuna_job(external_id: str) -> Job:
    return Job(
        id=None,
        source=JobSource.ADZUNA,
        external_id=external_id,
        title="Analyste de données",
        company="Acme inc.",
        location="Québec, QC",
        url="https://example.com/job",
        description="Description complète de l'offre.",
        posted_date=None,
        fetched_at=datetime(2026, 7, 28),
    )


class TestSearchJobsUseCase:
    def test_saves_new_jobs_and_creates_default_applications(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        job_search = FakeJobSearchPort([make_adzuna_job("ext-1"), make_adzuna_job("ext-2")])
        use_case = SearchJobsUseCase(job_search, job_repository, application_repository)

        result = use_case.execute(
            keyword="data analyst", location="Quebec", country="ca", max_results=20
        )

        assert len(result.new_jobs) == 2
        assert result.skipped_count == 0
        for job in result.new_jobs:
            assert job.id is not None
            assert application_repository.get(job.id) is not None

    def test_skips_jobs_already_known_by_external_id(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        existing = job_repository.save(make_adzuna_job("ext-1"))
        assert existing.id is not None
        application_repository.create_default(existing.id)
        job_search = FakeJobSearchPort([make_adzuna_job("ext-1"), make_adzuna_job("ext-2")])
        use_case = SearchJobsUseCase(job_search, job_repository, application_repository)

        result = use_case.execute(
            keyword="data analyst", location=None, country="ca", max_results=20
        )

        assert result.skipped_count == 1
        assert len(result.new_jobs) == 1
        assert result.new_jobs[0].external_id == "ext-2"

    def test_returns_empty_result_when_no_jobs_found(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        use_case = SearchJobsUseCase(FakeJobSearchPort([]), job_repository, application_repository)

        result = use_case.execute(
            keyword="data analyst", location=None, country="ca", max_results=20
        )

        assert result.new_jobs == []
        assert result.skipped_count == 0
