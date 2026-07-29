from __future__ import annotations

from job_hunter.application.use_cases.add_manual_job import AddManualJobUseCase
from job_hunter.domain.enums import ApplicationStatus, JobSource
from tests.unit.application.fakes import FakeApplicationRepository, FakeJobRepository


class TestAddManualJobUseCase:
    def test_saves_job_with_manual_source(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        use_case = AddManualJobUseCase(job_repository, application_repository)

        job = use_case.execute(title="Analyste de données", description="Description complète.")

        assert job.id is not None
        assert job.source is JobSource.MANUAL
        assert job_repository.get(job.id) == job

    def test_creates_default_application_to_apply(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        use_case = AddManualJobUseCase(job_repository, application_repository)

        job = use_case.execute(title="Analyste de données", description="Description complète.")

        assert job.id is not None
        application = application_repository.get(job.id)
        assert application is not None
        assert application.status is ApplicationStatus.TO_APPLY

    def test_stores_optional_fields(self) -> None:
        job_repository = FakeJobRepository()
        application_repository = FakeApplicationRepository(job_repository)
        use_case = AddManualJobUseCase(job_repository, application_repository)

        job = use_case.execute(
            title="Analyste de données",
            description="Description complète.",
            company="Acme inc.",
            location="Montréal, QC",
            url="https://example.com/job",
        )

        assert job.company == "Acme inc."
        assert job.location == "Montréal, QC"
        assert job.url == "https://example.com/job"
