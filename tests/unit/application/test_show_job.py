from __future__ import annotations

from datetime import datetime

import pytest

from job_hunter.application.use_cases.show_job import ShowJobUseCase
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.domain.exceptions import JobNotFoundError
from tests.unit.application.fakes import FakeJobRepository


class TestShowJobUseCase:
    def test_returns_summary_for_known_job(self) -> None:
        job = Job(
            id=1,
            source=JobSource.MANUAL,
            external_id=None,
            title="Analyste de données",
            company="Acme",
            location="Québec, QC",
            url=None,
            description="Description.",
            posted_date=None,
            fetched_at=datetime(2026, 7, 28),
        )
        repository = FakeJobRepository([job])

        summary = ShowJobUseCase(repository).execute(1)

        assert summary.job.id == 1

    def test_raises_when_job_unknown(self) -> None:
        repository = FakeJobRepository()

        with pytest.raises(JobNotFoundError):
            ShowJobUseCase(repository).execute(999)
