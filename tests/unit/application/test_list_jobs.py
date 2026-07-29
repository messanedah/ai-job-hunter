from __future__ import annotations

from datetime import datetime

from job_hunter.application.use_cases.list_jobs import ListJobsUseCase
from job_hunter.domain.entities.application import Application
from job_hunter.domain.entities.job import Job
from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.enums import ApplicationStatus, JobSource
from tests.unit.application.fakes import FakeJobRepository


def make_job(job_id: int, source: JobSource = JobSource.MANUAL, **overrides: object) -> Job:
    defaults: dict[str, object] = {
        "id": job_id,
        "source": source,
        "external_id": "ext-1" if source is JobSource.ADZUNA else None,
        "title": f"Poste {job_id}",
        "company": "Acme",
        "location": "Québec, QC",
        "url": None,
        "description": "Description.",
        "posted_date": None,
        "fetched_at": datetime(2026, 7, 28),
    }
    defaults.update(overrides)
    return Job(**defaults)  # type: ignore[arg-type]


class TestListJobsUseCase:
    def test_returns_all_jobs_without_filters(self) -> None:
        repository = FakeJobRepository([make_job(1), make_job(2)])

        summaries = ListJobsUseCase(repository).execute()

        assert {s.job.id for s in summaries} == {1, 2}

    def test_filters_by_source(self) -> None:
        repository = FakeJobRepository(
            [make_job(1, source=JobSource.MANUAL), make_job(2, source=JobSource.ADZUNA)]
        )

        summaries = ListJobsUseCase(repository).execute(source=JobSource.ADZUNA)

        assert [s.job.id for s in summaries] == [2]

    def test_filters_by_status(self) -> None:
        repository = FakeJobRepository([make_job(1), make_job(2)])
        repository.applications[1] = Application(
            id=1,
            job_id=1,
            status=ApplicationStatus.APPLIED,
            notes=None,
            applied_at=None,
            updated_at=datetime(2026, 7, 28),
        )
        repository.applications[2] = Application(
            id=2,
            job_id=2,
            status=ApplicationStatus.TO_APPLY,
            notes=None,
            applied_at=None,
            updated_at=datetime(2026, 7, 28),
        )

        summaries = ListJobsUseCase(repository).execute(status=ApplicationStatus.APPLIED)

        assert [s.job.id for s in summaries] == [1]

    def test_filters_by_min_score(self) -> None:
        repository = FakeJobRepository([make_job(1), make_job(2)])
        repository.scores[1] = [
            JobScore(id=1, job_id=1, fit_score=90, model_used="claude-sonnet-5")
        ]
        repository.scores[2] = [
            JobScore(id=2, job_id=2, fit_score=40, model_used="claude-sonnet-5")
        ]

        summaries = ListJobsUseCase(repository).execute(min_score=80)

        assert [s.job.id for s in summaries] == [1]

    def test_excludes_unscored_jobs_when_min_score_filter_applied(self) -> None:
        repository = FakeJobRepository([make_job(1)])

        summaries = ListJobsUseCase(repository).execute(min_score=50)

        assert summaries == []
