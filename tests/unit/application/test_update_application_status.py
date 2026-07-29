from __future__ import annotations

from datetime import date, datetime

import pytest

from job_hunter.application.use_cases.update_application_status import (
    UpdateApplicationStatusUseCase,
)
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.domain.exceptions import JobNotFoundError
from tests.unit.application.fakes import FakeApplicationRepository, FakeJobRepository


def make_job(job_id: int = 1) -> Job:
    return Job(
        id=job_id,
        source=JobSource.MANUAL,
        external_id=None,
        title="Analyste de données",
        company="Acme",
        location=None,
        url=None,
        description="Texte complet de l'annonce.",
        posted_date=None,
        fetched_at=datetime(2026, 7, 28),
    )


class TestUpdateApplicationStatusUseCase:
    def test_updates_status(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        application_repository = FakeApplicationRepository(job_repository)
        application_repository.create_default(1)
        use_case = UpdateApplicationStatusUseCase(job_repository, application_repository)

        updated = use_case.execute(1, ApplicationStatus.APPLIED)

        assert updated.status is ApplicationStatus.APPLIED
        assert application_repository.get(1).status is ApplicationStatus.APPLIED  # type: ignore[union-attr]

    def test_appends_notes(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        application_repository = FakeApplicationRepository(job_repository)
        application_repository.create_default(1)
        use_case = UpdateApplicationStatusUseCase(job_repository, application_repository)

        updated = use_case.execute(1, ApplicationStatus.APPLIED, notes="Envoyée par courriel")

        assert updated.notes == "Envoyée par courriel"

    def test_sets_applied_at(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        application_repository = FakeApplicationRepository(job_repository)
        application_repository.create_default(1)
        use_case = UpdateApplicationStatusUseCase(job_repository, application_repository)

        updated = use_case.execute(1, ApplicationStatus.APPLIED, applied_at=date(2026, 7, 28))

        assert updated.applied_at == date(2026, 7, 28)

    def test_raises_when_job_unknown(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        use_case = UpdateApplicationStatusUseCase(job_repository, application_repository)

        with pytest.raises(JobNotFoundError):
            use_case.execute(999, ApplicationStatus.APPLIED)
