from __future__ import annotations

from datetime import datetime

import pytest

from job_hunter.application.ports.scoring import ScoringResult
from job_hunter.application.use_cases.score_job import ScoreJobUseCase
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.domain.exceptions import JobNotFoundError
from tests.unit.application.fakes import (
    FakeCvTextPort,
    FakeJobRepository,
    FakeScoreRepository,
    FakeScoringPort,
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


class TestScoreJobUseCase:
    def test_scores_job_and_saves_result(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        score_repository = FakeScoreRepository(job_repository)
        scoring_port = FakeScoringPort(
            ScoringResult(
                fit_score=90,
                matching_skills=("SQL",),
                gaps=(),
                missing_ats_keywords=(),
                summary="Excellent match.",
                model_used="claude-sonnet-5",
            )
        )
        use_case = ScoreJobUseCase(job_repository, score_repository, scoring_port, FakeCvTextPort())

        score = use_case.execute(1)

        assert score.fit_score == 90
        assert score_repository.get_latest(1) is not None

    def test_raises_when_job_unknown(self) -> None:
        job_repository = FakeJobRepository()
        score_repository = FakeScoreRepository(job_repository)
        use_case = ScoreJobUseCase(
            job_repository, score_repository, FakeScoringPort(), FakeCvTextPort()
        )

        with pytest.raises(JobNotFoundError):
            use_case.execute(999)

    def test_reuses_existing_score_without_calling_scoring_port(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        score_repository = FakeScoreRepository(job_repository)
        first_use_case = ScoreJobUseCase(
            job_repository,
            score_repository,
            FakeScoringPort(ScoringResult(80, (), (), (), "Premier score.", "claude-sonnet-5")),
            FakeCvTextPort(),
        )
        first_use_case.execute(1)

        second_use_case = ScoreJobUseCase(
            job_repository,
            score_repository,
            FakeScoringPort(
                ScoringResult(20, (), (), (), "Ne devrait pas être utilisé.", "claude-sonnet-5")
            ),
            FakeCvTextPort(),
        )
        score = second_use_case.execute(1)

        assert score.fit_score == 80

    def test_force_recomputes_score(self) -> None:
        job_repository = FakeJobRepository([make_job(1)])
        score_repository = FakeScoreRepository(job_repository)
        first_use_case = ScoreJobUseCase(
            job_repository,
            score_repository,
            FakeScoringPort(ScoringResult(80, (), (), (), "Premier score.", "claude-sonnet-5")),
            FakeCvTextPort(),
        )
        first_use_case.execute(1)

        second_use_case = ScoreJobUseCase(
            job_repository,
            score_repository,
            FakeScoringPort(ScoringResult(20, (), (), (), "Nouveau score.", "claude-sonnet-5")),
            FakeCvTextPort(),
        )
        score = second_use_case.execute(1, force=True)

        assert score.fit_score == 20
