from __future__ import annotations

from datetime import datetime

import pytest

from job_hunter.application.ports.cover_letter_generation import CoverLetterResult
from job_hunter.application.use_cases.generate_cover_letter import GenerateCoverLetterUseCase
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.domain.exceptions import JobNotFoundError
from tests.unit.application.fakes import (
    FakeCoverLetterGenerationPort,
    FakeCoverLetterRepository,
    FakeCvTextPort,
    FakeJobRepository,
)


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


class TestGenerateCoverLetterUseCase:
    def test_generates_and_saves_letter(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        letter_repository = FakeCoverLetterRepository(job_repository)
        port = FakeCoverLetterGenerationPort(
            CoverLetterResult(content="Madame, Monsieur...", model_used="claude-sonnet-5")
        )
        use_case = GenerateCoverLetterUseCase(
            job_repository, letter_repository, port, FakeCvTextPort()
        )

        letter = use_case.execute(1)

        assert letter.content == "Madame, Monsieur..."
        assert letter_repository.get_latest(1) is not None

    def test_raises_when_job_unknown(self) -> None:
        job_repository = FakeJobRepository()
        letter_repository = FakeCoverLetterRepository(job_repository)
        use_case = GenerateCoverLetterUseCase(
            job_repository, letter_repository, FakeCoverLetterGenerationPort(), FakeCvTextPort()
        )

        with pytest.raises(JobNotFoundError):
            use_case.execute(999)

    def test_reuses_existing_letter_without_calling_port(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        letter_repository = FakeCoverLetterRepository(job_repository)
        first_use_case = GenerateCoverLetterUseCase(
            job_repository,
            letter_repository,
            FakeCoverLetterGenerationPort(
                CoverLetterResult("Premier brouillon.", "claude-sonnet-5")
            ),
            FakeCvTextPort(),
        )
        first_use_case.execute(1)

        second_use_case = GenerateCoverLetterUseCase(
            job_repository,
            letter_repository,
            FakeCoverLetterGenerationPort(
                CoverLetterResult("Ne devrait pas être utilisé.", "claude-sonnet-5")
            ),
            FakeCvTextPort(),
        )
        letter = second_use_case.execute(1)

        assert letter.content == "Premier brouillon."

    def test_force_regenerates_letter(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        letter_repository = FakeCoverLetterRepository(job_repository)
        first_use_case = GenerateCoverLetterUseCase(
            job_repository,
            letter_repository,
            FakeCoverLetterGenerationPort(
                CoverLetterResult("Premier brouillon.", "claude-sonnet-5")
            ),
            FakeCvTextPort(),
        )
        first_use_case.execute(1)

        second_use_case = GenerateCoverLetterUseCase(
            job_repository,
            letter_repository,
            FakeCoverLetterGenerationPort(
                CoverLetterResult("Nouveau brouillon.", "claude-sonnet-5")
            ),
            FakeCvTextPort(),
        )
        letter = second_use_case.execute(1, force=True)

        assert letter.content == "Nouveau brouillon."
